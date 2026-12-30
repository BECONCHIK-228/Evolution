"""Resolve installed local fonts; no font licensing files are bundled. Match Mac baseline styles if possible."""
import os,pathlib
def name(face):
 p=pathlib.Path
 roots=[p(os.environ['WEST_FONT_DIR'])] if os.environ.get('WEST_FONT_DIR') else []
 roots += [p('/System/Library/Fonts/Supplemental'),p('C:/Windows/Fonts'),p('/usr/local/share/fonts'),p('/usr/share/fonts/truetype/msttcorefonts'),p('/usr/share/fonts/truetype/liberation2'),p('/usr/share/fonts/truetype/dejavu')]
 win={'Arial':'arial.ttf','Arial Bold':'arialbd.ttf','Arial Black':'ariblk.ttf','Arial Narrow Bold':'arialnb.ttf','Arial Bold Italic':'arialbi.ttf'}
 variants=[face+'.ttf',win.get(face,face+'.ttf'),('LiberationSans-BoldItalic.ttf' if 'Italic' in face else ('LiberationSans-Bold.ttf' if any(k in face for k in ('Bold','Black')) else 'LiberationSans-Regular.ttf')),('DejaVuSans-BoldOblique.ttf' if 'Italic' in face else ('DejaVuSans-Bold.ttf' if any(k in face for k in ('Bold','Black')) else 'DejaVuSans.ttf'))]
 for f in variants:
  for root in roots:
   if (root/f).is_file():return str(root/f)
 raise FileNotFoundError(f'{face}: supply installed Cyrillic-capable fonts via WEST_FONT_DIR')
