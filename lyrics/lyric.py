#!/usr/bin/env python3
"""lyric.py - aesthetic lyric videos drawn entirely in code, for music sound campaigns.

    python3 lyric.py --lines lines.txt --scene rain --out out.mp4 [--drop 3.0] [--secs 20] [--words words.json]

lines.txt   one lyric line per line, exactly as the campaign brief writes them
--words     optional word timings [{"w": "Together", "t": 3.02}, ...] from the transcriber (WAV mode);
            without it, words are spread evenly from the drop (fallback mode)
--scene     rain | nightdrive | aurora | stars

The video is silent on purpose: David adds the official sound in the app, started at the part
the brief names, so the drop lands at --drop seconds.
"""
import argparse, json, math, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def lerp(a, b, t):
    return a + (b - a) * t


def sky(top, bottom):
    g = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - g) + np.array(bottom)[None, None, :] * g)
    return np.repeat(arr, W, axis=1).astype(np.uint8)


class Scene:
    def __init__(self, kind, seed=7):
        self.kind, self.r = kind, random.Random(seed)
        r = self.r
        if kind == 'rain':
            self.base = sky((8, 10, 30), (40, 22, 60))
            self.drops = [[r.uniform(0, W), r.uniform(0, H), r.uniform(18, 34)] for _ in range(260)]
            self.bldg = [(x, r.randint(500, 1150), r.randint(90, 170)) for x in range(-40, W, 120)]
            self.wins = [(r.randint(0, W), r.randint(1100, H), r.random()) for _ in range(160)]
        elif kind == 'nightdrive':
            self.base = sky((14, 6, 40), (120, 40, 90))
        elif kind == 'aurora':
            self.base = sky((2, 8, 20), (10, 30, 40))
        else:
            self.base = sky((2, 2, 10), (12, 10, 30))
        self.stars = [(r.randint(0, W), r.randint(0, int(H * 0.6)), r.random()) for _ in range(220)]

    def frame(self, t, pulse):
        im = Image.fromarray(self.base.copy())
        d = ImageDraw.Draw(im, 'RGBA')
        k = self.kind
        for x, y, s in self.stars:
            a = int(120 + 120 * math.sin(t * 2 + s * 9))
            if k != 'rain':
                d.point((x, y), fill=(255, 255, 255, a))
        if k == 'rain':
            drift = t * 6
            for x, h, w in self.bldg:
                top = H - h - 200
                d.rectangle((x - drift % 120 + 60, top, x - drift % 120 + 60 + w, H), fill=(10, 8, 22, 255))
            for x, y, ph in self.wins:
                on = math.sin(t * 0.7 + ph * 20) > -0.3
                if on:
                    c = (255, 190, 90) if ph < .6 else (120, 200, 255)
                    d.rectangle((x, y, x + 10, y + 14), fill=c + (int(140 + 80 * pulse),))
            for dr in self.drops:
                dr[1] = (dr[1] + dr[2] * 1.6) % H
                d.line((dr[0], dr[1], dr[0] - 6, dr[1] + dr[2]), fill=(170, 190, 255, 90), width=2)
        elif k == 'nightdrive':
            hy = int(H * 0.55)
            d.ellipse((W / 2 - 260, hy - 330, W / 2 + 260, hy + 190), fill=(255, 120, 80, 230))
            for i in range(7):
                yy = hy - 260 + i * 70
                d.rectangle((0, yy, W, yy + 14 + i * 3), fill=(120, 40, 90, 255))
            d.polygon([(0, H), (W, H), (W / 2 + 30, hy), (W / 2 - 30, hy)], fill=(20, 8, 40, 255))
            for i in range(14):
                z = ((i / 14) + t * 0.6) % 1
                y0 = hy + (H - hy) * z ** 2
                y1 = hy + (H - hy) * min(1, (z + 0.03)) ** 2
                d.line((W / 2, y0, W / 2, y1), fill=(255, 220, 255, 220), width=int(2 + 16 * z))
            for side in (-1, 1):
                d.line((W / 2 + side * 30, hy, W / 2 + side * W * 0.7, H), fill=(255, 60, 200, 200), width=5)
        elif k == 'aurora':
            for band in range(4):
                pts = []
                for x in range(0, W + 40, 40):
                    y = 520 + band * 120 + 140 * math.sin(x / 260 + t * 0.5 + band) + 60 * math.sin(x / 90 - t)
                    pts.append((x, y))
                col = [(60, 255, 170), (80, 200, 255), (160, 90, 255), (60, 255, 120)][band]
                for w, a in ((60, 40), (24, 90)):
                    d.line(pts, fill=col + (int(a * (0.7 + 0.6 * pulse)),), width=w)
            d.polygon([(0, H), (W, H), (W, 1500), (700, 1380), (380, 1460), (0, 1360)], fill=(4, 6, 12, 255))
        im = im.filter(ImageFilter.GaussianBlur(0.6)) if k == 'aurora' else im
        if pulse > 0.01:
            fl = Image.new('RGBA', (W, H), (255, 255, 255, int(110 * pulse)))
            im = Image.alpha_composite(im.convert('RGBA'), fl).convert('RGB')
        return im


