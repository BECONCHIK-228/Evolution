"""Generate KMC1 city data using Blender's polygon tessellator and Python stdlib."""
import argparse
from array import array
from collections import defaultdict
import math
from pathlib import Path
import re
import sqlite3
import struct
import sys
import tarfile
import tempfile
import zipfile

from mathutils import Vector
from mathutils.geometry import tessellate_polygon


CELL = 1024
STEPS = 32
LON, LAT = 86.106, 55.387
METRES_LON = 111320 * math.cos(math.radians(LAT))
METRES_LAT = 111320

# OSM footways and streets have separate material/width profiles.
PATHS = {"footway", "cycleway", "path", "pedestrian", "steps", "bridleway", "corridor"}
WIDTHS = {
    "motorway": 13, "trunk": 11, "primary": 9, "secondary": 8, "tertiary": 7,
    "residential": 5.5, "unclassified": 5.5, "living_street": 4.5, "service": 3.5,
    "track": 3.2,
}
TAG = re.compile(r'"([^"]+)"\s*=>\s*"([^"]*)"')
NUMBER = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*m?\s*$")


def world(lon, lat):
    return ((lon - LON) * METRES_LON, (lat - LAT) * METRES_LAT)


def number(value):
    match = NUMBER.fullmatch(value or "")
    return float(match[1].replace(",", ".")) if match else None


def height_for(tag, attrs, area):
    measured = number(attrs.get("height"))
    levels = number(attrs.get("building:levels"))
    if measured and 1 <= measured <= 200:
        return measured, 0
    if levels and 1 <= levels <= 70:
        return 2.9 * levels + .5, 1
    if tag in {"garage", "garages", "shed", "roof", "greenhouse"}:
        return 2.8, 2
    if tag in {"industrial", "warehouse", "retail", "commercial"}:
        return 6, 2
    if tag in {"house", "detached", "semidetached_house", "bungalow"} or area < 160:
        return 4.2, 2
    return (14.5 if tag == "apartments" else 7.5), 2


def lzw(source, expected):
    codes = {i: bytes((i,)) for i in range(256)}
    at = bits = value = 0
    width, next_code = 9, 258
    previous = None
    output = bytearray()
    while at < len(source) or bits >= width:
        while bits < width and at < len(source):
            value = (value << 8) | source[at]
            at += 1
            bits += 8
        if bits < width:
            break
        bits -= width
        code = value >> bits
        value &= (1 << bits) - 1
        if code == 256:
            width, next_code, previous = 9, 258, None
            continue
        if code == 257:
            break
        word = codes[code] if code < next_code else previous + previous[:1]
        output.extend(word)
        if previous is not None and next_code < 4096:
            codes[next_code] = previous + word[:1]
            next_code += 1
            if width < 12 and next_code == (1 << width) - 1:
                width += 1
        previous = word
    if len(output) != expected:
        raise ValueError(f"Некорректный LZW-блок высот: {len(output)} вместо {expected} байт")
    return output


