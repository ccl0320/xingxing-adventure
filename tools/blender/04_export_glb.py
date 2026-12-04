import bpy, sys
blend, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_animations=True,
    export_animation_mode='ACTIONS', export_image_format='JPEG', export_jpeg_quality=85, export_skins=True,
    export_force_sampling=True, export_frame_range=False)
