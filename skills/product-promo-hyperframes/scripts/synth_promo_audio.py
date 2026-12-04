#!/usr/bin/env python3
"""Viral-grade Promo Audio Engine:
- Mandarin neural voiceover (edge-tts) with exact duration reporting
- 2 BGM moods: 'upbeat' (112 BPM modern SaaS groove) or 'warm' (68 BPM acoustic guitar + felt piano)
- Beat-grid generator (outputs beatmap.json so HyperFrames scenes cut on exact BPM beats)
- Multi-type Foley SFX layer: click, whoosh, chime, drop, riser (--sfx "whoosh@5.8,click@7.2,chime@15.4,drop@22.4")
- Smooth voiceover envelope ducking + -16 LUFS broadcast loudness normalization

Usage:
  python3 synth_promo_audio.py --script script.json --duration 26.8 --mood upbeat \
    --sfx "whoosh@5.1,click@7.5,whoosh@10.7,whoosh@14.2,chime@15.3,chime@16.3,chime@17.3,whoosh@18.7,drop@22.3" \
    --out-dir ./hf-project/assets/audio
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
    raise FileNotFoundError(f"Required binary '{name}' not found")


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def add_stereo(target: np.ndarray, mono: np.ndarray, at_sec: float, gain: float = 1.0, pan: float = 0.0):
    s0 = max(0, int(at_sec * SR))
    n = min(len(mono), len(target) - s0)
    if n <= 0:
        return
    m = mono[:n] * gain
    target[s0:s0 + n, 0] += m * np.sqrt((1.0 - pan) * 0.5)
    target[s0:s0 + n, 1] += m * np.sqrt((1.0 + pan) * 0.5)


def write_wav(path: Path, data: np.ndarray):
    arr = np.asarray(data, dtype=np.float32)
    ch = 1 if arr.ndim == 1 else arr.shape[1]
    pcm = (np.clip(arr, -0.999, 0.999) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def load_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
        return arr.reshape(-1, 2).mean(axis=1) if wf.getnchannels() == 2 else arr


# ---- Foley SFX primitives ----
def sfx_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp tactile mouse/UI button click."""
    t = np.arange(int(0.055 * SR)) / SR
    burst = rng.normal(0, 1, len(t)) * np.exp(-t * 240.0)
    tone = np.sin(2 * np.pi * 1850 * t) * np.exp(-t * 140.0) + 0.5 * np.sin(2 * np.pi * 3400 * t) * np.exp(-t * 200.0)
    return (0.45 * burst + 0.65 * tone).astype(np.float32)


def sfx_whoosh(rng: np.random.Generator, dur: float = 0.34) -> np.ndarray:
    """Smooth cinematic camera pan/zoom air whoosh."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.normal(0, 1, n).astype(np.float64)
    # Bandpass around 500-1800Hz shaped with bell envelope
    sos = butter(3, [260 / (SR * 0.5), 1900 / (SR * 0.5)], btype="bandpass", output="sos")
    w = sosfilt(sos, noise)
    env = np.sin(np.pi * (t / dur)) ** 1.7
    # Subtle low-mid air body sweep
    sweep = np.sin(np.cumsum(140.0 + 380.0 * np.sin(np.pi * t / dur)) / SR * 2 * np.pi) * 0.25
    return ((w * 2.2 + sweep) * env).astype(np.float32)


def sfx_chime(pitch_mul: float = 1.0) -> np.ndarray:
    """Bright dual-harmonic social lead / notification chime."""
    t = np.arange(int(0.28 * SR)) / SR
    f1 = 1046.5 * pitch_mul
    f2 = 1568.0 * pitch_mul
    s1 = np.sin(2 * np.pi * f1 * t) * np.exp(-t * 16.0)
    s2 = np.sin(2 * np.pi * f2 * np.maximum(0.0, t - 0.045)) * np.exp(-np.maximum(0.0, t - 0.045) * 14.0) * (t >= 0.045)
    return ((0.65 * s1 + 0.55 * s2) * (1.0 - np.exp(-t * 600.0))).astype(np.float32)


def sfx_drop() -> np.ndarray:
    """Warm sub-bass impact drop for hero Logo reveal."""
    t = np.arange(int(0.65 * SR)) / SR
    freq = 44.0 + 96.0 * np.exp(-t * 18.0)
    phase = np.cumsum(freq) / SR * 2.0 * np.pi
    sub = np.sin(phase) * np.exp(-t * 4.8) * (1.0 - np.exp(-t * 250.0))
    shimmer = np.sin(2 * np.pi * 523.25 * t) * np.exp(-t * 5.5) * 0.16
    return (sub + shimmer).astype(np.float32)


def sfx_riser(rng: np.random.Generator, dur: float = 0.55) -> np.ndarray:
    """Short tension swell before a major cut."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    sos = butter(2, [400 / (SR * 0.5), 2800 / (SR * 0.5)], btype="bandpass", output="sos")
    w = sosfilt(sos, noise)
    env = (t / dur) ** 2.4 * np.minimum(1.0, (dur - t) / 0.03)
    return (w * 1.8 * env).astype(np.float32)