class Relief:
    def __init__(self, path):
        with tarfile.open(path) as archive:
            members = [member for member in archive.getmembers() if member.isfile() and member.name.lower().endswith((".tif", ".tiff"))]
            if len(members) != 1:
                raise ValueError("Ожидается один GeoTIFF с высотами")
            raw = archive.extractfile(members[0]).read()
        endian = "<" if raw[:2] == b"II" else ">"
        magic, start = struct.unpack_from(endian + "HI", raw, 2)
        if magic != 42:
            raise ValueError("Ожидается обычный GeoTIFF")
        count, = struct.unpack_from(endian + "H", raw, start)
        self.tags = {}
        for tag, kind, n, offset in struct.iter_unpack(endian + "HHII", raw[start + 2:start + 2 + count * 12]):
            forms = {3: ("H", 2), 4: ("I", 4), 12: ("d", 8)}
            if kind not in forms:
                continue
            fmt, size = forms[kind]
            buffer = struct.pack(endian + "I", offset) if size * n <= 4 else raw[offset:offset + size * n]
            self.tags[tag] = struct.unpack_from(endian + str(n) + fmt, buffer)
        t = self.tags
        if (t[258], t[259], t[277], t.get(317, (1,)), t[339]) != ((32,), (5,), (1,), (1,), (3,)):
            raise ValueError("Ожидается одноканальный Float32 GeoTIFF с LZW")
        self.width, self.height = t[256][0], t[257][0]
        self.dx, self.dy = t[33550][:2]
        _, _, _, self.west, self.north, _ = t[33922]
        tw, th = t[322][0], t[323][0]
        columns = math.ceil(self.width / tw)
        self.values = [0.0] * (self.width * self.height)
        for i, (offset, length) in enumerate(zip(t[324], t[325])):
            pixels = array("f")
            pixels.frombytes(lzw(raw[offset:offset + length], tw * th * 4))
            if (endian == "<") != (sys.byteorder == "little"):
                pixels.byteswap()
            x, y = i % columns * tw, i // columns * th
            w = min(tw, self.width - x)
            for row in range(min(th, self.height - y)):
                dest = (y + row) * self.width + x
                self.values[dest:dest + w] = pixels[row * tw:row * tw + w]
        if any(not math.isfinite(value) or not -100 <= value <= 1000 for value in self.values):
            raise ValueError("В GeoTIFF есть отсутствующие или некорректные высоты")

    @property
    def bounds(self):
        return (*world(self.west, self.north - self.height * self.dy),
                *world(self.west + self.width * self.dx, self.north))

    def sample(self, x, z):
        px = max(0, min(self.width - 1, (LON + x / METRES_LON - self.west) / self.dx - .5))
        py = max(0, min(self.height - 1, (self.north - LAT - z / METRES_LAT) / self.dy - .5))
        ix, iy = min(int(px), self.width - 2), min(int(py), self.height - 2)
        a = iy * self.width + ix
        f, g = px - ix, py - iy
        first = self.values[a] * (1 - f) + self.values[a + 1] * f
        second = self.values[a + self.width] * (1 - f) + self.values[a + self.width + 1] * f
        return first * (1 - g) + second * g


def geometry(blob):
    # GeoPackage header has an optional spatial envelope before standard WKB.
    if not blob or blob[:2] != b"GP" or blob[3] & 16:
        return None
    offset = 8 + (0, 32, 48, 48, 64)[(blob[3] >> 1) & 7]

    def read(at):
        order = "<" if blob[at] else ">"
        kind, = struct.unpack_from(order + "I", blob, at + 1)
        dimensions = 2 if kind < 1000 else 4 if kind >= 3000 else 3
        kind %= 1000
        at += 5

        def count(pos):
            return struct.unpack_from(order + "I", blob, pos)[0]

        def points(pos):
            n = count(pos)
            pos += 4
            step = 8 * dimensions
            return [world(*struct.unpack_from(order + "dd", blob, pos + step * i)) for i in range(n)], pos + n * step

        if kind == 2:
            line, at = points(at)
            return (kind, [line]), at
        if kind == 3:
            rings = []
            n = count(at)
            at += 4
            for _ in range(n):
                ring, at = points(at)
                rings.append(ring)
            return (kind, [rings]), at
        if kind in (5, 6):
            parts = []
            n = count(at)
            at += 4
            for _ in range(n):
                (_, values), at = read(at)
                parts.extend(values)
            return (kind, parts), at
        raise ValueError(f"Неподдерживаемая геометрия WKB: {kind}")

    return read(offset)[0][1]


def area(points):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) * .5


def tidy(rings):
    result = []
    for i, ring in enumerate(rings):
        ring = [p for j, p in enumerate(ring) if j == 0 or p != ring[j - 1]]
        if ring and ring[0] == ring[-1]:
            ring.pop()
        signed = area(ring)
        if len(ring) < 3 or abs(signed) < .02:
            if i == 0:
                return []
            continue
        result.append(ring if (signed > 0) == (i == 0) else list(reversed(ring)))
    return result


def triangulate(rings):
    vertices = [p for ring in rings for p in ring]
    indices = tessellate_polygon([[Vector((x, z, 0)) for x, z in ring] for ring in rings])
    return [[vertices[i] for i in tri] for tri in indices]


def crop_polygon(points, bounds):
    for axis, border, sign in ((0, bounds[0], 1), (0, bounds[2], -1), (1, bounds[1], 1), (1, bounds[3], -1)):
        if not points:
            break
        clipped = []
        prev = points[-1]
        was_in = (prev[axis] - border) * sign >= 0
        for p in points:
            inside = (p[axis] - border) * sign >= 0
            if inside != was_in:
                t = (border - prev[axis]) / (p[axis] - prev[axis])
                clipped.append(tuple(a + (b - a) * t for a, b in zip(prev, p)))
            if inside:
                clipped.append(p)
            prev, was_in = p, inside
        points = clipped
    return points


