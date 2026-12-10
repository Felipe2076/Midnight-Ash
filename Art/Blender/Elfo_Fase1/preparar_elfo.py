"""Blender 5.2.2. Run on a COPY of Midnight_Ash_Combate_V3.blend in Object Mode.
Produces only the elf rig (phase 1). Set OUTPUT if the .blend is elsewhere.
The new quad bands follow the original surface; UV seams are kept per corner.
"""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
from collections import defaultdict
from statistics import median

if not bpy.app.background or Path(bpy.data.filepath).name != 'Midnight_Ash_Combate_V3.blend':
    raise RuntimeError('Ejecutar en segundo plano sobre Midnight_Ash_Combate_V3.blend. Consulta LEEME.md.')

OUTPUT = Path(bpy.data.filepath).parent / "Elfo_Fase1"
OUTPUT.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene; scene.frame_set(1)
rig=bpy.data.objects['Rig Elfo']; elf=bpy.data.objects['Elfo aristócrata']
assert rig.type=='ARMATURE' and elf.parent==rig
assert all(abs(x-1)<1e-5 for o in (rig,elf) for x in o.scale)
assert len(elf.data.uv_layers)==1 and len(elf.data.materials)==1
source=elf.data; B=rig.data.bones
source.calc_loop_triangles()
report={'base':bpy.data.filepath,'input_vertices':len(source.vertices),'input_triangles':len(source.loop_triangles),'input_bones':len(B)}
# Rebuild the game surface from the textured master. Weld BEFORE reduction so
# each UV boundary survives as a corner seam rather than two independent edges.
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
master=Path(bpy.data.filepath).parent/'Midnight_Ash_Elfo_y_Lobo.blend'
assert master.is_file(),f"Falta el modelo maestro: {master}"
with bpy.data.libraries.load(str(master),link=False) as (available,loaded):
    assert 'Elfo aristócrata' in available.meshes
    loaded.meshes=['Elfo aristócrata']
hi=loaded.meshes[0]
surf=bpy.data.objects.new('Superficie temporal',hi);scene.collection.objects.link(surf)
# The high density master is centred in local coordinates. Match the calibrated
# height of the rest mesh, independently of any active pose.
hi_z=max(v.co.z for v in hi.vertices)-min(v.co.z for v in hi.vertices)
old_z=max(v.co.z for v in source.vertices)-min(v.co.z for v in source.vertices)
hi.transform(Matrix.Scale(old_z/hi_z,4))
bpy.ops.object.select_all(action='DESELECT');surf.select_set(True);bpy.context.view_layer.objects.active=surf
weld=surf.modifiers.new('Soldar antes de reducir','WELD');weld.merge_threshold=.000014
bpy.ops.object.modifier_apply(modifier=weld.name)
md=surf.modifiers.new('Reducir sobre superficie conectada','DECIMATE');md.ratio=.014;md.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier=md.name)
restverts=[v.co.copy() for v in source.vertices];restfaces=[list(p.vertices) for p in source.polygons]
tree=BVHTree.FromPolygons(restverts,restfaces,all_triangles=True)
oldnames=[g.name for g in elf.vertex_groups]
oldweights=[{oldnames[g.group]:g.weight for g in v.groups} for v in source.vertices]
newgroups=[surf.vertex_groups.new(name=n) for n in oldnames];index={n:i for i,n in enumerate(oldnames)}
for v in surf.data.vertices:
    hit,no,idx,dist=tree.find_nearest(v.co)
    tri=restfaces[idx];co=[restverts[i] for i in tri];ws=poly_3d_calc(co,hit)
    ww=defaultdict(float)
    for i,fac in zip(tri,ws):
        for n,val in oldweights[i].items():ww[n]+=max(0,fac)*val
    for n,val in ww.items():
        if val>1e-8:newgroups[index[n]].add([v.index],val,'REPLACE')
source=surf.data

# The mesh's UV islands have duplicated geometric vertices. Weld the exact locations
# while retaining normals and UV coordinates at face corners.
coords=[];weights=[];ids={};remap=[];counts=[]
for v in source.vertices:
    key=tuple(round(a,6) for a in v.co)
    i=ids.get(key)
    if i is None:
        i=len(coords);ids[key]=i;coords.append(v.co.copy());weights.append(defaultdict(float));counts.append(0)
    remap.append(i);counts[i]+=1
    for g in v.groups:weights[i][surf.vertex_groups[g.group].name]+=g.weight
for i,w in enumerate(weights):
    for n in w:w[n]/=counts[i]
uv=source.uv_layers.active.data; normals=source.corner_normals
faces=[]
for p in source.polygons:
    corners=[(remap[source.loops[j].vertex_index],uv[j].uv.copy(),normals[j].vector.copy()) for j in p.loop_indices]
    if len({c[0] for c in corners})==len(corners) and p.area>1e-14:faces.append(corners)
report['welded_surface_vertices']=len(coords)
report['zones']={}
def interp(a,b,t):
    keys=set(a)|set(b);return {k:(1-t)*a.get(k,0)+t*b.get(k,0) for k in keys}

