import bpy, sys, os, math, mathutils
import numpy as np
from mathutils import Vector, Quaternion
blend, outdir, render = sys.argv[-3], sys.argv[-2], sys.argv[-1] == '1'
bpy.ops.wm.open_mainfile(filepath=blend)
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
V = np.array([tuple(v.co) for v in ob.data.vertices])

def km(P, k, seed=0):
    rng = np.random.default_rng(seed); best = None
    for t in range(10):
        C = P[rng.choice(len(P), k, replace=False)]
        for _ in range(60):
            lab = ((P[:, None] - C[None]) ** 2).sum(-1).argmin(1)
            C = np.array([P[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
        s = ((P - C[lab]) ** 2).sum()
        if best is None or s < best[0]: best = (s, C, lab)
    return best[1], best[2]

c = 0.07  # body midline y
# front paws
fp = V[(V[:, 2] < 0.12) & (V[:, 0] > 0.12)]
FC, _ = km(fp[:, :2], 2); FC = FC[np.argsort(FC[:, 1])]
# hind paws
hp = V[(V[:, 2] < 0.12) & (V[:, 0] < 0.08)]
HC, hl = km(hp[:, 1:2], 2); order = np.argsort(HC[:, 0])
hind = []
for j in order:
    p = hp[hl == j]; hind.append((p[:, 0].min(), p[:, 0].max(), p[:, 1].mean()))
# ears
ep = V[V[:, 2] > 1.12]
EC, el = km(ep[:, :2], 2); ears = []
for j in np.argsort(EC[:, 1]):
    p = ep[el == j]; tip = p[p[:, 2].argmax()]
    base = p[p[:, 2] < p[:, 2].min() + 0.05].mean(0)
    ears.append((base, tip))
print('front', FC.round(3)); print('hind', np.round(hind, 3)); print('ears', [(b.round(2), t.round(2)) for b, t in ears])

arm = bpy.data.armatures.new('Rig'); ao = bpy.data.objects.new('Rig', arm)
bpy.context.scene.collection.objects.link(ao)
bpy.context.view_layer.objects.active = ao
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.edit_bones
def B(name, h, t, parent=None, deform=True, connect=False):
    b = eb.new(name); b.head = Vector(h); b.tail = Vector(t); b.roll = 0
    if parent: b.parent = eb[parent]; b.use_connect = connect
    b.use_deform = deform; return b
B('root', (-0.1, c, 0), (-0.1, c, 0.3), deform=False)
B('spine', (-0.25, c, 0.72), (0.15, c, 0.74), 'root')
B('hips', (-0.25, c, 0.72), (-0.78, c, 0.52), 'root')
B('tail', (-0.85, c, 0.45), (-1.06, c, 0.36), 'hips')
B('chest', (0.15, c, 0.74), (0.42, c, 0.82), 'spine', connect=True)
B('neck', (0.42, c, 0.82), (0.58, c, 0.95), 'chest', connect=True)
B('head', (0.58, c, 0.95), (1.02, c, 0.78), 'neck', connect=True)
for i, (s, (hx0, hx1, hy)) in enumerate(zip(('R', 'L'), hind)):
    y = c + (hy - c) * 0.85
    heel = hx0 + 0.06
    B(f'thigh.{s}', (heel + 0.2, y, 0.58), (heel + 0.42, y, 0.3), 'hips')
    B(f'shin.{s}', (heel + 0.42, y, 0.3), (heel, y, 0.1), f'thigh.{s}', connect=True)
    B(f'foot.{s}', (heel, y, 0.1), (hx1 - 0.02, hy, 0.03), f'shin.{s}', connect=True)
for s, (fx, fy) in zip(('R', 'L'), FC):
    y = c + (fy - c) * 0.9
    B(f'upperarm.{s}', (fx - 0.22, y, 0.6), (fx - 0.14, y, 0.32), 'chest')
    B(f'forearm.{s}', (fx - 0.14, y, 0.32), (fx - 0.05, y, 0.12), f'upperarm.{s}', connect=True)
    B(f'hand.{s}', (fx - 0.05, y, 0.12), (fx + 0.13, fy, 0.03), f'forearm.{s}', connect=True)
for s, (b, t) in zip(('R', 'L'), ears):
    B(f'ear.{s}', tuple(b), tuple(t), 'head')
bpy.ops.object.mode_set(mode='OBJECT')

# skin
def only(*objs, active=None):
    for o in bpy.data.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[-1]
proxy = ob.copy(); proxy.data = ob.data.copy(); proxy.name = 'proxy'
bpy.context.scene.collection.objects.link(proxy)
proxy.vertex_groups.clear()
only(proxy)
rm = proxy.modifiers.new('rm', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.022
bpy.ops.object.modifier_apply(modifier='rm')
dc = proxy.modifiers.new('dc', 'DECIMATE'); dc.ratio = min(1, 30000 / len(proxy.data.polygons))
bpy.ops.object.modifier_apply(modifier='dc')
print('proxy faces', len(proxy.data.polygons))
only(proxy, ao, active=ao)
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
pu = sum(1 for v in proxy.data.vertices if not v.groups)
print('proxy unweighted', pu, 'of', len(proxy.data.vertices))
for g in proxy.vertex_groups: ob.vertex_groups.new(name=g.name)
only(ob)
dt = ob.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = proxy
dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
bpy.ops.object.modifier_apply(modifier='dt')
bpy.data.objects.remove(proxy, do_unlink=True)
# head / whiskers region belongs to the head only
hg = ob.vertex_groups['head']; others = [g for g in ob.vertex_groups if g.name != 'head']
lock = [v.index for v in ob.data.vertices if v.co.x > 0.6 and v.co.z > 0.3]
for g in others: g.remove(lock)
hg.add(lock, 1.0, 'REPLACE')
print('head-locked', len(lock))
# small detached islands in the front half (whiskers) -> head
nv = len(ob.data.vertices); par = list(range(nv))
def fd(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for e in ob.data.edges:
    a_, b_ = fd(e.vertices[0]), fd(e.vertices[1])
    if a_ != b_: par[a_] = b_
from collections import defaultdict
pk = {}
for v in ob.data.vertices:
    k = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
    if k in pk:
        a_, b_ = fd(v.index), fd(pk[k])
        if a_ != b_: par[a_] = b_
    else: pk[k] = v.index
isl = defaultdict(list)
for i in range(nv): isl[fd(i)].append(i)
wh = []
for r, vs in isl.items():
    if len(vs) < 400:
        cx = sum(ob.data.vertices[i].co.x for i in vs) / len(vs)
        if cx > 0.3: wh += vs
for g in others: g.remove(wh)
hg.add(wh, 1.0, 'REPLACE'); print('whisker verts', len(wh), 'islands', len(isl))
armg = [g for g in ob.vertex_groups if g.name.split('.')[0] in ('upperarm','forearm','hand')]
gi = {g.index: g for g in armg}; moved = 0
for v in ob.data.vertices:
    if v.co.x > 0.42 and v.co.z > 0.22:
        w = sum(e.weight for e in v.groups if e.group in gi)
        if w > 0:
            for g in armg: g.remove([v.index])
            hg.add([v.index], w, 'ADD'); moved += 1
print('arm->head moved', moved)
only(ob, ao, active=ao)
bpy.ops.object.parent_set(type='ARMATURE_NAME')
# remove the empty groups ARMATURE_NAME may have added duplicates of: none expected

vg_names = [g.name for g in ob.vertex_groups]
unw = [v.index for v in ob.data.vertices if not any(g.weight > 0.01 for g in v.groups)]
print('groups', len(vg_names), 'unweighted', len(unw), 'of', len(ob.data.vertices))
if unw:  # fallback: nearest deform bone segment
    segs = [(b.name, Vector(b.head_local), Vector(b.tail_local)) for b in arm.bones if b.use_deform]
    for i in unw:
        co = ob.data.vertices[i].co; best = None
        for n, h, t in segs:
            p, f = mathutils.geometry.intersect_point_line(co, h, t); f = min(1, max(0, f))
            d = (co - (h + (t - h) * f)).length
            if best is None or d < best[0]: best = (d, n)
        g = ob.vertex_groups.get(best[1]) or ob.vertex_groups.new(name=best[1]); g.add([i], 1.0, 'REPLACE')

# ---------- animation ----------
pb = ao.pose.bones
for p in pb: p.rotation_mode = 'QUATERNION'
def pitch_axis(bone):
    return (bone.matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))).normalized()
AX = {b.name: pitch_axis(b) for b in arm.bones}
def roll_axis(bone):
    return (bone.matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))).normalized()
RX = {b.name: roll_axis(b) for b in arm.bones}
def key(frame, pose, up=0.0, fwd=0.0):
    for p in pb:
        a = pose.get(p.name, 0.0)
        if isinstance(a, tuple):
            q = Quaternion(AX[p.name], a[0]) @ Quaternion(RX[p.name], a[1])
        else:
            q = Quaternion(AX[p.name], a)
        p.rotation_quaternion = q; p.keyframe_insert('rotation_quaternion', frame=frame)
        if p.name == 'root':
            p.location = Vector((0, up, 0)); p.keyframe_insert('location', frame=frame)
def legs(th, sh, ft, ua, fa, hd, lagH=None, lagF=None):
    d = {}
    for s in 'RL':
        d[f'thigh.{s}'] = th; d[f'shin.{s}'] = sh; d[f'foot.{s}'] = ft
        d[f'upperarm.{s}'] = ua; d[f'forearm.{s}'] = fa; d[f'hand.{s}'] = hd
    return d
def mk(name):
    act = bpy.data.actions.new(name); ao.animation_data_create(); ao.animation_data.action = act
    return act

POSES = {
  # extended: hind pushed back, fronts reaching forward, back stretched, body up
  'ext':   dict(legs(1.05, -0.25, 0.15, -0.85, -0.25, -0.2), hips=0.18, chest=-0.12, neck=-0.1, head=0.12, **{'ear.R':(-0.55,0), 'ear.L':(-0.55,0)}, tail=0.3),
  'land':  dict(legs(0.35, -0.2, 0.35, -0.3, 0.05, 0.25), hips=0.05, chest=0.05, neck=0.0, head=0.0, **{'ear.R':(-0.35,0), 'ear.L':(-0.35,0)}, tail=0.1),
  'gather':dict(legs(-0.55, 0.45, -0.25, 0.4, 0.25, 0.35), hips=-0.25, chest=0.2, neck=0.12, head=-0.12, **{'ear.R':(-0.15,0), 'ear.L':(-0.15,0)}, tail=-0.2),
  'push':  dict(legs(-0.2, 0.1, 0.0, 0.55, 0.45, 0.5), hips=-0.12, chest=0.1, neck=0.05, head=-0.05, **{'ear.R':(-0.3,0), 'ear.L':(-0.3,0)}, tail=0.0),
}
UP = {'ext': 0.16, 'land': 0.06, 'gather': 0.0, 'push': 0.05}
mk('run')
for f, n in [(0, 'ext'), (3, 'land'), (6, 'gather'), (9, 'push'), (12, 'ext')]:
    key(f, POSES[n], UP[n])
run = ao.animation_data.action
mk('idle')
for f, br, ear in [(0, 0, 0), (12, 0.05, -0.08), (24, 0, 0), (30, 0.02, 0.12), (36, 0.05, -0.05), (48, 0, 0)]:
    key(f, {'chest': br, 'neck': -br, 'head': br * 0.5, 'ear.R': (ear, 0.05), 'ear.L': (ear * 0.6, -0.05), 'tail': br * 2}, br * 0.2)
mk('jump')
for f in (0, 12):
    key(f, dict(POSES['ext'], **{'ear.R': (-0.8, 0), 'ear.L': (-0.8, 0)}), 0.1)
mk('fall')
for f in (0, 12):
    key(f, dict(legs(0.1, -0.1, 0.25, -0.6, -0.2, 0.1), hips=0.1, chest=-0.05, **{'ear.R': (0.25, 0.15), 'ear.L': (0.25, -0.15)}, tail=0.2), 0.05)
for a in bpy.data.actions:
    a.use_fake_user = True
    for fc in getattr(a, 'fcurves', []):
        for k in fc.keyframe_points: k.interpolation = 'BEZIER'
ao.animation_data.action = run
scn = bpy.context.scene; scn.render.fps = 24
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, 'rigged.blend'))

if render:
    scn.render.engine = 'BLENDER_WORKBENCH'; scn.display.shading.color_type = 'TEXTURE'
    scn.render.resolution_x = scn.render.resolution_y = 400
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.8
    cam.location = (0, -5, 0.8); cam.rotation_euler = (math.pi / 2, 0, 0)
    shots = [('run', f) for f in (0, 3, 6, 9)] + [('jump', 0), ('fall', 0), ('idle', 0)]
    for an, f in shots:
        ao.animation_data.action = bpy.data.actions[an]; scn.frame_set(f)
        scn.render.filepath = os.path.join(outdir, f'pose_{an}_{f}.png'); bpy.ops.render.render(write_still=True)