def schedule(lines, drop, secs, words_json):
    if words_json:
        ws = json.load(open(words_json))
        out, i = [], 0
        for li, line in enumerate(lines):
            for w in line.split():
                if i < len(ws):
                    out.append((li, w, ws[i]['t'])); i += 1
        return out
    total = sum(len(l.split()) for l in lines)
    span = max(4.0, secs - drop - 1.5)
    step = min(0.55, span / max(1, total))
    out, t = [], drop
    for li, line in enumerate(lines):
        for w in line.split():
            out.append((li, w, t)); t += step
        t += step * 0.8
    return out


def wrap(draw, words, font, maxw):
    rows, cur = [], []
    for w in words:
        test = ' '.join(cur + [w])
        if cur and draw.textlength(test, font=font) > maxw:
            rows.append(cur); cur = [w]
        else:
            cur.append(w)
    if cur:
        rows.append(cur)
    return rows


def render(lines, scene, out, drop=3.0, secs=20.0, words_json=None, hook=None, seed=7):
    sc = Scene(scene, seed)
    sched = schedule(lines, drop, secs, words_json)
    font = ImageFont.truetype(FONT, 78)
    hookf = ImageFont.truetype(FONT, 58)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
                          '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    n = int(secs * FPS)
    for f in range(n):
        t = f / FPS
        pulse = max(0.0, 1 - abs(t - drop) / 0.35) if t >= drop - 0.05 else 0.0
        im = sc.frame(t, pulse).convert('RGBA')
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        if hook and t < drop:
            rows = wrap(d, hook.split(), hookf, W - 160)
            y = int(H * 0.12)
            for row in rows:
                s = ' '.join(row); tw = d.textlength(s, font=hookf)
                d.rounded_rectangle(((W - tw) / 2 - 22, y - 12, (W + tw) / 2 + 22, y + 72), 18, fill=(0, 0, 0, 170))
                d.text(((W - tw) / 2, y), s, font=hookf, fill=(255, 255, 255, 255)); y += 92
        shown = [(li, w, wt) for li, w, wt in sched if wt <= t]
        if shown:
            cur_line = shown[-1][0]
            words = [(w, wt) for li, w, wt in sched if li == cur_line]
            rows = wrap(d, [w for w, _ in words], font, W - 180)
            y = int(H * 0.44) - len(rows) * 50
            k = 0
            for row in rows:
                s = ' '.join(row); x = (W - d.textlength(s, font=font)) / 2
                for w in row:
                    wt = words[k][1]; k += 1
                    if wt <= t:
                        age = t - wt
                        a = int(255 * min(1, age / 0.18))
                        rise = int(18 * max(0, 1 - age / 0.18))
                        is_now = age < 0.45
                        col = (255, 220, 120, a) if is_now else (255, 255, 255, a)
                        d.text((x + 4, y + 6 + rise), w, font=font, fill=(0, 0, 0, int(a * 0.6)))
                        d.text((x, y + rise), w, font=font, fill=col)
                    x += d.textlength(w + ' ', font=font)
                y += 100
        glow = layer.filter(ImageFilter.GaussianBlur(10))
        im = Image.alpha_composite(Image.alpha_composite(im, glow), layer)
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); p.wait()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--lines', required=True); ap.add_argument('--scene', default='rain')
    ap.add_argument('--out', required=True); ap.add_argument('--drop', type=float, default=3.0)
    ap.add_argument('--secs', type=float, default=20.0); ap.add_argument('--words')
    ap.add_argument('--hook'); ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    lines = [l.strip() for l in open(a.lines) if l.strip()]
    render(lines, a.scene, a.out, a.drop, a.secs, a.words, a.hook, a.seed)