def ring_at(label,center,axis,radius,width):
    distances=[(p-center).dot(axis)+.000000119 for p in coords]
    hit={};links=defaultdict(set);lookup=defaultdict(list)
    for fi,face in enumerate(faces):
        es=[]
        for a,b in zip(face,face[1:]+face[:1]):
            i,j=a[0],b[0]
            if (distances[i]>0)==(distances[j]>0):continue
            if distances[i]>0:i,j=j,i
            e=(i,j);es.append(e)
            if e not in hit:hit[e]=coords[i].lerp(coords[j],-distances[i]/(distances[j]-distances[i]))
        if len(es)==2:
            a,b=es;links[a].add(b);links[b].add(a);lookup[a].append(fi);lookup[b].append(fi)
    unseen=set(links);options=[]
    while unseen:
        seed=next(iter(unseen));todo=[seed];component=set()
        while todo:
            e=todo.pop()
            if e not in unseen:continue
            unseen.remove(e);component.add(e);todo.extend(links[e]-component)
        if len(component)<8 or any(len(links[e])!=2 for e in component):continue
        av=sum((hit[e] for e in component),Vector())/len(component)
        d=(av-center).length
        if max((hit[e]-center).length for e in component)<=radius:options.append((d,component))
    if not options:return 0
    component=min(options,key=lambda a:a[0])[1]
    indices=sorted({f for e in component for f in lookup[e]});cuts={}
    for i,j in component:
        span=distances[j]-distances[i];mid=-distances[i]/span
        half=min(width/span,mid*.75,(1-mid)*.75)
        for rank,t in enumerate([mid-half,mid+half]):
            cuts[(i,j,rank)]=(len(coords),t)
            coords.append(coords[i].lerp(coords[j],t));weights.append(interp(weights[i],weights[j],t))
    for fi in indices:
        face=faces[fi];lo=[];hi=[];strip=[]
        for a,b in zip(face,face[1:]+face[:1]):
            da,db=distances[a[0]],distances[b[0]]
            (lo if da<0 else hi).append(a)
            if (da<0)==(db<0):continue
            i,j=(a[0],b[0]) if da<0 else (b[0],a[0])
            band=[]
            for rank in [0,1]:
                k,t=cuts[i,j,rank]
                t=t if da<0 else 1-t
                corner=(k,a[1].lerp(b[1],t),a[2].lerp(b[2],t).normalized())
                (lo if rank==0 else hi).append(corner);band.append(corner)
            strip.extend(band if da<0 else band[::-1])
        faces[fi]=lo;faces.extend([strip,hi])
    return len(indices)

def zone(label,center,axis,radius,spacing):
    axis=axis.normalized()
    results=[ring_at(label,center+axis*spacing*k,axis,radius,spacing*.24) for k in (-1,0,1)]
    report['zones'][label]=results
    print(label,results,flush=True)

for side,sg in [('.L',1),('.R',-1)]:
    upper=B['UpperArm'+side];fore=B['Forearm'+side];hand=B['Hand'+side];shin=B['Shin'+side]
    limb=(upper.tail_local-upper.head_local).normalized()
    zone('Hombro'+side,upper.head_local+limb*.061,limb,.24,.008)
    zone('Axila'+side,upper.head_local+limb*.088,limb,.19,.009)
    zone('Codo'+side,fore.head_local,(fore.tail_local-upper.head_local),.18,.016)
    zone('Muneca'+side,hand.head_local,(fore.tail_local-fore.head_local),.16,.010)
    zone('Rodilla'+side,shin.head_local,Vector((sg*.02,0,-1)),.15,.014)
    # La túnica cubre las ingles con una sola superficie exterior.
zone('Pelvis_exterior',B['Hips'].head_local+Vector((0,0,-.045)),Vector((0,0,1)),.31,.016)
zone('Cintura',B['Spine'].head_local+Vector((0,0,-.025)),Vector((0,0,1)),.24,.012)

mesh=bpy.data.meshes.new('Elfo | superficie articulada')
mesh.from_pydata(coords,[],[[c[0] for c in face] for face in faces]);mesh.update()
mesh.materials.append(source.materials[0])
uvout=mesh.uv_layers.new(name=source.uv_layers.active.name)
uvout.data.foreach_set('uv',[x for face in faces for c in face for x in c[1]])
for p in mesh.polygons:p.use_smooth=True
mesh.normals_split_custom_set([c[2] for face in faces for c in face])
elf.data=mesh
# Rebase the armature AND mesh coordinates together to put the Root at floor level.
floor=min(v.co.z for v in mesh.vertices)
rise=Matrix.Translation((0,0,-floor))
rig.animation_data_clear();rig.parent=None;rig.matrix_world=Matrix.Identity(4)
rig.data.transform(rise);mesh.transform(rise)
elf.matrix_parent_inverse=Matrix.Identity(4);elf.matrix_basis=Matrix.Identity(4)
for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
ed=rig.data.edit_bones;root=ed.new('Root');root.head=(0,0,0);root.tail=(0,0,.14);root.use_deform=False;ed['Hips'].parent=root
helpers=[]
for side in ['.L','.R']:
    for part,parent,child in [('GiroBrazo','UpperArm','Forearm'),('GiroAntebrazo','Forearm','Hand')]:
        p=ed[parent+side];n=part+side;extra=ed.new(n)
        extra.head=p.head.lerp(p.tail,.49);extra.tail=p.tail.copy();extra.roll=p.roll;extra.parent=p
        helpers.append((n,parent+side,child+side))
