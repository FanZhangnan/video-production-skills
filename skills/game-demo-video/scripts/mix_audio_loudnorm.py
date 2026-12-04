#!/usr/bin/env python3
"""Mix narration, automated music stems, and SFX with two-pass ffmpeg loudnorm (-15 LUFS / -1.5 dBTP).

Usage:
  python mix_audio_loudnorm.py --plan audio-mix-plan.json --out assets/audio/mix.wav
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess


def run(args):
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-6000:])
    return proc


def envelope(points):
    value = str(points[-1]['v'])
    for a, b in reversed(list(zip(points, points[1:]))):
        if b['t'] == a['t']:
            continue
        seg = f"({a['v']}+({b['v']}-{a['v']})*(t-{a['t']})/({b['t']}-{a['t']}))"
        value = f"if(lt(t,{b['t']}),{seg},{value})"
    return f"if(lt(t,{points[0]['t']}),{points[0]['v']},{value})"


def main():
    parser = argparse.ArgumentParser(description='Two-pass loudnorm audio master from audio-mix-plan.json.')
    parser.add_argument('--plan', required=True, help='Path to audio-mix-plan.json')
    parser.add_argument('--out', required=True, help='Output path for mastered stereo WAV')
    parser.add_argument('--target-lufs', type=float, default=-15.0)
    parser.add_argument('--target-tp', type=float, default=-1.5)
    args = parser.parse_args()

    plan_path = Path(args.plan).resolve()
    root = plan_path.parent
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
    ffprobe = shutil.which('ffprobe') or '/opt/homebrew/bin/ffprobe'

    tracks = []
    for role in ['narration', 'music', 'sfx']:
        tracks.extend([dict(t, role=role) for t in plan.get(role, [])])

    cmd = [ffmpeg, '-y', '-hide_banner', '-v', 'error']
    for track in tracks:
        cmd.extend(['-i', str(root / track['src'])])

    filters = []
    for i, track in enumerate(tracks):
        fs = [
            f"atrim=start={track.get('mediaStart', 0)}:duration={track['duration']}",
            'asetpts=PTS-STARTPTS',
            'aformat=sample_rates=48000:channel_layouts=stereo',
            f"volume={track.get('volume', 1)}",
        ]
        if track.get('points'):
            fs.append(f"volume='{envelope(track['points'])}':eval=frame")
            fs.append('afade=t=in:st=0:d=0.15')
        delay = round(track.get('start', 0) * 1000)
        if delay:
            fs.append(f'adelay={delay}|{delay}')
        filters.append(f'[{i}:a]' + ','.join(fs) + f'[a{i}]')

    filters.append(
        ''.join(f'[a{i}]' for i in range(len(tracks)))
        + f"amix=inputs={len(tracks)}:duration=longest:normalize=0:dropout_transition=0,"
        + f"apad=whole_dur={plan['duration']},atrim=duration={plan['duration']}[mixed]"
    )
    raw = out_path.with_name('mix-unmastered.wav')
    cmd.extend(['-filter_complex', ';'.join(filters), '-map', '[mixed]', '-c:a', 'pcm_f32le', str(raw)])
    run(cmd)

    ln_cfg = f'loudnorm=I={args.target_lufs}:TP={args.target_tp}:LRA=7'
    analysis = run([ffmpeg, '-hide_banner', '-i', str(raw), '-af', f'{ln_cfg}:print_format=json', '-f', 'null', '-'])
    measure = json.loads(re.findall(r'\{\s*"input_i"[\s\S]*?\}', analysis.stderr)[-1])
    norm = (
        f"{ln_cfg}:measured_I={measure['input_i']}:measured_TP={measure['input_tp']}:"
        f"measured_LRA={measure['input_lra']}:measured_thresh={measure['input_thresh']}:"
        f"offset={measure['target_offset']}:linear=true:print_format=json"
    )
    run([ffmpeg, '-y', '-hide_banner', '-i', str(raw), '-af', norm, '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s24le', str(out_path)])
    post = run([ffmpeg, '-hide_banner', '-i', str(out_path), '-af', f'{ln_cfg}:print_format=json', '-f', 'null', '-'])
    post_measure = json.loads(re.findall(r'\{\s*"input_i"[\s\S]*?\}', post.stderr)[-1])
    probe = json.loads(run([ffprobe, '-v', 'error', '-show_entries', 'format=duration:stream=sample_rate,channels', '-of', 'json', str(out_path)]).stdout)
    raw.unlink(missing_ok=True)

    report = {
        'status': 'ok',
        'mixFile': str(out_path),
        'durationSec': round(float(probe['format']['duration']), 3),
        'integratedLufs': float(post_measure['input_i']),
        'truePeakDbtp': float(post_measure['input_tp']),
        'lraLu': float(post_measure['input_lra']),
        'hearingReview': 'Audio measured and decoded; human listening review is not claimed.',
    }
    out_path.with_name('mix-qa.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
