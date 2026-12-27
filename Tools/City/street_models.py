import bpy, math, sys
from pathlib import Path
out=Path(sys.argv[-1]).resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
colors={}
steel="304157"; wood="BB6933"; white="ECE2C7"; green="559735"; dark="296134"; bark="79523C"; yellow="F6AC27"; blue="2782BA"; red="C83A32"; gray="878887"
def part(color,pos,size,kind='box',rot=(0,0,0)):
    if kind=='box':bpy.ops.mesh.primitive_cube_add(size=1)
    if kind=='ball':bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.5)
    if kind=='cyl':bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.5,depth=1)
    if kind=='cone':bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=.5,depth=1)
    o=bpy.context.object
    o.location=pos;o.scale=size;o.rotation_euler=rot
    if color not in colors:
        mat=bpy.data.materials.new('City_'+color)
        mat.use_nodes=True
        rgba=[(v/255)**2.2 for v in bytes.fromhex(color)]+[1]
        mat.diffuse_color=rgba
        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=rgba
        colors[color]=mat
    o.data.materials.append(colors[color])
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if kind=='box' and min(size)>.024:
        mod=o.modifiers.new("Rounded edges","BEVEL")
        mod.width=min(.035,min(size)*.14)
        mod.segments=2
        mod.harden_normals=True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if kind=='cyl':
        for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
def save(name):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.context.object.name=name
    mesh=bpy.context.object.data
    mesh.calc_loop_triangles()
    print("TRI",name,len(mesh.loop_triangles))
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Z',axis_up='Y')
    bpy.ops.object.delete()
part(steel,(0,0,.5),(3,.14,1))
save("Board")
for name,color in [('Sedan',blue),('Taxi',yellow),('Hatch',red)]:
    # Longitudinal sections, tapering at the bumpers and roof.
    def shell(rows,paint):
        vertices=[]
        for y,w,lo,hi in rows:
            vertices.extend([(x,y,z) for x,z in [(-w*.93,lo),(-w,lo+.09),(-w,hi-.07),(-w*.87,hi),(w*.87,hi),(w,hi-.07),(w,lo+.09),(w*.93,lo)]])
        faces=[tuple(reversed(range(8))),tuple(range(len(vertices)-8,len(vertices)))]
        for n in range(0,len(vertices)-8,8):
            for i in range(8):
                k=n+(i+1)%8
                faces.append((n+i,k,k+8,n+i+8))
        data=bpy.data.meshes.new("Coachwork")
        data.from_pydata(vertices,[],faces)
        obj=bpy.data.objects.new("Coachwork",data)
        bpy.context.collection.objects.link(obj)
        data.materials.append(colors[paint])
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    part(color,(0,.05,.54),(1.72,3.8,.34))
    part(steel,(0,-2.14,.47),(1.71,.12,.19))
    shell([(-2.18,.81,.39,.79),(-1.9,.92,.35,.88),(-.94,.94,.33,.98),(.82,.94,.33,1.0),(1.85,.92,.35,.99),(2.09,.84,.42,.9)],color)
    rear=1.38 if name=='Hatch' else .96
    shell([(-1.09,.86,.81,.99),(-.36,.79,.92,1.5),(.26,.8,.93,1.54),(rear,.78,.92,1.48),(1.68,.84,.89,1.06)],steel)
    part(color,(0,(rear-.36)/2,1.514),(1.39,rear+.36,.064))
    for sign in [-1,1]:
        for y in [-1.34,1.34]:
            for x,r,c,depth in [(.91,.735,'141B23',.22),(1.025,.49,gray,.04),(1.05,.34,steel,.025),(1.068,.15,gray,.02)]:
                part(c,(sign*x,y,.37),(r,r,depth),'cyl',(0,math.pi/2,0))
            for i in range(5):
                ang=i*math.pi*.4
                part(gray,(sign*1.065,y+.118*math.cos(ang),.37+.118*math.sin(ang)),(.018,.19,.04),'box',(ang,0,0))
        part(color,(sign*.827,.18,1.21),(.075,.1,.51))
        part(color,(sign*.97,-.72,1.06),(.26,.16,.13))
        for y in [.04,1.07]:part(gray,(sign*.944,y,.84),(.026,.18,.04))
        part(steel,(sign*.944,.18,.66),(.012,.017,.54))
        part(white,(sign*.594,-2.18,.71),(.421,.05,.115))
        part(red,(sign*.59,2.095,.76),(.42,.05,.14))
        part(white,(0,sign*2.15-.045,.51),(.5,.025,.115))
    part('141B23',(0,-2.185,.68),(.71,.03,.13))
    for z in [.63,.68,.73]:part(gray,(0,-2.205,z),(.68,.015,.013))
    if name=='Taxi':part(yellow,(0,0,1.61),(.6,.24,.22))
    save(name)
