#!/usr/bin/env python3
"""Synthesize Mandarin neural voiceover (via edge-tts) and warm acoustic instrumental BGM
(nylon guitar + felt piano + soft pad), then mix with smooth envelope ducking and -16 LUFS
broadcast loudness normalization.

Script JSON format (example):
[
  {"id": "vo_a", "start": 0.65, "rate": "-8%", "text": "在河北岗底的太行深处，苹果在枝头慢慢变甜。"},
  {"id": "vo_b", "start": 7.80, "rate": "-8%", "text": "认领一棵苹安树，把一整季的山风与阳光，留给最想念的人。"},
  {"id": "vo_c", "start": 14.60, "rate": "-3%", "text": "不赶时间的甜，刚刚好送到你手里。太行深处，把山里的秋天，寄给你。"}
]

Usage:
  python3 synth_voice_and_bgm.py --script script.json --duration 24.5 --out-dir ./audio
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import wave
import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 48000


def find_bin(name: str, fallbacks: list[str]) -> str:
    found = shutil.which(name)
    if found:
        return found
    for fb in fallbacks:
        p = os.path.expanduser(fb)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"Required binary '{name}' not found in PATH or {fallbacks}")


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def karplus_nylon(freq: float, dur: float, rng: np.random.Generator, brightness: float = 0.40) -> np.ndarray:
    n_samples = int(dur * SR)
    period = max(2, int(round(SR / freq)))
    exc = rng.normal(0.0, 1.0, period).astype(np.float64)
    b, a = butter(2, min(0.45, (freq * 3.2) / (SR * 0.5)), btype="low")
    exc = lfilter(b, a, exc)
    exc -= np.mean(exc)
    exc /= max(np.max(np.abs(exc)), 1e-6)

    buf = np.zeros(n_samples + period, dtype=np.float64)
    buf[:period] = exc
    decay = 0.9965 if freq < 260 else 0.9950
    c0 = 0.5 + 0.35 * (1.0 - brightness)
    c1 = 1.0 - c0
    for i in range(period, n_samples):
        buf[i] = decay * (c0 * buf[i - period] + c1 * buf[i - period - 1])
    y = buf[:n_samples]
    t = np.arange(n_samples) / SR
    env = (1.0 - np.exp(-t * 140.0)) * np.exp(-t / max(0.8, dur * 0.55))
    return (y * env).astype(np.float32)


def felt_piano_note(freq: float, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t * 45.0)) * np.exp(-t / (dur * 0.42))
    sig = (
        1.00 * np.sin(2 * np.pi * freq * t)
        + 0.28 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 1.4)
        + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t * 2.6)
        + 0.025 * np.sin(2 * np.pi * freq * 4.0 * t) * np.exp(-t * 4.0)
    )
    return (sig * env).astype(np.float32)


def warm_pad_chord(midis: list[int], dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n, dtype=np.float64)
    for idx, m in enumerate(midis):
        f = midi_to_hz(m)
        sig += 0.5 * np.sin(2 * np.pi * (f * 0.9992) * t + idx * 0.7)
        sig += 0.5 * np.sin(2 * np.pi * (f * 1.0008) * t + idx * 1.3)
        sig += 0.14 * np.sin(2 * np.pi * (f * 2.0) * t)
    att = np.minimum(1.0, t / 0.9)
    rel = np.minimum(1.0, (dur - t) / 1.1)
    return (sig * np.clip(att * rel, 0.0, 1.0) / max(len(midis), 1)).astype(np.float32)


def add_stereo(target: np.ndarray, mono: np.ndarray, at_sec: float, gain: float = 1.0, pan: float = 0.0):
    start = max(0, int(at_sec * SR))
    length = min(len(mono), len(target) - start)
    if length <= 0:
        return
    m = mono[:length] * gain
    target[start:start + length, 0] += m * np.sqrt((1.0 - pan) * 0.5)
    target[start:start + length, 1] += m * np.sqrt((1.0 + pan) * 0.5)


def simple_stereo_reverb(stereo: np.ndarray) -> np.ndarray:
    taps_l = [(0.029, 0.24), (0.047, 0.19), (0.073, 0.15), (0.113, 0.11), (0.167, 0.08)]
    taps_r = [(0.031, 0.24), (0.053, 0.19), (0.079, 0.15), (0.121, 0.11), (0.173, 0.08)]
    wet = np.zeros_like(stereo)
    for d, g in taps_l:
        s = int(d * SR)
        wet[s:, 0] += stereo[:-s, 0] * g
    for d, g in taps_r:
        s = int(d * SR)
        wet[s:, 1] += stereo[:-s, 1] * g
    sos = butter(2, 2600 / (SR * 0.5), btype="low", output="sos")
    wet[:, 0] = sosfilt(sos, wet[:, 0])
    wet[:, 1] = sosfilt(sos, wet[:, 1])
    return stereo * 0.85 + wet * 0.38


def write_wav(path: Path, data: np.ndarray):
    arr = np.asarray(data, dtype=np.float32)
    ch = 1 if arr.ndim == 1 else arr.shape[1]
    pcm = (np.clip(arr, -0.999, 0.999) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def load_wav(path: Path, stereo: bool = False) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
        if stereo:
            return arr.reshape(-1, 2)
        if wf.getnchannels() == 2:
            return arr.reshape(-1, 2).mean(axis=1)
        return arr


def generate_warm_bgm(out_wav: Path, duration: float, bpm: float = 68.0, seed: int = 20261015):
    rng = np.random.default_rng(seed)
    total = int(round(duration * SR))
    stereo = np.zeros((total, 2), dtype=np.float32)
    beat = 60.0 / bpm
    bar_dur = beat * 4.0

    # Warm D-major organic progression (cycles cleanly for any duration)
    cycle = [
        {"bass": 50, "pad": [57, 62, 66, 69], "arp": [50, 57, 62, 66, 69, 66, 62, 57], "mel": [(0.0, 74), (2.5, 73)]},
        {"bass": 47, "pad": [54, 59, 62, 66], "arp": [47, 54, 59, 62, 66, 62, 59, 54], "mel": [(0.0, 71), (2.0, 74)]},
        {"bass": 43, "pad": [55, 59, 62, 66], "arp": [43, 50, 55, 59, 62, 59, 55, 50], "mel": [(0.0, 74), (2.5, 76)]},
        {"bass": 45, "pad": [55, 57, 61, 64], "arp": [45, 52, 57, 61, 64, 61, 57, 52], "mel": [(0.0, 73), (2.0, 71)]},
        {"bass": 50, "pad": [57, 62, 66, 69], "arp": [50, 57, 62, 66, 69, 66, 62, 57], "mel": [(0.0, 74), (2.5, 78)]},
        {"bass": 43, "pad": [55, 59, 62, 66], "arp": [43, 50, 55, 59, 62, 59, 55, 50], "mel": [(0.0, 76), (2.0, 74)]},
    ]
    resolve = {"bass": 50, "pad": [57, 62, 66, 73], "arp": [50, 57, 62, 66], "mel": [(0.0, 74)]}

    n_bars = int(np.ceil(duration / bar_dur))
    for b_idx in range(n_bars):
        bar_t = b_idx * bar_dur
        if bar_t >= duration:
            break
        ch = resolve if b_idx == n_bars - 1 else cycle[b_idx % len(cycle)]
        add_stereo(stereo, warm_pad_chord(ch["pad"], min(bar_dur + 0.8, duration - bar_t)), bar_t, gain=0.14)
        add_stereo(stereo, felt_piano_note(midi_to_hz(ch["bass"]), min(3.8, duration - bar_t)), bar_t, gain=0.17, pan=-0.12)
        for step, midi in enumerate(ch["arp"]):
            t_note = bar_t + step * (beat * 0.5)
            if t_note >= duration - 0.3:
                break
            pan = -0.22 + (step % 4) * 0.14
            pluck = karplus_nylon(midi_to_hz(midi), min(2.4, duration - t_note), rng, brightness=0.38)
            vel = 0.20 if step == 0 else (0.14 if step % 2 == 0 else 0.11)
            add_stereo(stereo, pluck, t_note, gain=vel, pan=pan)
        for beat_off, mel_midi in ch["mel"]:
            t_mel = bar_t + beat_off * beat
            if t_mel >= duration - 0.4:
                break
            add_stereo(stereo, felt_piano_note(midi_to_hz(mel_midi), min(3.0, duration - t_mel)), t_mel, gain=0.13, pan=0.18)

    stereo = simple_stereo_reverb(stereo)
    sos_lp = butter(2, 4800 / (SR * 0.5), btype="low", output="sos")
    stereo[:, 0] = sosfilt(sos_lp, stereo[:, 0])
    stereo[:, 1] = sosfilt(sos_lp, stereo[:, 1])

    idx = np.arange(total, dtype=np.float32)
    env = (np.minimum(1.0, idx / (SR * 0.8)) * np.minimum(1.0, (total - 1 - idx) / (SR * 2.2)))[:, None]
    stereo *= env
    peak = max(float(np.max(np.abs(stereo))), 1e-6)
    stereo *= 0.45 / peak
    write_wav(out_wav, stereo)


def main():
    parser = argparse.ArgumentParser(description="Synthesize Mandarin VO + warm acoustic BGM + ducked master mix.")
    parser.add_argument("--script", required=True, help="JSON list of {id, start, text, [rate], [pitch]}")
    parser.add_argument("--duration", type=float, required=True, help="Total audio duration in seconds")
    parser.add_argument("--out-dir", required=True, help="Output directory for audio files")
    parser.add_argument("--voice", default="zh-CN-XiaoxiaoNeural", help="edge-tts voice (default: zh-CN-XiaoxiaoNeural)")
    parser.add_argument("--default-rate", default="-6%", help="Default speaking rate")
    parser.add_argument("--default-pitch", default="-2Hz", help="Default speaking pitch")
    parser.add_argument("--bpm", type=float, default=68.0, help="BGM tempo in BPM (default: 68)")
    parser.add_argument("--no-bgm", action="store_true", help="Skip BGM and output clean voiceover only")
    args = parser.parse_args()

    ffmpeg = find_bin("ffmpeg", ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"])
    uvx = find_bin("uvx", ["~/.local/bin/uvx", "~/.cargo/bin/uvx", "/opt/homebrew/bin/uvx"])

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    segments = json.loads(Path(args.script).read_text(encoding="utf-8"))

    total = int(round(args.duration * SR))
    vo_track = np.zeros(total, dtype=np.float32)
    duck_mask = np.zeros(total, dtype=np.float32)

    for seg in segments:
        seg_id = seg["id"]
        start_sec = float(seg["start"])
        rate = seg.get("rate", args.default_rate)
        pitch = seg.get("pitch", args.default_pitch)
        mp3 = out_dir / f"{seg_id}.mp3"
        wav = out_dir / f"{seg_id}_48k.wav"

        subprocess.run([
            uvx, "--from", "edge-tts", "edge-tts",
            "--voice", args.voice,
            f"--rate={rate}",
            f"--pitch={pitch}",
            "--text", seg["text"],
            "--write-media", str(mp3),
        ], check=True)

        subprocess.run([
            ffmpeg, "-y", "-i", str(mp3),
            "-af", "highpass=f=85,equalizer=f=220:t=q:w=1.2:g=1.5,equalizer=f=3200:t=q:w=1.5:g=-1.0,loudnorm=I=-16:TP=-2:LRA=9",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav),
            "-loglevel", "error",
        ], check=True)

        samples = load_wav(wav, stereo=False)
        s0 = int(round(start_sec * SR))
        length = min(len(samples), total - s0)
        if length > 0:
            vo_track[s0:s0 + length] += samples[:length]
            win = int(0.05 * SR)
            energy = np.convolve(np.abs(samples[:length]), np.ones(win) / win, mode="same")
            duck_mask[s0:s0 + length] = np.maximum(duck_mask[s0:s0 + length], (energy > 0.012).astype(np.float32))
        print(f"Placed {seg_id}: {start_sec:.2f}s -> {start_sec + length / SR:.2f}s ({length / SR:.2f}s)")

    if args.no_bgm:
        mixed = np.stack([vo_track, vo_track], axis=1) * 0.92
    else:
        bgm_wav = out_dir / "bgm_warm_acoustic.wav"
        generate_warm_bgm(bgm_wav, args.duration, bpm=args.bpm)
        bgm = load_wav(bgm_wav, stereo=True)
        kernel = np.hanning(int(0.45 * SR))
        kernel /= kernel.sum()
        duck_smooth = np.clip(np.convolve(duck_mask, kernel, mode="same") * 1.4, 0.0, 1.0)
        bgm_gain = (0.34 - 0.17 * duck_smooth)[:, None]
        mixed = bgm * bgm_gain + vo_track[:, None] * 0.92

    peak = float(np.max(np.abs(mixed)))
    if peak > 0.92:
        mixed *= 0.92 / peak

    master_raw = out_dir / "master_mix_raw.wav"
    master_wav = out_dir / "master_mix_final.wav"
    write_wav(master_raw, mixed)
    subprocess.run([
        ffmpeg, "-y", "-i", str(master_raw),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav),
        "-loglevel", "error",
    ], check=True)
    print(f"Final master audio ready: {master_wav}")


if __name__ == "__main__":
    main()
