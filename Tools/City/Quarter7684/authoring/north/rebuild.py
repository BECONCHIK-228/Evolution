"""Rebuild original city assets independently, outside the live Unity project."""
from pathlib import Path
import argparse, os, shutil, subprocess, sys
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--out",type=Path,required=True);ap.add_argument("--blender",type=Path);args=ap.parse_args()
 out=args.out.expanduser().resolve(); src=Path(__file__).resolve().parent
 if out==src or (out.exists() and (not out.is_dir() or any(out.iterdir()))):ap.error("--out must be a new or empty directory.")
 if "Assets" in out.parts:ap.error("Choose a scratch directory, not a Unity Assets tree.")
 exe=args.blender or shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
 if not Path(exe).is_file():ap.error("Blender not found; supply --blender.")
 try:import PIL,numpy
 except ImportError:ap.error("Install Pillow and NumPy in this Python environment first.")
 out.mkdir(parents=True,exist_ok=True)
 for d in ("source","models","textures","reference"):(out/d).mkdir()
 for name in ("model.py","paint.py","layout.py","check.py","yandex-entrances.json"):
  shutil.copyfile(src/name,out/"source"/name)
 for house in src.glob("house-*.json"):shutil.copyfile(house,out/"source"/house.name)
 env=os.environ.copy();env.pop("Q7684_REBUILD",None)
 for name in ("layout","paint"):subprocess.run([sys.executable,str(out/"source"/(name+".py"))],check=True,env=env)
 for name in ("model","check"):
  subprocess.run([str(exe),"-b","-t","2","--python-exit-code","1","-P",str(out/"source"/(name+".py"))],check=True,env=env)
 print("Created:",out/"integration_manifest.json")
if __name__=="__main__":main()
