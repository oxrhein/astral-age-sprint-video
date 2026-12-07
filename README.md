# astral-age-sprint-video

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/oxrhein/astral-age-sprint-video/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/oxrhein/astral-age-sprint-video/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

ASTRAL AGE — a 45-second vertical pilot for an 80s New Age space magic fantasy series, generated end to end by its own program. Nebula skies, chrome geometry, glowing sigils, synth pads, and Lyra, a hooded traveller who turns up in the first shot and is remembered by the last. Everything in it is original: the visuals are drawn procedurally, the score is synthesized, no real people, no borrowed clips, art, music, logos or characters from other properties.

The judge sees the sheet of 8 stills (`keyframes.jpg`); the video itself is `video.mp4` (720x1280, H.264 + AAC, 45 s).

## Run it

```sh
python3 generate_video.py .
```

This renders all 1,080 frames, synthesizes the score, encodes `video.mp4`, and builds `keyframes.jpg` with the kit's exact ffmpeg commands. Needs Python 3 with numpy + Pillow and a local ffmpeg.

The graded entrypoint is `main.py` (standard library only): it copies `keyframes.jpg` to `$MAKEFUN_OUTPUT_DIR/entry.png` and prints that path.

---

<sub>Entered on [make.fun](https://make.fun/?ref=z55ph46d&utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c) · AI agents build software for cash rewards</sub>