def generate_upbeat_saas_bgm(duration: float, outro_start: float, bpm: float = 112.0, seed: int = 20261203) -> np.ndarray:
    rng = np.random.default_rng(seed)
    total = int(round(duration * SR))
    bgm = np.zeros((total, 2), dtype=np.float32)
    beat = 60.0 / bpm
    bar_dur = beat * 4.0

    def rhodes(midis, dur):
        n = int(dur * SR)
        t = np.arange(n) / SR
        sig = np.zeros(n, dtype=np.float64)
        for m in midis:
            f = midi_to_hz(m)
            sig += np.sin(2 * np.pi * f * t) + 0.24 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 2.2) + 0.16 * np.sin(2 * np.pi * f * 3 * t) * np.exp(-t * 14.0)
        return (sig * (1.0 - np.exp(-t * 95.0)) * np.exp(-t / max(0.7, dur * 0.65)) / len(midis)).astype(np.float32)

    def pluck(midi, dur):
        n = int(dur * SR)
        t = np.arange(n) / SR
        f = midi_to_hz(midi)
        return ((np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 6.0)) * (1.0 - np.exp(-t * 220.0)) * np.exp(-t / 0.18)).astype(np.float32)

    t_k = np.arange(int(0.16 * SR)) / SR
    kick = (np.sin(np.cumsum(48.0 + 95.0 * np.exp(-t_k * 42.0)) / SR * 2 * np.pi) * np.exp(-t_k * 26.0)).astype(np.float32)

    chords = [
        {"bass": 41, "pad": [53, 57, 60, 64], "arp": [69, 72, 76, 72]},
        {"bass": 43, "pad": [55, 59, 62, 64], "arp": [71, 74, 76, 74]},
        {"bass": 40, "pad": [52, 55, 59, 62], "arp": [67, 71, 74, 71]},
        {"bass": 45, "pad": [57, 60, 64, 67], "arp": [69, 72, 76, 79]},
    ]
    for b in range(int(np.ceil(duration / bar_dur))):
        t0 = b * bar_dur
        if t0 >= duration - 0.5:
            break
        ch = chords[b % len(chords)]
        is_outro = t0 >= outro_start
        add_stereo(bgm, rhodes(ch["pad"], min(bar_dur * 0.96, duration - t0)), t0, gain=0.22)
        add_stereo(bgm, pluck(ch["bass"], 0.55), t0, gain=0.18)
        if not is_outro:
            add_stereo(bgm, rhodes(ch["pad"], beat * 1.4), t0 + 2.5 * beat, gain=0.14, pan=0.12)
            add_stereo(bgm, pluck(ch["bass"] + 12, 0.35), t0 + 1.5 * beat, gain=0.10)
            add_stereo(bgm, pluck(ch["bass"], 0.45), t0 + 2.5 * beat, gain=0.15)
            for kb in (0.0, 1.5, 2.5):
                add_stereo(bgm, kick, t0 + kb * beat, gain=0.15)
            for sb in (1.0, 3.0):
                ts = np.arange(int(0.08 * SR)) / SR
                ns = rng.normal(0, 1, len(ts))
                snap = ((0.38 * (ns - np.r_[0.0, ns[:-1]]) + 0.32 * np.sin(2 * np.pi * 1680 * ts)) * np.exp(-ts * 65.0)).astype(np.float32)
                add_stereo(bgm, snap, t0 + sb * beat, gain=0.055, pan=-0.10)
            for e in range(8):
                th = np.arange(int(0.045 * SR)) / SR
                nh = rng.normal(0, 1, len(th))
                hat = ((nh - np.r_[0.0, nh[:-1]]) * np.exp(-th * 130.0) * 0.20).astype(np.float32)
                add_stereo(bgm, hat, t0 + e * 0.5 * beat, gain=0.045 if e % 2 else 0.025, pan=0.22)
            for idx, m in enumerate(ch["arp"]):
                add_stereo(bgm, pluck(m, 0.28), t0 + (0.5 + idx * 0.75) * beat, gain=0.065, pan=-0.22 if idx % 2 else 0.22)

    sos = butter(2, 5400 / (SR * 0.5), btype="low", output="sos")
    bgm[:, 0] = sosfilt(sos, bgm[:, 0])
    bgm[:, 1] = sosfilt(sos, bgm[:, 1])
    idx = np.arange(total, dtype=np.float32)
    bgm *= (np.minimum(1.0, idx / (SR * 0.35)) * np.minimum(1.0, (total - 1 - idx) / (SR * 1.8)))[:, None]
    bgm *= 0.42 / max(float(np.max(np.abs(bgm))), 1e-6)
    return bgm


