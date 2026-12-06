"""
Render preview stills or the full 180-frame MP4 tour animation from beaute_nurture_store.blend.
Usage:
  Blender -b beaute_nurture_store.blend --python render_scene.py -- previews
  Blender -b beaute_nurture_store.blend --python render_scene.py -- anim
"""

import os
import sys
import bpy


HERE = os.path.dirname(os.path.abspath(__file__))
RENDERS_DIR = os.path.join(HERE, "renders")


def render_previews():
    """Render 3 key camera angles at frame 45 (full lights warmed up)."""
    os.makedirs(RENDERS_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.frame_set(45)
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720

    views = [
        ("Cam_Iso_FrontLeft", "preview_front_iso.png"),
        ("Cam_Iso_FrontRight", "preview_right_iso.png"),
        ("Cam_Entrance_Interior", "preview_entrance.png"),
    ]
    for cam_name, filename in views:
        cam = bpy.data.objects.get(cam_name)
        if cam is None:
            print(f"Warning: camera {cam_name} not found")
            continue
        scene.camera = cam
        scene.render.filepath = os.path.join(RENDERS_DIR, filename)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {filename}")


def render_animation():
    """Render the full 180-frame Cam_Tour MP4 animation."""
    os.makedirs(RENDERS_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.camera = bpy.data.objects.get("Cam_Tour", scene.camera)
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.eevee.taa_render_samples = 8
    scene.eevee.use_raytracing = False
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(RENDERS_DIR, "beaute_nurture_tour.mp4")
    bpy.ops.render.render(animation=True)
    print(f"Rendered animation: {scene.render.filepath}")


if __name__ == "__main__":
    argv = sys.argv
    args = argv[argv.index("--") + 1 :] if "--" in argv else ["all"]
    mode = args[0] if args else "all"
    if mode == "anim":
        render_animation()
    elif mode == "previews":
        render_previews()
    else:
        render_previews()
        render_animation()
