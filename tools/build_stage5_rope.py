#!/usr/bin/env python3
"""Build the Event 5 painted Charlie atlases.

    python3 tools/build_stage5_rope.py

Both sheets are Gemini stills drawn from the Stage 2 v4 Charlie so the face,
hat and clothes match the finished stages:

  art/source/incoming/stage5-charlie-rope-ride-gemini-03.jpeg
      four side-view poses standing on the pony's back, knees bending with
      the gait, both fists on a rope  ->  assets/stage5-charlie-rope-ride-4-v4
  art/source/incoming/stage5-charlie-sit-gemini-04.jpeg
      three front-view dazed sitting poses, the middle one is used
      ->  assets/stage5-charlie-sit-1-v4

The riding cells are scaled by 0.374 so the crouch is the 222 px figure the
board's 27-row rider was sized for.  The painted rope ends below his fist;
src/level5_draw.inc continues it to the pony's head from kRopeTip, the tip's
position as a fraction of each cell's pixels (measured on the 370x733 cells
before scaling: (278,578), (280,510), (285,472), (275,583)).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMPORT = os.path.join(HERE, "import_sprites.py")
INCOMING = os.path.join(ROOT, "art", "source", "incoming")
ASSETS = os.path.join(ROOT, "assets")


def run(sheet, out, *extra):
    subprocess.run([sys.executable, IMPORT, os.path.join(INCOMING, sheet),
                    os.path.join(ASSETS, out), "--chroma", *extra], check=True)


if __name__ == "__main__":
    run("stage5-charlie-rope-ride-gemini-03.jpeg",
        "stage5-charlie-rope-ride-4-v4.png", "--scale", "0.374")
    run("stage5-charlie-sit-gemini-04.jpeg",
        "stage5-charlie-sit-1-v4.png", "--select", "1", "--scale", "0.336")
    run("stage5-pony-gemini-06.jpeg", "stage5-pony-4-v2.png", "--select", "0,3,2,3", "--scale", "0.75")
    run("stage5-charlie-jump-gemini-07.jpeg", "stage5-charlie-jump-4-v5.png", "--scale", "0.75")
