import bpy, bmesh, sys, os
from mathutils.bvhtree import BVHTree
blend, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
def body_bvh():
    pr=ob.copy(); pr.data=ob.data.copy(); pr.modifiers.clear(); bpy.context.scene.collection.objects.link(pr)
    for o in bpy.data.objects: o.select_set(False)
    pr.select_set(True); bpy.context.view_layer.objects.active=pr
    m=pr.modifiers.new('rm','REMESH'); m.mode='VOXEL'; m.voxel_size=0.025; bpy.ops.object.modifier_apply(modifier='rm')
    bm=bmesh.new(); bm.from_mesh(pr.data); t=BVHTree.FromBMesh(bm); bm.free(); bpy.data.objects.remove(pr,do_unlink=True); return t
total=0
for rnd in range(3):
    bvh=body_bvh(); me=ob.data; bm=bmesh.new(); bm.from_mesh(me); kill=[]
    for f in bm.faces:
        c=f.calc_center_median()
        if c.x<0.45 or c.z<0.2 or c.z>1.05: continue
        e=[x.calc_length() for x in f.edges]; mx=max(e); thin=f.calc_area()/(mx*mx+1e-12)
        loc,nrm,_,_=bvh.find_nearest(c); o=(c-loc).dot(nrm) if loc else 0
        muzzle = c.x>0.62 and 0.38<c.z<0.9
        if o>0.02 or (o>0.001 and thin<0.1 and mx>0.01) or (muzzle and thin<0.07 and mx>0.018): kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(me); me.update(); bm.free(); total+=len(kill); print('round',rnd,'removed',len(kill))
print('total removed',total,'verts',len(ob.data.vertices))
bpy.ops.wm.save_as_mainfile(filepath=out)