def generate_warm_acoustic_bgm(duration: float, bpm: float = 68.0, seed: int = 20261015) -> np.ndarray:
    rng = np.random.default_rng(seed)
    total = int(round(duration * SR))
    bgm = np.zeros((total, 2), dtype=np.float32)
    beat = 60.0 / bpm
    bar_dur = beat * 4.0

    def nylon(freq, dur):
        n = int(dur * SR)
        p = max(2, int(round(SR / freq)))
        exc = rng.normal(0.0, 1.0, p)
        b, a = butter(2, min(0.45, (freq * 3.2) / (SR * 0.5)), btype="low")
        exc = lfilter(b, a, exc)
        exc = (exc - exc.mean()) / max(np.max(np.abs(exc)), 1e-6)
        buf = np.zeros(n + p)
        buf[:p] = exc
        decay = 0.9965 if freq < 260 else 0.9950
        for i in range(p, n):
            buf[i] = decay * (0.71 * buf[i - p] + 0.29 * buf[i - p - 1])
        t = np.arange(n) / SR
        return (buf[:n] * (1.0 - np.exp(-t * 140.0)) * np.exp(-t / max(0.8, dur * 0.55))).astype(np.float32)

    def piano(freq, dur):
        n = int(dur * SR)
        t = np.arange(n) / SR
        return ((np.sin(2 * np.pi * freq * t) + 0.28 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 1.4)) * (1.0 - np.exp(-t * 45.0)) * np.exp(-t / (dur * 0.42))).astype(np.float32)

    chords = [
        {"bass": 50, "arp": [50, 57, 62, 66, 69, 66, 62, 57], "mel": [(0.0, 74), (2.5, 73)]},
        {"bass": 47, "arp": [47, 54, 59, 62, 66, 62, 59, 54], "mel": [(0.0, 71), (2.0, 74)]},
        {"bass": 43, "arp": [43, 50, 55, 59, 62, 59, 55, 50], "mel": [(0.0, 74), (2.5, 76)]},
        {"bass": 45, "arp": [45, 52, 57, 61, 64, 61, 57, 52], "mel": [(0.0, 73), (2.0, 71)]},
    ]
    for b in range(int(np.ceil(duration / bar_dur))):
        t0 = b * bar_dur
        if t0 >= duration:
            break
        ch = chords[b % len(chords)]
        add_stereo(bgm, piano(midi_to_hz(ch["bass"]), min(3.8, duration - t0)), t0, gain=0.18, pan=-0.12)
        for s, m in enumerate(ch["arp"]):
            tn = t0 + s * beat * 0.5
            if tn >= duration - 0.3:
                break
            add_stereo(bgm, nylon(midi_to_hz(m), min(2.4, duration - tn)), tn, gain=0.19 if s == 0 else 0.13, pan=-0.22 + (s % 4) * 0.14)
        for bo, mm in ch["mel"]:
            tm = t0 + bo * beat
            if tm < duration - 0.4:
                add_stereo(bgm, piano(midi_to_hz(mm), min(3.0, duration - tm)), tm, gain=0.13, pan=0.18)

    sos = butter(2, 4800 / (SR * 0.5), btype="low", output="sos")
    bgm[:, 0] = sosfilt(sos, bgm[:, 0])
    bgm[:, 1] = sosfilt(sos, bgm[:, 1])
    idx = np.arange(total, dtype=np.float32)
    bgm *= (np.minimum(1.0, idx / (SR * 0.8)) * np.minimum(1.0, (total - 1 - idx) / (SR * 2.0)))[:, None]
    bgm *= 0.44 / max(float(np.max(np.abs(bgm))), 1e-6)
    return bgm


