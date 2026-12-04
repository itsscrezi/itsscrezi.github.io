"""Adds every new beat to beats/info.json and measures its BPM. Never overwrites values that are already filled in."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np

SR, HOP, WIN = 22050, 256, 1024

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)

def bpm(samples, genre=''):
    if len(samples) < SR * 5:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(samples, WIN)[::HOP]
    window = np.hanning(WIN)
    spec = np.concatenate([np.abs(np.fft.rfft(frames[i:i + 2000] * window)) for i in range(0, len(frames), 2000)])
    onset = np.maximum(np.diff(np.log1p(10 * spec), axis=0), 0).sum(axis=1)
    onset -= onset.mean()
    size = 1 << int(np.ceil(np.log2(len(onset) * 2)))
    auto = np.fft.irfft(np.abs(np.fft.rfft(onset, size)) ** 2)[:len(onset)]
    if auto[0] <= 0:
        return None
    rate = SR / HOP
    tempos = np.arange(60, 200.05, 0.1)
    lags = np.arange(len(auto))
    # A real tempo repeats after 1, 2, 3 and 4 beats.
    score = sum(np.interp(k * 60 * rate / tempos, lags, auto) for k in (1, 2, 3, 4))
    score *= np.exp(-0.5 * (np.log2(tempos / 120) / 0.9) ** 2)
    best = float(tempos[np.argmax(score)])
    # Half/double tempo: pick the range that is usual for the genre.
    g = genre.lower()
    low = 115 if ('trap' in g or 'drill' in g) else 80 if ('afro' in g or 'house' in g) else 75
    while best < low:
        best *= 2
    while best >= low * 2:
        best /= 2
    return int(round(best))

def key(name):
    return re.sub(r'[\s_-]*new$', '', Path(name).stem, flags=re.I).strip()

def main(folder='beats'):
    folder = Path(folder)
    target = folder / 'info.json'
    # A typo in info.json stops the run here, so the file is never wiped.
    info = json.loads(target.read_text(encoding='utf-8')) if target.exists() else {}
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in ('.mp3', '.m4a', '.wav', '.ogg'):
            continue
        item = info.setdefault(key(path.name), {'genre': '', 'bpm': None, 'favorite': False})
        if not item.get('bpm'):
            try:
                item['bpm'] = bpm(load(path), item.get('genre', ''))
                print(path.name, item['bpm'])
            except Exception as error:
                print('Skipped', path.name, error)
    rows = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in sorted(info.items()))
    target.write_text('{\n' + rows + '\n}\n', encoding='utf-8')

if __name__ == '__main__':
    main(*sys.argv[1:])
