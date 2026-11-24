"""Render the Stage 2 Charlie sheets: the nine-frame tightrope walk and the
ten-frame jump, side view, 70 px per unit (~250 px standing).

  blender -b --python art/blender/render_stage2.py -- OUT_DIR [--quick]

Writes OUT_DIR/walk/frame-NN.png, OUT_DIR/jump/frame-NN.png and the two
sheets OUT_DIR/stage2-charlie-walk-9.png / stage2-charlie-jump-10.png ready
for tools/import_sprites.py, plus charlie-stage2.blend with the animation
on the timeline (walk on frames 1-9, jump on 11-20).
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import charlie_rig      # noqa: E402
import poses            # noqa: E402
import sprite_scene     # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_dir = args[0] if args else os.path.join(HERE, "..", "..", "build-blender", "stage2")
quick = "--quick" in args
os.makedirs(out_dir, exist_ok=True)

rig, body = charlie_rig.build_charlie()
scene = bpy.context.scene
sprite_scene.setup(scene, px_per_unit=70.0, width=400, height=440, view="side",
                   samples=4 if quick else 16)

cycles = {
    "walk": [poses.rope_walk(i) for i in range(9)],
    "jump": [poses.rope_jump(i) for i in range(10)],
}

timeline = 1
for name, frames in cycles.items():
    folder = os.path.join(out_dir, name)
    os.makedirs(folder, exist_ok=True)
    for i, pose in enumerate(frames):
        poses.apply(rig, pose)
        poses.keyframe(rig, timeline)
        scene.frame_set(timeline)
        sprite_scene.render(scene, os.path.join(folder, f"frame-{i:02d}.png"))
        timeline += 1
    timeline += 1

scene.frame_start = 1
scene.frame_end = timeline
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, "charlie-stage2.blend"))
print("Rendered to", out_dir)
