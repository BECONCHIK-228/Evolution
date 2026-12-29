from pathlib import Path
w=Path(__file__).parent;t=(w/'original_build_houses.py').read_text();i=t.index("if key=='83':\n Fmain=F(")
t=t[:i]+'\n'+(w/'privet_corner_module.py').read_text()+'\n'+t[i:]
t=t.replace("fontpath=Path('/usr/share/fonts/truetype/dejavu')","fontpath=Path(os.environ.get('S83_FONT_DIR',W))")
t=t.replace("('shopTurquoise',(.12,.49,.51),.21,.44,None)","('shopTurquoise',(.025,.85,.88),.06,.55,None)")
# Skip original duplicate avenue corner storefront and old zig-zags. All other
# shops and logo calls unchanged; later source generation deterministic.
t=t.replace("  shopfront(f,'Avenue_Shop_%02d'%(i+1),a,b,d,top,c,brand,bg,fg,second=two,accessible=ada)","  if brand=='ПРИВЕТ ИЗ СИБИРИ':continue\n  shopfront(f,'Avenue_Shop_%02d'%(i+1),a,b,d,top,c,brand,bg,fg,second=two,accessible=ada)")
# source north loop skips target first shop before generic storefront generation.
t=t.replace(" for i,(a,b,d,top,c,brand,bg,fg,ada) in enumerate(northSpecs):\n  if i!=4:"," for i,(a,b,d,top,c,brand,bg,fg,ada) in enumerate(northSpecs):\n  if i==0:continue\n  if i!=4:")
# Preserve all original structural openings; only the last TWO avenue bays bow.
old="    balcony(f,f'Avenue_Balcony_{group0+1:02d}',p,q,z+.04,fh,style,1.04,True,last=lev==4,idx=group0*8+lev*3+bi)"
new="    if group0==4 and bi in (1,2):avenue_bowed_loggia(f,p,q,z+.04,lev,bi)\n    else:balcony(f,f'Avenue_Balcony_{group0+1:02d}',p,q,z+.04,fh,style,1.04,True,last=lev==4,idx=group0*8+lev*3+bi)"
assert t.count(old)==1

# Function definition is inserted after front83 but before execution, available at call time.
t=t.replace(old,new)
# only north-corner first visual balcony is replaced; retain old wall openings.
t=t.replace("   balcony(f,g+'-balconies',a,b,zz+.05,fh,style,.89 if sculpt else .69,sculpt,last=lev==levels-1,idx=i+lev*7)","   if not (key=='83' and g=='north-outer-6' and (a+b)/2<3.6):\n    balcony(f,g+'-balconies',a,b,zz+.05,fh,style,.89 if sculpt else .69,sculpt,last=lev==levels-1,idx=i+lev*7)")
anchor="\nelse:\n # 83A five-story standalone brick residence."
assert t.count(anchor)==1;t=t.replace(anchor,"\n privet_corner(Fmain,F(ring[10],ring[0],'north-ground'))\n"+anchor,1)
assert "if brand=='ПРИВЕТ ИЗ СИБИРИ':continue" in t and "if i==0:continue" in t
t=t.replace('collections={};objects=[]',(w/'preserve_original_objects.py').read_text()+chr(10)+'collections={};objects=[]')
(w/'build_houses.py').write_text(t)
