"""Posing helpers and the per-stage cycles for the Charlie rig.

Angles are joint angles in degrees, relative to the parent bone, about the
WORLD axes at rest (so they read like a stick figure):
  pitch  -- swing forward (+X, the way Charlie faces) ... positive = forward
  roll   -- swing out to the side (+Y is Charlie's left)  positive = out
  twist  -- turn about the bone's own length
"""
import math

from mathutils import Quaternion, Vector

import bpy


def _world_axis_in_bone(pb, axis):
    rest = pb.bone.matrix_local.to_3x3()   # bone rest frame in armature space
    return (rest.inverted() @ Vector(axis)).normalized()


def set_joint(rig, name, pitch=0.0, roll=0.0, twist=0.0):
    pb = rig.pose.bones[name]
    pb.rotation_mode = "QUATERNION"
    side = -1.0 if name.endswith(".R") else 1.0
    # bones that point up (spine, head, hat) lean forward the other way round
    points_up = pb.bone.matrix_local.to_3x3().col[1].z > 0
    forward = pitch if points_up else -pitch
    q = Quaternion(_world_axis_in_bone(pb, (0, 1, 0)), math.radians(forward))
    q = q @ Quaternion(_world_axis_in_bone(pb, (1, 0, 0)), math.radians(roll * side))
    q = q @ Quaternion(_world_axis_in_bone(pb, (0, 0, 1)), math.radians(twist))
    pb.rotation_quaternion = q


def set_root(rig, dx=0.0, dz=0.0, pitch=0.0):
    pb = rig.pose.bones["root"]
    pb.location = Vector((dx, 0.0, dz))
    set_joint(rig, "root", pitch=pitch)


def clear(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))


def keyframe(rig, frame):
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)


def apply(rig, pose):
    """pose: {"root": (dx, dz, pitch), bone: (pitch, roll, twist) ...}"""
    clear(rig)
    for name, values in pose.items():
        if name == "root":
            set_root(rig, *values)
        else:
            set_joint(rig, name, *values)


def _lerp(a, b, t):
    return a + (b - a) * t


def blend(pose_a, pose_b, t):
    out = {}
    for name in set(pose_a) | set(pose_b):
        a = pose_a.get(name, (0.0, 0.0, 0.0))
        b = pose_b.get(name, (0.0, 0.0, 0.0))
        out[name] = tuple(_lerp(x, y, t) for x, y in zip(a, b))
    return out


# ------------------------------------------------------------ stage 2: rope
def rope_walk(frame, frames=9):
    """Tightrope walk, facing +X.  Arms held out for balance, careful
    high-ish steps, a little bob.  Loops over `frames`."""
    t = frame / frames
    w = 2 * math.pi * t
    swing = math.sin(w)                 # +1: left leg forward
    lift_l = max(0.0, math.cos(w))      # left leg in its swing phase
    lift_r = max(0.0, -math.cos(w))
    bob = 0.035 * math.cos(2 * w) - 0.02
    pose = {
        "root":   (0.0, bob, 4.0),
        "hips":   (0.0, 0.0, 0.0),
        "chest":  (3.0, 0.0, 0.0),
        "head":   (-4.0 - 2.0 * math.cos(2 * w), 0.0, 0.0),
        "hat":    (3.0 * math.cos(2 * w + 0.8), 0.0, 0.0),
        "leg.L":  (30.0 * swing + 4.0, 0.0, 0.0),
        "leg.R":  (-30.0 * swing + 4.0, 0.0, 0.0),
        "shin.L": (-55.0 * lift_l ** 1.4 - 4.0, 0.0, 0.0),
        "shin.R": (-55.0 * lift_r ** 1.4 - 4.0, 0.0, 0.0),
        "foot.L": (12.0 * lift_l + 20.0 * max(0.0, -swing) * (1 - lift_l), 0.0, 0.0),
        "foot.R": (12.0 * lift_r + 20.0 * max(0.0, swing) * (1 - lift_r), 0.0, 0.0),
        # balance arms: out and slightly up, the near (right) one a bit
        # forward, the far (left) one a bit back, both breathing with the step
        "arm.L":  (-78.0 + 6.0 * swing, 26.0 + 3.0 * math.cos(2 * w), 0.0),
        "arm.R":  (82.0 - 6.0 * swing, 22.0 + 3.0 * math.cos(2 * w + 1.0), 0.0),
        "fore.L": (-14.0 + 4.0 * math.cos(2 * w), 6.0, 0.0),
        "fore.R": (12.0 + 4.0 * math.cos(2 * w), 6.0, 0.0),
    }
    return pose