for name,w,h,c in [('Kiosk',3,2.7,green),('Garage',3.6,2.5,gray),('Substation',4,3,steel)]:
    part(c,(0,0,h/2),(w,2.8,h))
    part(white,(0,0,h),(w+.3,3.1,.14))
    part(steel if name!='Substation' else gray,(0,-1.42,h*.46),(w*.84,.08,h*.80))
    if name=="Kiosk":
        part("89BCD2",(0,-1.48,1.44),(2.36,.04,1.18))
        for x in [-1.18,-.34,.34,1.18]:part(white,(x,-1.51,1.44),(.045,.05,1.18))
        part(wood,(0,-1.62,.84),(2.58,.42,.08))
        for x in range(-6,7):part(white if x%2 else red,(x*.23,-1.69,2.28),(.232,.74,.08),'box',(.31,0,0))
    else:
        for i in range(-9,10):part(gray if name=="Garage" else steel,(w*.041*i,-1.48,h*.46),(.028,.03,h*.79))
        part(steel,(0,-1.52,h*.46),(.055,.04,h*.8))
        for x in [-1,1]:
            part(white,(x*.11,-1.55,1.11),(.038,.05,.19))
            for z in [.48,1.84]:part('141B23',(x*w*.388,-1.52,z),(.18,.05,.084))
        if name=="Substation":
            part(yellow,(.67,-1.55,1.66),(.36,.025,.36),'box',(0,.785,0))
            for z in range(7):part(steel,(-.7,-1.55,.59+.07*z),(.62,.05,.036))
    save(name)
for name,r,h,c in [('Pole',.14,8,gray),('Bollard',.11,.8,steel),('Hydrant',.17,1,red),('Manhole',.4,.03,steel)]:
    part(c,(0,0,h/2),(2*r,2*r,h),'cyl')
    part(gray,(0,0,h*.88),(r*2.35,r*2.35,h*.08),'cyl')
    if name=='Pole':part(steel,(0,0,7.6),(2,.18,.12))
    if name=="Pole":
        for x in [-.84,-.35,.35,.84]:
            part(steel,(x,0,7.77),(.07,.07,.29),'cyl')
            for z in [7.78,7.85,7.92]:part(white,(x,0,z),(.16,.16,.042),'cyl')
    if name=="Bollard":
        for z in [.52,.61]:part(yellow,(0,0,z),(.225,.225,.037),'cyl')
    if name=="Hydrant":
        for x in [-.22,.22]:part(red,(x,0,.57),(.2,.2,.24),'cyl',(0,math.pi/2,0))
        part(steel,(0,0,.06),(.54,.54,.12),'cyl')
    if name=="Manhole":
        for i in range(-4,5):part(gray,(i*.065,0,.031),(.027,.6-abs(i)*.055,.009))
    save(name)
part(red,(0,0,.38),(.42,.42,.76),'cone')
part(white,(0,0,.33),(.27,.27,.12),'cyl')
part(steel,(0,0,.03),(.5,.5,.06))
save("Cone")
for name,w,h,c in [('Planter',1.3,.58,wood),('Box',.6,.6,wood),('Container',1.8,1.3,green),('Barrier',2.4,.7,gray)]:
    part(c,(0,0,h*.5),(w,.8,h))
    part(steel,(0,0,h*.9),(w+.1,.9,.09))
    if name=='Container':
        for x in [-.75,.75]:
            for y in [-.33,.33]:part(steel,(x,y,0),(.16,.16,.09),'cyl',(0,math.pi/2,0))
        for x in range(-3,4):part(dark,(x*.217,-.41,.63),(.043,.05,.87))
    if name=='Barrier':
        for x in range(-3,4):part(yellow,(x*.32,-.408,.34),(.15,.024,.52),'box',(0,.46,0))
    if name=='Box':
        for x in [-.25,.25]:part(bark,(x,-.412,.3),(.06,.046,.6))
    if name=='Planter':
        for x in [-.4,0,.4]:part(green,(x,0,h),(.55,.65,.6),'ball')
    save(name)
for name,c in [('Cable','141B23'),('Stripe',white),('Paving',gray),('Pipe',green),('Dirt',bark),('Sand','F6AC27'),('Rock',steel),('AC',white),('Balcony',gray),('Canopy',blue),('Poster',red)]:
    if name in ['Cable','Pipe']:
        part(c,(0,0,.5),(1,1,1),'cyl')
    elif name=='Rock':
        part(c,(0,0,.31),(1,.83,.62),'ball')
    elif name=='AC':
        part(c,(0,0,.32),(1,.41,.64))
        part(steel,(-.17,-.22,.32),(.48,.48,.05),'cyl',(math.pi/2,0,0))
        for i in range(-4,5):part(gray,(-.17,-.252,.32+i*.049),(.4,.02,.018))
    elif name=='Balcony':
        part(c,(0,0,.08),(3,1.3,.16))
        part(steel,(0,-.62,1.08),(3,.06,.06))
        for i in range(-9,10):part(c,(i*.16,-.62,.58),(.04,.04,1.04))
        for x in [-1.46,1.46]:part(c,(x,0,.58),(.06,1.24,1))
    elif name=='Canopy':
        part(c,(0,0,.28),(2.8,1.6,.12),'box',(.2,0,0))
        for x in [-1,1]:part(steel,(x,0,.12),(.08,1.48,.08))
    elif name=='Poster':
        part(white,(0,0,.5),(.74,.04,1))
        part(c,(0,-.024,.81),(.67,.01,.23))
        for i in range(6):part(steel,(0,-.024,.59-i*.08),(.54,.01,.018))
    else:part(c,(0,0,.005),(1,1,.01))
    save(name)
