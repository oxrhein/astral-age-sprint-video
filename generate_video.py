"""Astral Age Sprint — video generator (runs on my own machine, any tools).

Renders a 45-second vertical (720x1280, 24 fps) 80s New Age space magic
fantasy pilot, "ASTRAL AGE", with original synth-pad audio, then encodes
video.mp4 (H.264 + AAC) and the 8-still judge sheet keyframes.jpg with the
exact ffmpeg commands from the competition kit.

Story (8 shots, one per eighth of the runtime, so every sampled still is a
frame of a shot that plays): a hooded traveller, Lyra, crosses a chrome
ridge under a nebula sky, wakes a glowing sigil, and is remembered in the
last shot on the same ridge under the same moon as the first.

Deterministic: every random draw is seeded, so two runs produce the same
video. Only numpy + Pillow + a local ffmpeg are needed here; the graded
entrypoint (main.py) is stdlib-only and just copies keyframes.jpg.
"""

import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FPS = 24
DUR = 45.0
NFRAMES = int(FPS * DUR)            # 1080
SHOT_FRAMES = NFRAMES // 8          # 135 per shot
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# Shot palettes: (top, mid, bottom) sky colours, nebula accent colours.
PALETTES = [
    ((16, 8, 44), (58, 18, 92), (12, 6, 30)),    # 1 opening: violet night
    ((10, 20, 52), (24, 48, 96), (10, 8, 34)),   # 2 ridge walk: teal-indigo
    ((20, 8, 50), (70, 20, 90), (8, 6, 26)),     # 3 chrome monolith
    ((48, 10, 70), (110, 24, 96), (16, 6, 34)),  # 4 sigil burst: magenta
    ((6, 6, 26), (26, 12, 58), (4, 4, 18)),      # 5 close-up: near black
    ((12, 14, 56), (40, 26, 96), (10, 8, 30)),   # 6 floating pyramids
    ((14, 10, 48), (30, 60, 110), (8, 10, 30)),  # 7 portal: indigo-cyan
    ((16, 8, 44), (58, 18, 92), (12, 6, 30)),    # 8 bookend: same as shot 1
]
NEBULA = [
    [(0.70, 0.25, 260, (150, 60, 180)), (0.25, 0.55, 220, (220, 90, 140)),
     (0.55, 0.80, 200, (90, 60, 200))],
    [(0.30, 0.20, 240, (60, 140, 190)), (0.75, 0.60, 220, (170, 70, 170)),
     (0.50, 0.35, 180, (40, 90, 160))],
    [(0.50, 0.30, 260, (160, 70, 190)), (0.20, 0.70, 200, (90, 50, 170)),
     (0.80, 0.55, 190, (200, 90, 150))],
    [(0.50, 0.45, 320, (220, 80, 170)), (0.25, 0.20, 220, (140, 50, 190)),
     (0.75, 0.75, 240, (240, 120, 120))],
    [(0.50, 0.30, 240, (90, 60, 180)), (0.30, 0.75, 180, (60, 40, 140))],
    [(0.65, 0.25, 250, (80, 90, 200)), (0.30, 0.65, 210, (170, 80, 180)),
     (0.55, 0.50, 170, (60, 120, 190))],
    [(0.50, 0.35, 280, (70, 150, 210)), (0.25, 0.70, 200, (150, 70, 190)),
     (0.78, 0.25, 190, (90, 80, 200))],
    [(0.70, 0.25, 260, (150, 60, 180)), (0.25, 0.55, 220, (220, 90, 140)),
     (0.55, 0.80, 200, (90, 60, 200))],
]


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_background(shot):
    """One static nebula sky + starfield per shot (seeded, deterministic)."""
    rng = np.random.default_rng(1000 + shot)
    top, mid, bot = PALETTES[shot]
    arr = np.zeros((H, W, 3), dtype=np.float32)
    ys = np.linspace(0, 1, H)[:, None]
    for j in range(3):
        c_top = top[j] + (mid[j] - top[j]) * np.clip(ys * 1.6, 0, 1)
        c_bot = mid[j] + (bot[j] - mid[j]) * np.clip((ys - 0.4) * 1.6, 0, 1)
        arr[:, :, j] = np.where(ys < 0.55, c_top, c_bot)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for (fx, fy, r, col) in NEBULA[shot]:
        cx, cy = fx * W, fy * H
        g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (r ** 2))))
        for j in range(3):
            arr[:, :, j] += g * col[j] * 0.55
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(320):
        x = float(rng.uniform(0, W))
        y = float(rng.uniform(0, H * 0.92))
        b = float(rng.uniform(90, 255))
        r = float(rng.uniform(0.6, 2.0))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(int(b), int(b), 255, 220))
        if rng.random() < 0.08:  # a few bright stars get a cross sparkle
            d.line([x - 6, y, x + 6, y], fill=(255, 255, 255, 160), width=1)
            d.line([x, y - 6, x, y + 6], fill=(255, 255, 255, 160), width=1)
    return img