def cut_segment(a, b, bounds):
    start, end = 0., 1.
    for index in range(2):
        delta = b[index] - a[index]
        if delta == 0:
            if not bounds[index] <= a[index] <= bounds[index + 2]:
                return None
            continue
        near, far = sorted(((bounds[index] - a[index]) / delta, (bounds[index + 2] - a[index]) / delta))
        start, end = max(start, near), min(end, far)
        if end - start <= 1e-8:
            return None
    return tuple(tuple(x + (y - x) * t for x, y in zip(a, b)) for t in (start, end))


def cells(bounds):
    return ((x, z)
            for z in range(math.floor(bounds[1] / CELL), math.ceil(bounds[3] / CELL))
            for x in range(math.floor(bounds[0] / CELL), math.ceil(bounds[2] / CELL)))


def box(points):
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points))


def bounds_of(cell, limits):
    x, z = (i * CELL for i in cell)
    return (max(x, limits[0]), max(z, limits[1]), min(x + CELL, limits[2]), min(z + CELL, limits[3]))


def pack_tile(cell, relief, houses, roads, water):
    ox, oz = (i * CELL for i in cell)
    chunks = [struct.pack("<1089f", *(relief.sample(ox + x * CELL / STEPS, oz + z * CELL / STEPS)
                                     for z in range(STEPS + 1) for x in range(STEPS + 1)))]
    chunks.append(struct.pack("<I", len(water)))
    for triangle in water:
        for x, z in triangle:
            chunks.append(struct.pack("<fff", x - ox, relief.sample(x, z) + .20, z - oz))
    chunks.append(struct.pack("<I", len(roads)))
    for key, width, road_kind, points in roads:
        chunks.append(struct.pack("<qfBH", key, width, road_kind, len(points)))
        for x, z, y in points:
            chunks.append(struct.pack("<fff", x - ox, y, z - oz))
    chunks.append(struct.pack("<I", len(houses)))
    for key, cx, cy, cz, height, rings, roof in houses:
        chunks.append(struct.pack("<qffffH", key, cx - ox, cy, cz - oz, height, len(rings)))
        for ring in rings:
            chunks.append(struct.pack("<H", len(ring)))
            chunks.extend(struct.pack("<ff", x - cx, z - cz) for x, z in ring)
        chunks.append(struct.pack("<H", len(roof)))
        chunks.extend(struct.pack("<ff", x - cx, z - cz) for tri in roof for x, z in tri)
    return b"".join(chunks)


