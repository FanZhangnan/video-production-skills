#!/usr/bin/env python3
"""Generate royalty-free procedural two-stem BGM (drums + tonal) and UI/action SFX.

Usage:
  python generate_bgm_sfx.py --out-dir assets/audio --duration 100 --bpm 116 --seed 20261128
"""
from pathlib import Path
import argparse
import json
import wave
import numpy as np


def main():
    parser = argparse.ArgumentParser(description='Synthesize two-stem procedural BGM and action SFX.')
    parser.add_argument('--out-dir', required=True, help='Output directory for WAV stems and music-manifest.json')
    parser.add_argument('--duration', type=float, default=100.0, help='Track duration in seconds')
    parser.add_argument('--bpm', type=int, default=116, help='Tempo in BPM')
    parser.add_argument('--seed', type=int, default=20261128, help='Deterministic RNG seed')
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    sr = 48000
    beat = 60.0 / args.bpm
    rng = np.random.default_rng(args.seed)
    count = int(args.duration * sr)
    drums = np.zeros((count, 2), dtype=np.float32)
    tonal = np.zeros_like(drums)

    def add(target, sound, at, gain=1.0, pan=0.0):
        start = max(0, int(at * sr))
        length = min(len(sound), len(target) - start)
        if length <= 0:
            return
        mono = np.asarray(sound[:length], dtype=np.float32) * gain
        target[start:start + length, 0] += mono * np.sqrt((1 - pan) / 2)
        target[start:start + length, 1] += mono * np.sqrt((1 + pan) / 2)

    def kick():
        t = np.arange(int(0.19 * sr)) / sr
        freq = 50 + 94 * np.exp(-t * 38)
        phase = np.cumsum(freq) / sr * 2 * np.pi
        return np.sin(phase) * np.exp(-t * 28) + 0.1 * rng.normal(size=len(t)) * np.exp(-t * 100)

    def rim():
        t = np.arange(int(0.10 * sr)) / sr
        noise = rng.normal(size=len(t))
        high = noise - np.r_[0, noise[:-1]]
        return (0.35 * high + 0.30 * np.sin(2 * np.pi * 1540 * t)) * np.exp(-t * 68)

    def hat():
        t = np.arange(int(0.055 * sr)) / sr
        noise = rng.normal(size=len(t))
        high = noise - np.r_[0, noise[:-1]]
        return high * np.exp(-t * 115) * 0.19

    def pluck(midi, dur, bright=False):
        t = np.arange(int(dur * sr)) / sr
        freq = 440 * 2 ** ((midi - 69) / 12)
        env = (1 - np.exp(-t * 150)) * np.exp(-t / (0.16 if bright else 0.25))
        sig = np.sin(2 * np.pi * freq * t) + (0.35 if bright else 0.23) * np.sin(2 * np.pi * freq * 2 * t)
        sig += (0.14 if bright else 0.07) * np.sin(2 * np.pi * freq * 3 * t)
        return sig * env

    bars = int(np.ceil(args.duration / (beat * 4)))
    roots = [48, 48, 51, 44, 48, 51, 46, 43]
    arp = [[72, 75, 79, 84], [75, 79, 82, 86], [68, 72, 75, 80], [67, 71, 74, 79]]
    for bar in range(bars):
        at = bar * 4 * beat
        for b in ([0, 1.5, 2.5] if bar % 2 == 0 else [0, 2, 3.5]):
            add(drums, kick(), at + b * beat, 0.092)
        for b in [1, 3]:
            add(drums, rim(), at + b * beat, 0.035, pan=-0.12)
        for eighth in range(8):
            add(drums, hat(), at + eighth * beat / 2, 0.024 if eighth % 2 else 0.015, pan=0.28)
        root = roots[bar % len(roots)]
        for b, off in [(0, 0), (0.75, 12), (1.5, 7), (2.5, 0), (3.25, 12)]:
            add(tonal, pluck(root + off, 0.36), at + b * beat, 0.058, pan=-0.06)
        motif = arp[bar % 4]
        for idx, midi in enumerate(motif):
            add(tonal, pluck(midi, 0.30, True), at + (0.5 + idx * 0.75) * beat, 0.018, pan=0.22 if idx % 2 == 0 else -0.22)

    fade = np.minimum(1, np.arange(count) / (sr * 0.25)).astype(np.float32)
    fade *= np.minimum(1, (count - 1 - np.arange(count)) / (sr * 1.2)).astype(np.float32)
    drums *= fade[:, None]
    tonal *= fade[:, None]
    mix = drums + tonal
    scale = 0.23 / max(0.23, float(np.max(np.abs(mix))))
    drums *= scale
    tonal *= scale
    mix *= scale

    def write_wav(name, samples, peak=None):
        values = np.asarray(samples, dtype=np.float32)
        if peak:
            values = values * (peak / max(float(np.max(np.abs(values))), 1e-6))
        channels = 1 if values.ndim == 1 else values.shape[1]
        with wave.open(str(out_dir / name), 'wb') as f:
            f.setnchannels(channels)
            f.setsampwidth(2)
            f.setframerate(sr)
            f.writeframes((np.clip(values, -0.999, 0.999) * 32767).astype('<i2').tobytes())
        return {'file': f'assets/audio/{name}', 'duration': round(len(values) / sr, 6), 'sampleRate': sr, 'channels': channels}

    manifest = {
        'bgm': write_wav(f'bgm-bed-{args.bpm}bpm.wav', mix),
        'stems': {
            'drums': write_wav('bgm-drums-stem.wav', drums),
            'tonal': write_wav('bgm-tonal-stem.wav', tonal),
        },
        'bpm': args.bpm,
        'sfx': [],
    }

    # Action SFX library
    t = np.arange(int(0.14 * sr)) / sr
    pop = (np.sin(2 * np.pi * 740 * t) + 0.35 * np.sin(2 * np.pi * 1480 * t)) * np.exp(-t * 52) * (1 - np.exp(-t * 1800))
    manifest['sfx'].append({'id': 'ui-confirm', **write_wav('sfx-ui-confirm.wav', pop, 0.16)})

    t = np.arange(int(0.45 * sr)) / sr
    noise = rng.normal(size=len(t))
    whoosh = (noise - np.r_[0, noise[:-1]]) * np.exp(-t * 8.5) * np.sin(np.pi * np.minimum(1, t / 0.45))
    manifest['sfx'].append({'id': 'action-whoosh', **write_wav('sfx-action-whoosh.wav', whoosh, 0.22)})

    t = np.arange(int(0.42 * sr)) / sr
    phase = 2 * np.pi * (240 * t - 165 * t * t)
    fail = (np.sin(phase) + 0.32 * np.sin(phase * 2)) * np.exp(-t * 10) * (1 - np.exp(-t * 700))
    manifest['sfx'].append({'id': 'fail-drop', **write_wav('sfx-fail-drop.wav', fail, 0.30)})

    win = np.zeros(int(0.68 * sr), dtype=np.float32)
    for at, freq in [(0.0, 587.33), (0.14, 783.99), (0.28, 1046.50)]:
        t = np.arange(int(0.36 * sr)) / sr
        tone = (np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2 * t)) * np.exp(-t * 11) * (1 - np.exp(-t * 1100))
        off = int(at * sr)
        win[off:off + len(tone)] += tone
    manifest['sfx'].append({'id': 'win-chime', **write_wav('sfx-win-chime.wav', win, 0.28)})

    (out_dir / 'music-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == '__main__':
    main()