for x in [-.46,.46]:
    for y in [-.55,.55]:part(blue,(x,y,.93),(.075,.075,1.86),'cyl')
    part(blue,(x,0,1.86),(.08,1.17,.085))
    part(red,(x,-1.7,.88),(.08,2.77,.22),'box',(.54,0,0))
for i in range(6):part(yellow,(0,.56,.14+i*.24),(.89,.18,.06))
part(wood,(0,0,1.43),(1,1.2,.09))
part(yellow,(0,-1.7,.756),(.86,2.77,.06),'box',(.54,0,0))
save("Slide")
part('F6AC27',(0,0,.1),(2.54,2.54,.18))
for k in [-1,1]:
    part(red,(0,k*1.3,.16),(2.7,.1,.32))
    part(blue,(k*1.3,0,.16),(.1,2.5,.32))
    part(wood,(0,k*1.3,.34),(2.7,.26,.06))
save("Sandbox")
for x in [-1,1]:
    part(steel,(x,0,1.26),(.12,.12,2.52),'cyl')
    part(red,(x,0,2.54),(.16,.16,.08),'cyl')
part(yellow,(0,0,2.38),(2,.07,.07))
for i in range(7):part(blue,(.57,0,.29+i*.28),(.81,.057,.057))
part(steel,(.16,0,1.19),(.072,.072,2.38))
save("Gym")
for i in range(11):
    part(wood,((i-5)*.177,0,.79),(.148,.065,1.58))
for z in [.26,1.28]:part(bark,(0,.07,z),(2,.09,.13))
for x in [-.932,.932]:part(bark,(x,.085,.85),(.124,.15,1.7))
save("TimberFence")
for x in [-.32,.32]:
    part(gray,(x,0,1.57),(.049,.04,3.14))
    for z in [.1,1.46,2.93]:part(steel,(x,.15,z),(.042,.32,.045))
for i in range(11):part(gray,(0,0,.14+i*.282),(.64,.058,.052))
save("Ladder")
part(steel,(0,0,1.53),(.075,.075,3.06),'cyl')
for z in [2.26,2.97]:
    part(gray,(0,0,z),(.06,1.84,.045))
    for i in range(6):part(gray,(0,i*.32-.79,z),(.97-i*.1,.032,.029))
for x in [-.42,.42]:
    part(steel,(x,0,.5),(.04,.04,1.31),'cyl',(0,math.atan2(-x,.5),0))
save("Antenna")
part(steel,(0,0,.94),(.6,.56,1.84))
part(gray,(0,0,1.88),(.64,.58,.09))
part(white,(0,-.294,1.44),(.49,.04,.48))
part('141B23',(0,-.32,1.44),(.4,.02,.36))
for i in range(3):part(green,(0,-.34,1.54-i*.09),(.28,.023,.02))
part(yellow,(0,-.29,.89),(.12,.06,.12))
part(blue,(0,-.29,.52),(.53,.07,.36))
save("Meter")
for x in [-1,1]:
    part(steel,(x,0,1.28),(.12,.12,2.56),'cyl')
    part(gray,(x,0,.15),(.4,.4,.3),'cyl')
part(wood,(0,0,1.77),(2.5,.16,1.38))
part(white,(0,-.09,1.76),(2.34,.04,1.2))
for i in range(5):
    part([red,blue,green,gray,red][i],((i-2)*.44,-.12,1.92),(.34,.026,.64))
    for j in range(3):part(steel,((i-2)*.44,-.13,1.5-j*.083),(.3,.019,.018))
part(steel,(0,0,2.57),(2.73,.56,.097))
save("Notice")
for k in [-1,1]:
    part(blue,(1.1*k,0,.92),(.12,.11,1.84))
    for i in range(6):part(steel,(.18*k*i,0,.72),(.027,.027,1.28))
for z in [.06,1.36]:part(blue,(0,0,z),(2.2,.12,.1))
part(blue,(0,0,.7),(.1,.085,1.4))
part(white,(.12,-.07,1.01),(.22,.08,.045))
save("Gate")