def glow(d, cx, cy, r, color, steps=14):
    """Soft radial glow: concentric translucent ellipses."""
    for i in range(steps, 0, -1):
        a = int(26 * (1 - i / steps) ** 1.5) + 4
        rr = r * i / steps
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  fill=color + (a,))


def chrome_texture(w, h):
    """Vertical metallic gradient strip, for chrome geometry."""
    tex = Image.new("RGB", (w, h))
    td = ImageDraw.Draw(tex)
    stops = [(30, 32, 48), (200, 210, 235), (90, 95, 120), (235, 240, 255),
             (70, 75, 100), (180, 190, 215), (40, 42, 60)]
    for y in range(h):
        t = y / max(h - 1, 1) * (len(stops) - 1)
        i = min(int(t), len(stops) - 2)
        td.line([(0, y), (w, y)], fill=_lerp(stops[i], stops[i + 1], t - i))
    return tex


def chrome_poly(base, points, alpha=255):
    """Fill a polygon with the chrome gradient, clipped to its shape."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, y0 = int(min(xs)), int(min(ys))
    x1, y1 = int(max(xs)) + 1, int(max(ys)) + 1
    tex = chrome_texture(x1 - x0, y1 - y0)
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    md = ImageDraw.Draw(mask)
    md.polygon([(x - x0, y - y0) for x, y in points], fill=255)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(tex, (x0, y0), mask)
    if alpha < 255:
        layer.putalpha(layer.split()[3].point(lambda v: v * alpha // 255))
    base.alpha_composite(layer)


def sigil(d, cx, cy, r, color, rot, alpha=200):
    """Glowing rune circle: ring + inner star + tick marks."""
    glow(d, cx, cy, r * 1.5, color, steps=7)
    d.ellipse([cx - r, cy - r, cx + r, cy + r],
              outline=color + (alpha,), width=5)
    d.ellipse([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72],
              outline=color + (int(alpha * 0.7),), width=3)
    pts = []
    for k in range(5):
        a = rot + k * 2 * math.pi / 5 - math.pi / 2
        pts.append((cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)))
    order = [0, 2, 4, 1, 3, 0]
    d.line([pts[i] for i in order], fill=(235, 250, 255, alpha), width=4)
    for k in range(12):
        a = rot + k * math.pi / 6
        x1 = cx + r * 1.08 * math.cos(a)
        y1 = cy + r * 1.08 * math.sin(a)
        x2 = cx + r * 1.22 * math.cos(a)
        y2 = cy + r * 1.22 * math.sin(a)
        d.line([x1, y1, x2, y2], fill=color + (int(alpha * 0.8),), width=3)


def ridge(d, ybase, color=(8, 7, 22, 255), amp=46):
    """Dark chrome ridge along the bottom of the frame."""
    pts = [(0, H), (0, ybase + 30)]
    for x in range(0, W + 60, 60):
        pts.append((x, ybase + amp * math.sin(x / 170.0 + 1.2)
                    + amp * 0.4 * math.sin(x / 61.0)))
    pts += [(W, ybase + 20), (W, H)]
    d.polygon(pts, fill=color)
    d.line(pts[1:-1], fill=(120, 130, 170, 160), width=2)


def traveller(d, x, y, s, staff=True, glow_eyes=True):
    """Lyra, the hooded traveller: dark cloak, hidden face, glowing eyes."""
    # cloak
    d.polygon([(x - 34 * s, y), (x - 12 * s, y - 150 * s),
               (x + 12 * s, y - 150 * s), (x + 34 * s, y)],
              fill=(13, 11, 34, 255))
    d.polygon([(x - 34 * s, y), (x - 12 * s, y - 150 * s),
               (x + 12 * s, y - 150 * s), (x + 34 * s, y)],
              outline=(96, 110, 160, 130))
    # hood
    d.ellipse([x - 30 * s, y - 196 * s, x + 30 * s, y - 138 * s],
              fill=(13, 11, 34, 255))
    d.ellipse([x - 30 * s, y - 196 * s, x + 30 * s, y - 138 * s],
              outline=(96, 110, 160, 130))
    # face shadow + glowing eyes
    d.ellipse([x - 17 * s, y - 186 * s, x + 17 * s, y - 150 * s],
              fill=(4, 3, 12, 255))
    if glow_eyes:
        for ex in (-7, 7):
            glow(d, x + ex * s, y - 168 * s, 7 * s, (120, 240, 255), steps=6)
            d.ellipse([x + (ex - 2.5) * s, y - 170.5 * s,
                       x + (ex + 2.5) * s, y - 165.5 * s],
                      fill=(190, 245, 255, 255))
    # forehead sigil dot
    d.ellipse([x - 3 * s, y - 184 * s, x + 3 * s, y - 178 * s],
              fill=(120, 240, 255, 255))
    if staff:
        sx = x + 44 * s
        d.line([sx, y - 10 * s, sx, y - 210 * s], fill=(150, 155, 190, 255),
               width=max(3, int(4 * s)))
        glow(d, sx, y - 218 * s, 22 * s, (150, 220, 255), steps=10)
        d.ellipse([sx - 9 * s, y - 227 * s, sx + 9 * s, y - 209 * s],
                  fill=(200, 240, 255, 255))


def tracked_text(d, cx, y, text, font, fill, spacing=14):
    """Centre text with letter spacing."""
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=font, fill=fill)
        x += w + spacing


def moon(base, d, cx, cy, r):
    glow(d, cx, cy, r * 1.9, (255, 214, 150), steps=16)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 226, 170, 255))
    d.ellipse([cx - r * 0.55, cy - r * 0.35, cx - r * 0.1, cy + r * 0.1],
              fill=(238, 200, 140, 255))
    d.ellipse([cx + r * 0.2, cy + r * 0.3, cx + r * 0.55, cy + r * 0.6],
              fill=(238, 200, 140, 255))


def shot_frame(shot, f, bg):
    """Render one frame (f = 0..134 inside the shot). Returns RGB bytes."""
    base = bg.copy().convert("RGBA")
    d = ImageDraw.Draw(base, "RGBA")
    t = f / SHOT_FRAMES  # 0..1 inside the shot
    title_font = ImageFont.truetype(FONT_BOLD, 64)
    small_font = ImageFont.truetype(FONT_REG, 28)
    if shot == 0:  # opening: moon, ridge, traveller, title fades in
        moon(base, d, 500, 300, 150)
        ridge(d, 1080)
        traveller(d, 220, 1120, 0.85)
        a = min(1.0, max(0.0, (t - 0.25) / 0.45))
        if a > 0:
            tracked_text(d, 360, 560, "ASTRAL AGE", title_font,
                         (255, 240, 210, int(255 * a)), spacing=10)
            tracked_text(d, 360, 650, "ONE MINUTE OF STAR MAGIC", small_font,
                         (200, 220, 255, int(220 * a)), spacing=6)
    elif shot == 1:  # walk the ridge, shooting stars
        ridge(d, 1080)
        x = 90 + 540 * t
        bob = 6 * math.sin(t * math.pi * 6)
        traveller(d, x, 1120 + bob, 0.85)
        for k in range(3):
            sx = ((t * 900 + k * 260) % 900) - 90
            sy = 180 + k * 150
            d.line([sx, sy, sx + 70, sy - 26], fill=(255, 255, 255, 200),
                   width=2)
            glow(d, sx + 70, sy - 26, 8, (255, 255, 255), steps=4)
    elif shot == 2:  # chrome monolith + rotating rings + sigil
        ridge(d, 1120)
        chrome_poly(base, [(300, 1120), (330, 420), (390, 420), (420, 1120)])
        d.polygon([(300, 1120), (330, 420), (390, 420), (420, 1120)],
                  outline=(220, 230, 255, 180))
        rw = 190 + 60 * math.sin(t * math.pi * 2)
        d.ellipse([360 - rw, 700 - 34, 360 + rw, 700 + 34],
                  outline=(140, 230, 255, 200), width=5)
        d.ellipse([360 - rw * 0.7, 700 - 60, 360 + rw * 0.7, 700 + 60],
                  outline=(200, 160, 255, 160), width=3)
        traveller(d, 560, 1120, 0.7)
        sigil(d, 360, 300, 90, (120, 230, 255), rot=t * 1.2, alpha=190)
    elif shot == 3:  # sigil burst: staff raised, nebula flares
        tint = Image.new("RGBA", base.size,
                         (200, 60, 160, int(22 + 26 * math.sin(t * math.pi))))
        base.alpha_composite(tint)
        d = ImageDraw.Draw(base, "RGBA")
        ridge(d, 1080)
        pulse = 1 + 0.35 * math.sin(t * math.pi * 2)
        sigil(d, 360, 420, int(150 * pulse), (160, 230, 255),
              rot=t * 2.0, alpha=220)
        traveller(d, 360, 1150, 1.0)
        glow(d, 404, 1150 - 218, int(60 * pulse), (150, 220, 255), steps=12)
    elif shot == 4:  # close-up: the hooded face, glowing eyes
        traveller(d, 360, 1280, 3.4, staff=False)  # cloak runs off the bottom
        sigil(d, 360, 250, 80, (120, 230, 255), rot=-t * 0.8, alpha=170)
    elif shot == 5:  # floating chrome pyramids + constellation
        rng_pts = [(140, 300), (300, 210), (470, 330), (580, 220), (220, 420),
                   (520, 470), (360, 150)]
        for i in range(len(rng_pts) - 1):
            d.line([rng_pts[i], rng_pts[i + 1]], fill=(180, 200, 255, 110),
                   width=2)
        for k, (px, py) in enumerate([(200, 700), (420, 560), (560, 820)]):
            yy = py + 26 * math.sin(t * math.pi * 2 + k * 2.1)
            s = 90 + 14 * k
            chrome_poly(base, [(px - s, yy + 40), (px, yy - 70),
                               (px + s, yy + 40)])
            d.polygon([(px - s, yy + 40), (px, yy - 70), (px + s, yy + 40)],
                      outline=(220, 230, 255, 170))
        ridge(d, 1150)
        traveller(d, 360, 1180, 0.75)
    elif shot == 6:  # the portal: ring of light, traveller approaches
        px, py = 360, 560
        glow(d, px, py, 260 + 30 * math.sin(t * math.pi * 2),
             (110, 210, 255), steps=18)
        d.ellipse([px - 150, py - 260, px + 150, py + 260],
                  outline=(200, 240, 255, 230), width=6)
        d.ellipse([px - 110, py - 210, px + 110, py + 210],
                  outline=(150, 220, 255, 180), width=3)
        d.ellipse([px - 130, py - 230, px + 130, py + 230],
                  fill=(180, 225, 255, 60))
        ridge(d, 1120)
        scale = 0.55 + 0.45 * t
        traveller(d, 360, 1120, scale)
    else:  # 8 bookend: same ridge + moon as shot 1, traveller remembered
        moon(base, d, 500, 300, 150)
        ridge(d, 1080)
        traveller(d, 220, 1120, 0.85)
        sigil(d, 360, 500, 55, (120, 230, 255), rot=t * 0.5, alpha=150)
        tracked_text(d, 360, 1180, "ASTRAL AGE", ImageFont.truetype(FONT_BOLD, 44),
                     (255, 240, 210, 230), spacing=12)
    return base.convert("RGB").tobytes()


def synth_audio(path, sr=44100):
    """Original synth-pad score: slow chord pads + soft pentatonic plucks."""
    rng = np.random.default_rng(7)
    n = int(sr * DUR)
    t = np.arange(n) / sr
    chords = [  # Am9, Fmaj7, Cmaj7, G6 — one per ~11.25 s
        [110.00, 130.81, 164.81, 196.00, 246.94],
        [87.31, 110.00, 130.81, 164.81],
        [130.81, 164.81, 196.00, 246.94],
        [98.00, 123.47, 146.83, 164.81],
    ]
    chord_len = DUR / len(chords)
    mix = np.zeros(n)
    for ci, freqs in enumerate(chords):
        start = int(ci * chord_len * sr)
        end = min(n, int((ci + 1) * chord_len * sr) + int(2.0 * sr))
        seg = np.arange(end - start) / sr
        env = np.minimum(1.0, seg / 1.5) * np.exp(-np.maximum(0, seg - (chord_len - 1.5)) / 1.2)
        env = np.clip(env, 0, 1)
        trem = 0.85 + 0.15 * np.sin(2 * np.pi * 0.09 * seg + ci)
        for f0 in freqs:
            for det in (-0.4, 0.0, 0.4):
                mix[start:end] += (0.05 * env * trem
                                   * np.sin(2 * np.pi * f0 * (1 + det / 100) * seg))
    # pentatonic plucks, one every 0.75 s, alternating ears
    penta = [440.00, 523.25, 587.33, 659.25, 783.99, 880.00]
    pluck_t = 0.5
    k = 0
    while pluck_t < DUR - 0.5:
        f0 = penta[int(rng.integers(0, len(penta)))]
        s0 = int(pluck_t * sr)
        L = int(0.9 * sr)
        seg = np.arange(L) / sr
        note = 0.10 * np.exp(-3.0 * seg) * np.sin(2 * np.pi * f0 * seg)
        note += 0.04 * np.exp(-4.0 * seg) * np.sin(2 * np.pi * f0 * 2 * seg)
        mix[s0:s0 + L] += note
        pluck_t += 0.75
        k += 1
    peak = np.max(np.abs(mix)) or 1.0
    mix = (mix / peak * 0.85)
    stereo = np.stack([mix, np.roll(mix, int(0.012 * sr))], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    os.makedirs(outdir, exist_ok=True)
    video = os.path.join(outdir, "video.mp4")
    audio = os.path.join(outdir, "audio.wav")
    print("synth audio ...", flush=True)
    synth_audio(audio)
    print("render backgrounds ...", flush=True)
    bgs = [make_background(s) for s in range(8)]
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-i", audio,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
           "-preset", "medium",
           "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart", "-shortest", video]
    print("encode video ...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFRAMES):
        shot = min(7, i // SHOT_FRAMES)
        proc.stdin.write(shot_frame(shot, i % SHOT_FRAMES, bgs[shot]))
        if i % 240 == 0:
            print(f"  frame {i}/{NFRAMES}", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print("ffmpeg failed", file=sys.stderr)
        return 1
    os.remove(audio)
    # The judge sheet, with the kit's exact commands.
    sheet = (
        'D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)\n'
        'for i in 0 1 2 3 4 5 6 7; do\n'
        '  T=$(awk -v i=$i -v d="$D" \'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }\')\n'
        '  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \\\n'
        '    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png\n'
        'done\n'
        'ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg\n'
    )
    print("make keyframes sheet ...", flush=True)
    r = subprocess.run(sheet, shell=True, cwd=outdir, executable="/bin/bash")
    if r.returncode != 0:
        print("keyframes sheet failed", file=sys.stderr)
        return 1
    for i in range(8):
        os.remove(os.path.join(outdir, f"still-{i}.png"))
    # Verify the deliverables.
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,codec_name,width,height",
         "-of", "json", video],
        capture_output=True, text=True, cwd=outdir)
    print(probe.stdout)
    import json as _json
    info = _json.loads(probe.stdout)
    dur = float(info["format"]["duration"])
    assert 30 <= dur <= 90, f"duration {dur} out of range"
    streams = {s["codec_type"]: s for s in info["streams"]}
    assert streams["video"]["codec_name"] == "h264"
    assert streams["video"]["width"] < streams["video"]["height"]
    assert "audio" in streams
    kf = os.path.join(outdir, "keyframes.jpg")
    size = os.path.getsize(kf)
    print(f"keyframes.jpg: {size} bytes (gate max 1048576)")
    assert size <= 1048576, "sheet over 1 MiB"
    print(f"OK: {video} ({os.path.getsize(video)} bytes, {dur:.2f}s)")
    print(f"OK: {kf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