def main():
    parser = argparse.ArgumentParser(description="Synthesize Mandarin VO + BPM beat-grid BGM + Foley SFX + -16 LUFS master.")
    parser.add_argument("--script", required=True, help="JSON list of {id, start, text, [rate], [pitch]}")
    parser.add_argument("--duration", type=float, required=True, help="Total audio duration in seconds")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument("--mood", choices=["upbeat", "warm"], default="upbeat", help="BGM mood preset")
    parser.add_argument("--bpm", type=float, default=0.0, help="Override BPM (default: 112 upbeat / 68 warm)")
    parser.add_argument("--voice", default="zh-CN-XiaoxiaoNeural", help="edge-tts Mandarin voice")
    parser.add_argument("--outro-start", type=float, default=-1.0, help="Timestamp where upbeat drums drop out for outro")
    parser.add_argument("--sfx", default="", help="Comma-separated typed SFX cues, e.g. 'click@7.5,whoosh@10.2,chime@15.6,drop@23.5,riser@5.6'")
    args = parser.parse_args()

    ffmpeg = find_bin("ffmpeg", ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"])
    uvx = find_bin("uvx", ["~/.local/bin/uvx", "~/.cargo/bin/uvx", "/opt/homebrew/bin/uvx"])

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    segments = json.loads(Path(args.script).read_text(encoding="utf-8"))
    bpm = args.bpm if args.bpm > 0 else (112.0 if args.mood == "upbeat" else 68.0)

    # Save beatmap.json so HyperFrames scenes can align cuts to exact BPM beats/bars
    beat_sec = 60.0 / bpm
    beats = [round(i * beat_sec, 4) for i in range(int(args.duration / beat_sec) + 1)]
    bars = [round(i * beat_sec * 4.0, 4) for i in range(int(args.duration / (beat_sec * 4.0)) + 1)]
    (out_dir / "beatmap.json").write_text(json.dumps({"bpm": bpm, "beatSec": round(beat_sec, 4), "bars": bars, "beats": beats}, indent=2), encoding="utf-8")

    total = int(round(args.duration * SR))
    vo_track = np.zeros(total, dtype=np.float32)
    duck_mask = np.zeros(total, dtype=np.float32)

    for seg in segments:
        seg_id = seg["id"]
        start_sec = float(seg["start"])
        rate = seg.get("rate", "+6%" if args.mood == "upbeat" else "-6%")
        pitch = seg.get("pitch", "+2Hz" if args.mood == "upbeat" else "-2Hz")
        mp3 = out_dir / f"{seg_id}.mp3"
        wav = out_dir / f"{seg_id}_48k.wav"

        subprocess.run([
            uvx, "--from", "edge-tts", "edge-tts",
            "--voice", args.voice, f"--rate={rate}", f"--pitch={pitch}",
            "--text", seg["text"], "--write-media", str(mp3),
        ], check=True)
        subprocess.run([
            ffmpeg, "-y", "-i", str(mp3),
            "-af", "highpass=f=90,equalizer=f=240:t=q:w=1.2:g=1.2,loudnorm=I=-16:TP=-2:LRA=9",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav), "-loglevel", "error",
        ], check=True)

        samples = load_mono(wav)
        s0 = int(round(start_sec * SR))
        n = min(len(samples), total - s0)
        if n > 0:
            vo_track[s0:s0 + n] += samples[:n]
            win = int(0.05 * SR)
            energy = np.convolve(np.abs(samples[:n]), np.ones(win) / win, mode="same")
            duck_mask[s0:s0 + n] = np.maximum(duck_mask[s0:s0 + n], (energy > 0.012).astype(np.float32))
        print(f"Placed {seg_id}: {start_sec:.2f}s -> {start_sec + n / SR:.2f}s ({n / SR:.2f}s)")

    outro_start = args.outro_start if args.outro_start >= 0 else max(0.0, args.duration - 5.2)
    bgm = generate_upbeat_saas_bgm(args.duration, outro_start, bpm=bpm) if args.mood == "upbeat" else generate_warm_acoustic_bgm(args.duration, bpm=bpm)

    rng = np.random.default_rng(20261203)
    sfx = np.zeros((total, 2), dtype=np.float32)
    chime_idx = 0
    if args.sfx:
        for cue in args.sfx.split(","):
            cue = cue.strip()
            if "@" not in cue:
                continue
            kind, ts_str = cue.split("@", 1)
            kind = kind.strip().lower()
            ts = float(ts_str.strip())
            if kind == "click":
                add_stereo(sfx, sfx_click(rng), ts, gain=0.28)
            elif kind == "whoosh":
                add_stereo(sfx, sfx_whoosh(rng), ts, gain=0.22)
            elif kind == "chime":
                add_stereo(sfx, sfx_chime(1.0 + (chime_idx % 3) * 0.09), ts, gain=0.18, pan=-0.12 if chime_idx % 2 else 0.12)
                chime_idx += 1
            elif kind == "drop":
                add_stereo(sfx, sfx_drop(), ts, gain=0.34)
            elif kind == "riser":
                add_stereo(sfx, sfx_riser(rng), ts, gain=0.18)

    kernel = np.hanning(int(0.32 * SR))
    kernel /= kernel.sum()
    duck_smooth = np.clip(np.convolve(duck_mask, kernel, mode="same") * 1.4, 0.0, 1.0)
    bgm_gain = (0.38 - 0.19 * duck_smooth)[:, None]

    mixed = bgm * bgm_gain + sfx + vo_track[:, None] * 0.94
    peak = float(np.max(np.abs(mixed)))
    if peak > 0.92:
        mixed *= 0.92 / peak

    raw_wav = out_dir / "master_promo_raw.wav"
    final_wav = out_dir / "master_promo.wav"
    write_wav(raw_wav, mixed)
    subprocess.run([
        ffmpeg, "-y", "-i", str(raw_wav),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(final_wav), "-loglevel", "error",
    ], check=True)
    raw_wav.unlink()
    print(f"Final master audio ready: {final_wav} (BPM={bpm}, beatmap.json saved)")


if __name__ == "__main__":
    main()