bpy.ops.object.mode_set(mode='OBJECT')
# Extract the child's local twist via Blender's swing/twist decomposition. Positive
# and negative twists are supported. Bake helpers on the later FBX animation export.
for n,parent,child in helpers:
    pb=rig.pose.bones[n];pb.rotation_mode='XYZ'
    drv=pb.driver_add('rotation_euler',1).driver
    var=drv.variables.new();var.name='twist';var.type='TRANSFORMS'
    tar=var.targets[0];tar.id=rig;tar.bone_target=child;tar.transform_type='ROT_Y';tar.transform_space='LOCAL_SPACE';tar.rotation_mode='SWING_TWIST_Y'
    drv.expression='0.55 * twist'
    b=rig.data.bones[parent];vec=b.tail_local-b.head_local
    for i,w in enumerate(weights):
        if w.get(parent,0)<=0:continue
        f=max(0,min(1,((mesh.vertices[i].co-b.head_local).dot(vec)/vec.length_squared-.22)/.64))
        transfer=w[parent]*(f*f*(3-2*f))*.86;w[parent]-=transfer;w[n]=transfer
elf.vertex_groups.clear()
groups={b.name:elf.vertex_groups.new(name=b.name) for b in rig.data.bones if b.use_deform}
for i,w in enumerate(weights):
    entries=sorted(((v,n) for n,v in w.items() if n in groups and v>1e-8),reverse=True)[:4]
    assert entries,(i,w);total=sum(v for v,n in entries)
    for v,n in entries:groups[n].add([i],v/total,'REPLACE')
mesh.calc_loop_triangles()
report.update(vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles),quads=sum(len(p.vertices)==4 for p in mesh.polygons),bones=len(rig.data.bones),max_influences=max(len(v.groups) for v in mesh.vertices),max_weight_error=max(abs(sum(w.weight for w in v.groups)-1) for v in mesh.vertices),root=list(rig.data.bones['Root'].head_local))
assert report['max_influences']<=4 and report['max_weight_error']<.00001
for obj in list(scene.objects):
    if obj not in (rig,elf) and obj.type not in ('LIGHT','CAMERA') and obj.name!='Suelo de estudio':
        bpy.data.objects.remove(obj,do_unlink=True)
# Strip V3 demo actions from the new file; source V3 remains the separate motion archive.
for act in list(bpy.data.actions):bpy.data.actions.remove(act)
for marker in list(scene.timeline_markers):scene.timeline_markers.remove(marker)
cam=scene.camera;cam.animation_data_clear();cam.location=(.56,-5.5,1.48);cam.rotation_euler=(Vector((0,0,.95))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=2.04
scene.render.resolution_x=520;scene.render.resolution_y=620;scene.render.resolution_percentage=100;scene.cycles.samples=6
pb=rig.pose.bones
def reset():
    for b in pb:
        if not b.name.startswith('Giro'):b.matrix_basis=Matrix.Identity(4)
def rotate(name,axis,angle):
    b=pb[name];rest=b.bone.matrix_local.to_quaternion()
    b.rotation_mode='QUATERNION';b.rotation_quaternion=rest.inverted()@Quaternion(axis,math.radians(angle))@rest
def pose_asset(name):
    act=bpy.data.actions.new(name);rig.animation_data_create().action=act
    for b in pb:
        if b.name!='Root' and not b.name.startswith('Giro'):
            b.rotation_mode='QUATERNION'
            b.keyframe_insert('rotation_quaternion',frame=1,group=b.name)
    act.use_fake_user=True;act.asset_mark()
    rig.animation_data.action=None
def render(name):
    bpy.context.view_layer.update();scene.render.filepath=str(OUTPUT/(name+'.png'));bpy.ops.render.render(write_still=True)
reset();bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/'Elfo_Fase1_Rig.blend'),compress=True)
rotate('UpperArm.L',(0,1,0),-52);rotate('Shoulder.L',(0,1,0),-12)
rotate('Forearm.L',(1,0,0),-85)
pb['Hand.L'].rotation_mode='QUATERNION';pb['Hand.L'].rotation_quaternion=Quaternion((0,1,0),math.radians(75))
bpy.context.view_layer.update()
report['twist_test_degrees']=math.degrees(pb['GiroAntebrazo.L'].rotation_euler.y)
assert abs(report['twist_test_degrees']-41.25)<.1
render('Prueba_brazo');pose_asset('Prueba | Brazo y torsión')
reset();rotate('Thigh.R',(1,0,0),-55);rotate('Shin.R',(1,0,0),85)
rotate('Chest',(0,0,1),18);rotate('Forearm.R',(1,0,0),-65)
render('Prueba_pierna');pose_asset('Prueba | Paso alto')
reset();bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/'Elfo_Fase1_Rig.blend'),compress=True)
(OUTPUT/'Diagnostico.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))


