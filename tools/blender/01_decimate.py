import bpy, sys, os, math
fbx, outdir = sys.argv[-2], sys.argv[-1]
src_dir = os.path.dirname(fbx)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
# decimate to ~30k faces
mod = ob.modifiers.new('dec', 'DECIMATE')
mod.ratio = 30000 / len(ob.data.polygons)
bpy.ops.object.modifier_apply(modifier='dec')
print('faces after', len(ob.data.polygons))
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
# rebuild simple material: base color texture only, resized
mat = ob.data.materials[0]
nt = mat.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
outn = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(bsdf.outputs[0], outn.inputs[0])
img = bpy.data.images.load(os.path.join(src_dir, [f for f in os.listdir(src_dir) if f.endswith('_texture.png')][0]))
img.scale(1024, 1024)
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
nt.links.new(tex.outputs[0], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.8
bsdf.inputs['Metallic'].default_value = 0.0
img.file_format = 'JPEG'
bpy.ops.export_scene.gltf(filepath=os.path.join(outdir, 'bunny.glb'), export_format='GLB',
    export_image_format='JPEG', export_jpeg_quality=85, export_draco_mesh_compression_enable=False,
    use_selection=True)
# preview renders from front and side
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.color_type = 'TEXTURE'
scn.render.resolution_x = scn.render.resolution_y = 512
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
scn.collection.objects.link(cam); scn.camera = cam
d = max(ob.dimensions) * 2.2
import mathutils
c = sum((ob.matrix_world @ mathutils.Vector(b) for b in ob.bound_box), mathutils.Vector()) / 8
print('center', tuple(c), 'dims', tuple(ob.dimensions))
for name, vec in [('front', (0, -1, 0.2)), ('side', (1, 0, 0.2)), ('top', (0.01, 0, 1))]:
    v = mathutils.Vector(vec).normalized()
    cam.location = c + v * d
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = os.path.join(outdir, f'prev_{name}.png')
    bpy.ops.render.render(write_still=True)