def generate(database, relief, output):
    limits = relief.bounds
    tiles = list(cells(limits))
    coverage = set(tiles)
    houses, road_segments, water = defaultdict(list), defaultdict(list), defaultdict(list)
    house_sources = [0, 0, 0]
    with sqlite3.connect(database) as db:
        rows = db.execute("""SELECT osm_id, osm_way_id, building, other_tags, geom FROM multipolygons
                             WHERE building IS NOT NULL AND building != 'no' ORDER BY rowid""")
        for relation, way, kind, raw_tags, blob in rows:
            key = int(way) if way else -int(relation)
            tags = dict(TAG.findall(raw_tags or ""))
            parts = geometry(blob) or []
            for part_index, part in enumerate(parts):
                rings = tidy(part)
                if not rings:
                    continue
                x0, z0, x1, z1 = box(rings[0])
                x, z = (x0 + x1) / 2, (z0 + z1) / 2
                if not limits[0] <= x < limits[2] or not limits[1] <= z < limits[3]:
                    continue
                cell = (math.floor(x / CELL), math.floor(z / CELL))
                roof = triangulate(rings)
                if not roof:
                    continue
                height, source = height_for(kind, tags, abs(area(rings[0])))
                house_sources[source] += 1
                houses[cell].append((key * 1024 + part_index, x, relief.sample(x, z) - .2, z, height, rings, roof))

        rows = db.execute("SELECT osm_id, highway, other_tags, geom FROM lines WHERE highway IS NOT NULL ORDER BY rowid")
        for osm_id, tag, raw_tags, blob in rows:
            if tag in {"proposed", "construction", "raceway", "platform", "elevator"}:
                continue
            tags = dict(TAG.findall(raw_tags or ""))
            if tags.get("tunnel") not in (None, "no"):
                continue
            path = tag in PATHS
            width = number(tags.get("width")) or (1.8 if path else WIDTHS.get(tag.replace("_link", ""), 4.))
            kind = 0 if path else 2 if width >= 5 else 1
            bridge = tags.get("bridge") not in (None, "no")
            for line in geometry(blob) or []:
                if len(line) < 2:
                    continue
                by_cell = defaultdict(list)
                for a, b in zip(line, line[1:]):
                    # A near-horizontal or vertical line still occupies a tile row.
                    domain = (min(a[0], b[0]), min(a[1], b[1]),
                              max(a[0], b[0]) + 1e-7, max(a[1], b[1]) + 1e-7)
                    for cell in cells(domain):
                        if cell not in coverage:
                            continue
                        cut = cut_segment(a, b, bounds_of(cell, limits))
                        if not cut:
                            continue
                        part = by_cell[cell]
                        if part and math.dist(part[-1][-1], cut[0]) < .02:
                            part[-1].append(cut[1])
                        else:
                            part.append(list(cut))
                length = sum(math.dist(a, b) for a, b in zip(line, line[1:]))
                first, last = relief.sample(*line[0]), relief.sample(*line[-1])
                for cell, segments in by_cell.items():
                    for n, segment in enumerate(segments):
                        points = []
                        for a, b in zip(segment, segment[1:]):
                            d = math.dist(a, b)
                            if d < .02:
                                continue
                            count = max(1, math.ceil(d / 10))
                            for i in range(count):
                                t = i / count
                                points.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                        if not points:
                            continue
                        points.append(segment[-1])
                        def altitude(p):
                            # Bridge decks use a continuous grade between their endpoints.
                            if bridge and length > 2:
                                f = min(1., math.dist(line[0], p) / max(math.dist(line[0], line[-1]), 1.))
                                return first + (last - first) * f + .6
                            x, z = p
                            # Match the Unity terrain triangles rather than sampling a finer, different surface.
                            step = CELL / STEPS
                            ax, az = math.floor(x / step) * step, math.floor(z / step) * step
                            u, v = (x - ax) / step, (z - az) / step
                            h00, h11 = relief.sample(ax, az), relief.sample(ax + step, az + step)
                            if v >= u:
                                h01 = relief.sample(ax, az + step)
                                return h00 + (h01 - h00) * v + (h11 - h01) * u
                            h10 = relief.sample(ax + step, az)
                            return h00 + (h10 - h00) * u + (h11 - h10) * v
                        road_segments[cell].append((int(osm_id) * 1024 + n, width, kind,
                                                    [(x, z, altitude((x, z))) for x, z in points]))

        rows = db.execute("""SELECT geom FROM multipolygons
                             WHERE "natural" = 'water' OR other_tags LIKE '%"waterway"=>"riverbank"%' ORDER BY rowid""")
        for (blob,) in rows:
            for rings in geometry(blob) or []:
                rings = tidy(rings)
                if not rings:
                    continue
                for tri in triangulate(rings):
                    for cell in cells(box(tri)):
                        if cell not in coverage:
                            continue
                        polygon = crop_polygon(tri, bounds_of(cell, limits))
                        for i in range(1, len(polygon) - 1):
                            water[cell].append((polygon[0], polygon[i], polygon[i + 1]))

    payloads = [pack_tile(cell, relief, houses[cell], road_segments[cell], water[cell]) for cell in tiles]
    pos = 8 + 16 * len(tiles)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    with temporary.open("wb") as file:
        file.write(struct.pack("<4sI", b"KMC1", len(tiles)))
        for cell, data in zip(tiles, payloads):
            file.write(struct.pack("<iiii", *cell, pos, len(data)))
            pos += len(data)
        for data in payloads:
            file.write(data)
    temporary.replace(output)
    print(f"KMC1: {len(tiles)} участков, {sum(house_sources)} зданий, "
          f"{sum(map(len, road_segments.values()))} отрезков дорог, {sum(map(len, water.values()))} водных граней.")
    print(f"Высоты: {relief.width} × {relief.height}, {min(relief.values):.1f}–{max(relief.values):.1f} м.")
    print(f"Дома по источникам высоты: явно {house_sources[0]}, этажность {house_sources[1]}, типовая {house_sources[2]}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("osm", type=Path)
    parser.add_argument("relief", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    field = Relief(args.relief)
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(args.osm) as archive:
            sources = [entry for entry in archive.namelist() if entry.endswith(".gpkg")]
            if len(sources) != 1:
                raise ValueError("Ожидается один GeoPackage")
            database = Path(tmp) / "city.gpkg"
            database.write_bytes(archive.read(sources[0]))
        generate(database, field, args.output)


if __name__ == "__main__":
    main()
