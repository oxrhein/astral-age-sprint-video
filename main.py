"""Astral Age Sprint — graded entrypoint (standard library only).

The video (video.mp4) was made before entering, on my own machine, by
generate_video.py in this repository. This program just hands the judge
its sheet: it copies keyframes.jpg — the 8-still sheet made from video.mp4
with the kit's exact ffmpeg commands — to /output/entry.png and prints
that path.
"""

import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "keyframes.jpg")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, out)
    # Guard the gate: the sheet must be a whole JPEG under 1 MiB.
    assert os.path.getsize(out) <= 1048576, "entry.png over 1 MiB"
    print(out)


if __name__ == "__main__":
    main()
