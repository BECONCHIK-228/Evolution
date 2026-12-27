"""Build the offline editor map from the same GeoPackage and City.bytes using Blender Python."""
import sqlite3
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from import_city import CELL, TAG, geometry, box


def build(database, assets):
    folder = assets / "Editor" / "Atlas"
    folder.mkdir(exist_ok=True)
    addresses = set()
    borders = []
    with sqlite3.connect(database.resolve().as_uri() + "?immutable=1", uri=True) as db:
        for tags, blob in db.execute("SELECT other_tags, geom FROM multipolygons WHERE other_tags LIKE '%addr:housenumber%'"):
            fields = dict(TAG.findall(tags))
            street = fields.get("addr:street") or fields.get("addr:place")
            number = fields.get("addr:housenumber")
            parts = geometry(blob)
            if street and number and parts:
                x, z, right, top = box(parts[0][0])
                addresses.add(f"{street} {number}\t{(x+right)/2:.1f}\t{(z+top)/2:.1f}")
        for name, blob in db.execute("SELECT name, geom FROM multipolygons WHERE admin_level='9' AND name LIKE '%район' ORDER BY name"):
            for part in geometry(blob):
                for ring in part:
                    borders.append(name + "\t" + " ".join(f"{x:.1f},{z:.1f}" for x, z in ring))
    (folder / "Addresses.txt").write_text("\n".join(sorted(addresses)), encoding="utf-8")
    (folder / "Districts.txt").write_text("\n".join(borders), encoding="utf-8")
    print(len(addresses), "addresses,", len(borders), "boundary rings")

    data = (assets / "Resources/Kemerovo/City.bytes").read_bytes()
    count, = struct.unpack_from("<I", data, 4)
    tiles = list(struct.iter_unpack("<4i", data[8:8 + 16 * count]))
    left = min(t[0] for t in tiles) * CELL
    top = (1 + max(t[1] for t in tiles)) * CELL
    width = ((1 + max(t[0] for t in tiles)) * CELL - left) // 16
    height = (top - min(t[1] for t in tiles) * CELL) // 16
    pixels = [bytearray(b"\x00" + bytes.fromhex("243833") * width) for _ in range(height)]

    def span(y, a, b, color):
        a, b = max(0, int(a)), min(width, int(b) + 1)
        if 0 <= y < height and b > a:
            pixels[y][1 + a * 3:1 + b * 3] = color * (b - a)

    def polygon(points, color):
        for y in range(int(min(p[1] for p in points)), int(max(p[1] for p in points)) + 1):
            xs = sorted(a + (y-b)*(c-a)/(d-b) for (a,b),(c,d) in zip(points,points[1:]+points[:1])
                        if (b > y) != (d > y))
            for a,b in zip(xs[::2],xs[1::2]):
                span(y, a, b, color)

    for x,z,pos,length in tiles:
        ox, oy = (x*CELL-left)/16, (top-z*CELL)/16
        def screen(a, b):
            return ox+a/16, oy-b/16

        def read(fmt):
            nonlocal pos
            values = struct.unpack_from(fmt, data, pos)
            pos += struct.calcsize(fmt)
            return values

        end = pos+length
        pos += 4356
        for _ in range(read("<i")[0]):
            polygon([screen(a,b) for a,_,b in (read("<3f") for _ in range(3))], bytes.fromhex("367da2"))
        for _ in range(read("<i")[0]):
            _,w,kind,n = read("<qfBH")
            path = [screen(a,b) for a,_,b in (read("<3f") for _ in range(n))]
            if kind:
                color = bytes.fromhex("f0c47e" if w >= 8 else "92a6a2")
                for (a,b),(c,d) in zip(path,path[1:]):
                    n = 1+int(max(abs(a-c),abs(b-d)))
                    for i in range(n+1):
                        px = a+(c-a)*i/n
                        span(int(b+(d-b)*i/n),px,px+(w>=8),color)
        for _ in range(read("<i")[0]):
            _,cx,_,cz,_,rings = read("<qffffH")
            for r in range(rings):
                ring = [screen(cx+a,cz+b) for a,b in (read("<ff") for _ in range(read("<H")[0]))]
                polygon(ring, bytes.fromhex("58716b" if r==0 else "243833"))
            triangles, = read("<H")
            pos += triangles*24
        assert pos == end

    def chunk(tag, payload):
        return struct.pack(">I",len(payload))+tag+payload+struct.pack(">I",zlib.crc32(tag+payload))
    header = struct.pack(">2I5B",width,height,8,2,0,0,0)
    (folder/"Overview.png").write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)
        +chunk(b"IDAT",zlib.compress(b"".join(pixels)))+chunk(b"IEND",b""))
    (folder/"Bounds.txt").write_text(f"{left} {top} {width*16} {height*16}")


if __name__ == "__main__":
    build(*(Path(arg) for arg in sys.argv[sys.argv.index("--")+1:]))
