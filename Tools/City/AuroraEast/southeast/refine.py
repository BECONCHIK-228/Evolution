from pathlib import Path
R=Path(__file__).parent
p=R/'atlas.py';s=p.read_text();s=s.replace("for k,(t,bg,fg) in brands.items():", """for j in range(4):
 im=Image.new('RGB',(N,N));d=ImageDraw.Draw(im);c=[(132,157,166),(120,142,152),(148,165,164),(117,139,145)][j];
 for y in range(N):
  fac=1.06-y/N*.22;d.line((0,y,N,y),fill=tuple(round(q*fac) for q in c))
 d.line((2,0,2,255),fill=(191,198,193),width=3);d.line((252,0,252,255),fill=(100,113,117),width=2);put('pane'+str(j),im)
brands.update({'tc7':('7Я',(173,148,74),(21,68,124)),'tcL':('СЕМЕЙНЫЙ',(173,148,74),(26,60,104)),'tcR':('ТОРГОВЫЙ',(173,148,74),(26,60,104)),'tcc':('ЦЕНТР',(169,139,65),(26,60,104))});
for k,(t,bg,fg) in brands.items():""");s=s.replace("ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',95)","ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',151 if k in ('tc7','tcR','tcL','tcc','med','fix','kb','farm','magn') else 95)");s=s.replace("d.text((512,86),t,font=ff,anchor='mm',fill=fg);put(k,im.resize((256,256),Image.Resampling.LANCZOS))","""d.text((512,86),t,font=ff,anchor='mm',fill=fg)
 if k in ('tc7','tcL','tcR','tcc'):
  tw=d.textlength(t,font=ff);im=im.crop((max(0,int(512-tw/2-8)),3,min(1024,int(512+tw/2+8)),176))
 put(k,im.resize((256,256),Image.Resampling.LANCZOS))""");p.write_text(s)
p=R/'build.py';s=p.read_text().replace('def mesh(key,lod):',"exec((S/'accent.py').read_text())\n\ndef mesh(key,lod):");s=s.replace("if coll:\n   for s,k in doors:steps(e,s,k,False,True)","if coll:\n   if street and key=='109':glassend(e,N,P,False,True)\n   for s,k in doors:\n    if k!='clinic':steps(e,s,k,False,True)");s=s.replace("elif street and high:fac=[(L*.51,L*.83)]","elif street and high:fac=[]");s=s.replace("if not end and (j%5", "if street and high:continue\n   if not end and (j%5");a=s.index("  if street and high:\n   for j in range(7)");b=s.index("  if near and not end:\n   M.group='Roof plant'",a);s=s[:a]+"  if street and high:glassend(e,N,P,near,False)\n  if not end and high:crown(e,H,near)\n  for s,k in doors:\n   if k!='clinic':steps(e,s,k,near,False)\n"+s[b:];a=s.index('    e.face(.19*L,.83*L');b=s.index('\n   if i==3:',a);s=s[:a]+"""    # Blue central emblem physically rises above roof; two separate wordmarks sized for street-level viewing.
    e.box(.451*L,.549*L,-.12,.31,6.42,8.52,'ochreclad');e.face(.456*L,.544*L,6.77,8.48,.329,'tc7');e.face(.305*L,.446*L,6.44,7.23,.226,'tcR');e.face(.554*L,.706*L,6.44,7.23,.226,'tcL');e.face(.457*L,.543*L,6.37,6.77,.33,'tcc');e.face(.516*L,.635*L,2.85,3.58,.48,'fix');e.face(.393*L,.512*L,2.85,3.58,.48,'kb')"""+s[b:];p.write_text(s)
