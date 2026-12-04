import bpy, sys, os, math, mathutils
import numpy as np
glb, outdir = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
for o in bpy.data.objects:
    if o != ob: o.select_set(False)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
V = np.array([tuple(v.co) for v in ob.data.vertices])
# PCA on lower body (exclude ears/head top) xy
body = V[V[:, 2] < 0.2]
xy = body[:, :2] - body[:, :2].mean(0)
w, vec = np.linalg.eigh(np.cov(xy.T)); ax = vec[:, w.argmax()]
if ax[0] < 0: ax = -ax
ang = math.atan2(ax[1], ax[0]); print('angle deg', math.degrees(ang))
R = mathutils.Matrix.Rotation(-ang, 4, 'Z')
ob.data.transform(R)
V = np.array([tuple(v.co) for v in ob.data.vertices])
mn = V.min(0); mx = V.max(0)
T = mathutils.Matrix.Translation((-(mn[0]+mx[0])/2, -(mn[1]+mx[1])/2, -mn[2]))
ob.data.transform(T); ob.data.update()
V = np.array([tuple(v.co) for v in ob.data.vertices])
mn = V.min(0); mx = V.max(0); print('min', mn.round(3), 'max', mx.round(3))
np.save(os.path.join(outdir, 'verts.npy'), V)
H = mx[2]
low = V[V[:, 2] < 0.1 * H]
rng = np.random.default_rng(1); best=None
for trial in range(8):
    C = low[rng.choice(len(low), 4, replace=False), :2]
    for _ in range(60):
        d = ((low[:, None, :2] - C[None]) ** 2).sum(-1); lab = d.argmin(1)
        C = np.array([low[lab == k, :2].mean(0) if (lab == k).any() else C[k] for k in range(4)])
    sse = ((low[:, :2] - C[lab]) ** 2).sum()
    if best is None or sse < best[0]: best = (sse, C.copy(), lab.copy())
_, C, lab = best
for k in np.argsort(C[:, 0]):
    p = low[lab == k]; print('paw x%.3f y%.3f n%d xr[%.2f,%.2f] yr[%.2f,%.2f]' % (C[k,0], C[k,1], len(p), p[:,0].min(), p[:,0].max(), p[:,1].min(), p[:,1].max()))
for x in np.linspace(mn[0], mx[0], 18):
    s = V[np.abs(V[:, 0] - x) < 0.05]
    if len(s): print('x %.2f y[%.2f,%.2f] z[%.2f,%.2f]' % (x, s[:,1].min(), s[:,1].max(), s[:,2].min(), s[:,2].max()))
top = V[V[:, 2] > mx[2] - 0.3]
print('ear region x', top[:,0].min().round(2), top[:,0].max().round(2), 'y', top[:,1].min().round(2), top[:,1].max().round(2))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, 'aligned.blend'))
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'; scn.display.shading.color_type = 'TEXTURE'
scn.render.resolution_x = scn.render.resolution_y = 600
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.4
cz = mx[2] / 2
for name, loc, rot in [('side', (0, -5, cz), (math.pi/2, 0, 0)), ('top', (0, 0, 5), (0, 0, 0)), ('bottom', (0, 0, -5), (math.pi, 0, 0)), ('front', (5, 0, cz), (math.pi/2, 0, math.pi/2))]:
    cam.location = loc; cam.rotation_euler = rot
    scn.render.filepath = os.path.join(outdir, f'al_{name}.png'); bpy.ops.render.render(write_still=True)