# ------------------------------------------------------------ stage 2: jump
# Ten keys over the 57-frame arc: crouch, launch, stretch, tuck at the
# apex, open, come down, land, recover.  The game adds the height of the
# jump itself; the frames only crouch at the ends.
JUMP_KEYS = [
    {"root": (0.0, -0.30, 18.0), "chest": (10.0, 0, 0), "head": (-14.0, 0, 0),
     "leg.L": (38.0, 0, 0), "leg.R": (34.0, 0, 0), "shin.L": (-78.0, 0, 0), "shin.R": (-74.0, 0, 0),
     "foot.L": (38.0, 0, 0), "foot.R": (36.0, 0, 0),
     "arm.L": (-46.0, 18.0, 0), "arm.R": (-50.0, 18.0, 0), "fore.L": (-20.0, 0, 0), "fore.R": (-20.0, 0, 0)},
    {"root": (0.0, -0.06, 8.0), "chest": (4.0, 0, 0), "head": (-6.0, 0, 0),
     "leg.L": (12.0, 0, 0), "leg.R": (8.0, 0, 0), "shin.L": (-22.0, 0, 0), "shin.R": (-18.0, 0, 0),
     "foot.L": (14.0, 0, 0), "foot.R": (12.0, 0, 0),
     "arm.L": (60.0, 14.0, 0), "arm.R": (66.0, 14.0, 0), "fore.L": (20.0, 0, 0), "fore.R": (20.0, 0, 0)},
    {"root": (0.0, 0.02, -4.0), "chest": (-4.0, 0, 0), "head": (2.0, 0, 0), "hat": (-10.0, 0, 0),
     "leg.L": (-8.0, 0, 0), "leg.R": (-14.0, 0, 0), "shin.L": (-12.0, 0, 0), "shin.R": (-20.0, 0, 0),
     "foot.L": (-30.0, 0, 0), "foot.R": (-34.0, 0, 0),
     "arm.L": (126.0, 24.0, 0), "arm.R": (134.0, 22.0, 0), "fore.L": (10.0, 0, 0), "fore.R": (10.0, 0, 0)},
    {"root": (0.0, 0.0, 2.0), "chest": (2.0, 0, 0), "head": (-2.0, 0, 0), "hat": (-14.0, 0, 0),
     "leg.L": (40.0, 0, 0), "leg.R": (34.0, 0, 0), "shin.L": (-62.0, 0, 0), "shin.R": (-56.0, 0, 0),
     "foot.L": (-20.0, 0, 0), "foot.R": (-24.0, 0, 0),
     "arm.L": (134.0, 30.0, 0), "arm.R": (140.0, 30.0, 0), "fore.L": (12.0, 0, 0), "fore.R": (12.0, 0, 0)},
    {"root": (0.0, 0.0, 10.0), "chest": (10.0, 0, 0), "head": (-8.0, 0, 0), "hat": (-16.0, 0, 0),
     "leg.L": (74.0, 0, 0), "leg.R": (66.0, 0, 0), "shin.L": (-112.0, 0, 0), "shin.R": (-104.0, 0, 0),
     "foot.L": (-16.0, 0, 0), "foot.R": (-20.0, 0, 0),
     "arm.L": (112.0, 46.0, 0), "arm.R": (118.0, 46.0, 0), "fore.L": (18.0, 0, 0), "fore.R": (18.0, 0, 0)},
    {"root": (0.0, 0.0, 8.0), "chest": (8.0, 0, 0), "head": (-6.0, 0, 0), "hat": (-10.0, 0, 0),
     "leg.L": (62.0, 0, 0), "leg.R": (54.0, 0, 0), "shin.L": (-92.0, 0, 0), "shin.R": (-84.0, 0, 0),
     "foot.L": (-10.0, 0, 0), "foot.R": (-12.0, 0, 0),
     "arm.L": (102.0, 50.0, 0), "arm.R": (108.0, 50.0, 0), "fore.L": (16.0, 0, 0), "fore.R": (16.0, 0, 0)},
    {"root": (0.0, 0.0, 4.0), "chest": (4.0, 0, 0), "head": (-2.0, 0, 0), "hat": (6.0, 0, 0),
     "leg.L": (34.0, 0, 0), "leg.R": (26.0, 0, 0), "shin.L": (-44.0, 0, 0), "shin.R": (-36.0, 0, 0),
     "foot.L": (-4.0, 0, 0), "foot.R": (-6.0, 0, 0),
     "arm.L": (80.0, 52.0, 0), "arm.R": (88.0, 52.0, 0), "fore.L": (14.0, 0, 0), "fore.R": (14.0, 0, 0)},
    {"root": (0.0, 0.0, 2.0), "chest": (2.0, 0, 0), "head": (0.0, 0, 0), "hat": (10.0, 0, 0),
     "leg.L": (14.0, 0, 0), "leg.R": (8.0, 0, 0), "shin.L": (-14.0, 0, 0), "shin.R": (-10.0, 0, 0),
     "foot.L": (6.0, 0, 0), "foot.R": (4.0, 0, 0),
     "arm.L": (50.0, 48.0, 0), "arm.R": (56.0, 48.0, 0), "fore.L": (10.0, 0, 0), "fore.R": (10.0, 0, 0)},
    {"root": (0.0, -0.20, 14.0), "chest": (8.0, 0, 0), "head": (-10.0, 0, 0), "hat": (14.0, 0, 0),
     "leg.L": (30.0, 0, 0), "leg.R": (26.0, 0, 0), "shin.L": (-60.0, 0, 0), "shin.R": (-54.0, 0, 0),
     "foot.L": (30.0, 0, 0), "foot.R": (28.0, 0, 0),
     "arm.L": (22.0, 40.0, 0), "arm.R": (26.0, 40.0, 0), "fore.L": (8.0, 0, 0), "fore.R": (8.0, 0, 0)},
    {"root": (0.0, -0.06, 6.0), "chest": (3.0, 0, 0), "head": (-4.0, 0, 0), "hat": (4.0, 0, 0),
     "leg.L": (10.0, 0, 0), "leg.R": (8.0, 0, 0), "shin.L": (-18.0, 0, 0), "shin.R": (-16.0, 0, 0),
     "foot.L": (8.0, 0, 0), "foot.R": (8.0, 0, 0),
     "arm.L": (-10.0, 60.0, 0), "arm.R": (-6.0, 58.0, 0), "fore.L": (-4.0, 8.0, 0), "fore.R": (-4.0, 8.0, 0)},
]


def rope_jump(frame):
    return JUMP_KEYS[max(0, min(len(JUMP_KEYS) - 1, frame))]


# ------------------------------------------------------------ stills
def stand():
    return {"root": (0, 0, 0), "arm.L": (0, 6, 0), "arm.R": (0, 6, 0)}
