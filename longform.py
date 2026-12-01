#!/usr/bin/env python3
"""longform.py - long relaxing / sleep videos for the Ringbreak YouTube channel.

    python3 longform.py --loops 12 --minutes 60 --out longform/relax_<date>.mp4

Renders --loops DIFFERENT videos with the locked winning recipes (each in a throwaway copy, so the
Instagram history and seed list are not touched except for reserving the seeds), slows each to --speed,
repeats it seamlessly for its share of the runtime, replaces the collision sounds with a calm ambient
bed made in code (filtered brown noise + a slow, quiet chord pad), and joins everything with short fades.
Every video uses new seeds and a different scene order, so no two uploads are the same (YouTube's
repetitive / inauthentic content rules).
"""
import argparse, json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout or 0)


def render_loop(work, i):
    d = os.path.join(work, 'r%02d' % i)
    shutil.copytree(HERE, d, ignore=shutil.ignore_patterns('videos', 'longform', '.git', 'campaign'))
    os.makedirs(os.path.join(d, 'videos'), exist_ok=True)
    env = dict(os.environ, NO_BRAND='1')
    run([sys.executable, 'daily.py'], cwd=d, env=env, stdout=subprocess.DEVNULL, timeout=1800)
    post = json.load(open(os.path.join(d, 'post.json')))
    return os.path.join(d, post['file']), post['seed'], post['recipe'].get('bg')


def ambient(path, seconds, seed):
    """Calm bed: brown noise through a low-pass (soft rain / room tone) + a slow minor-ish chord pad."""
    rng = random.Random(seed)
    root = rng.choice([110.0, 98.0, 123.47, 87.31])
    chord = [root, root * 1.189, root * 1.498, root * 2.0]          # root, minor third, fifth, octave
    pads = ''.join("sine=f=%.2f:d=%d[s%d];" % (f, seconds, k) for k, f in enumerate(chord))
    mix = ''.join('[s%d]' % k for k in range(len(chord)))
    fc = (pads + mix + 'amix=inputs=%d,volume=0.18,tremolo=f=0.12:d=0.4,lowpass=f=900[pad];' % len(chord) +
          'anoisesrc=d=%d:c=brown:a=0.35,lowpass=f=600,highpass=f=40,volume=0.55[n];' % seconds +
          '[pad][n]amix=inputs=2:normalize=0,afade=t=in:d=8,afade=t=out:st=%d:d=10[a]' % max(1, seconds - 10))
    run(['ffmpeg', '-y', '-v', 'error', '-filter_complex', fc, '-map', '[a]', '-ac', '2', '-ar', '48000',
         '-c:a', 'aac', '-b:a', '160k', path])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--loops', type=int, default=12)
    ap.add_argument('--minutes', type=float, default=60)
    ap.add_argument('--speed', type=float, default=0.75, help='playback speed of each loop (calmer below 1)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    work = tempfile.mkdtemp()
    total = int(a.minutes * 60)
    per = total / a.loops
    st_path = os.path.join(HERE, 'state.json')
    parts, info = [], []
    for i in range(a.loops):
        src, seed, bg = render_loop(work, i)
        st = json.load(open(st_path)); st['used_seeds'].append(seed); json.dump(st, open(st_path, 'w'), indent=1)
        slow = os.path.join(work, 'slow%02d.mp4' % i)
        run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-an', '-filter_complex',
             # YouTube long-form is 16:9: the vertical loop sits in the middle over a blurred, dimmed copy of itself
             '[0:v]setpts=PTS/%.3f,fps=30,split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,'
             'crop=1920:1080,boxblur=30:3,eq=brightness=-0.12[bg];[b]scale=-2:1080[fg];'
             '[bg][fg]overlay=(W-w)/2:0' % a.speed,
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', slow])
        reps = max(1, round(per / dur(slow)))
        part = os.path.join(work, 'part%02d.mp4' % i)
        run(['ffmpeg', '-y', '-v', 'error', '-stream_loop', str(reps - 1), '-i', slow, '-c', 'copy', part])
        parts.append(part)
        info.append({'seed': seed, 'bg': bg, 'repeats': reps})
        # the next throwaway copy starts from the updated seed list
    lst = os.path.join(work, 'list.txt')
    open(lst, 'w').write(''.join("file '%s'\n" % p for p in parts))
    video = os.path.join(work, 'video.mp4')
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video])
    length = int(dur(video))
    audio = os.path.join(work, 'bed.m4a')
    ambient(audio, length, seed=info[0]['seed'])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
         '-c:a', 'copy', '-shortest', '-movflags', '+faststart', a.out])
    json.dump({'file': a.out, 'seconds': length, 'loops': info}, open(a.out + '.json', 'w'), indent=1)
    print(json.dumps({'file': a.out, 'minutes': round(length / 60, 1), 'loops': len(info)}))
    shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main()
