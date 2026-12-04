#!/usr/bin/env python3
"""Verify rendered game demo MP4 against hard delivery specs.

Checks: 16:9 horizontal 1920x1080, >= min-sec (default 60s), full decode exit 0,
zero black frames, and loudness in [-16.5, -13.5] LUFS with TP <= -1.0 dBTP.
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description='Hard QA verification for rendered game demo MP4.')
    parser.add_argument('--mp4', required=True, help='Path to final MP4 file')
    parser.add_argument('--min-sec', type=float, default=60.0, help='Minimum required duration in seconds')
    parser.add_argument('--out-json', default='', help='Optional output JSON path (defaults to <mp4_dir>/成片检查.json)')
    args = parser.parse_args()

    mp4 = Path(args.mp4).resolve()
    ffmpeg = shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
    ffprobe = shutil.which('ffprobe') or '/opt/homebrew/bin/ffprobe'

    probe = json.loads(subprocess.check_output([
        ffprobe, '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(mp4)
    ], text=True))
    vstream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    astream = next(s for s in probe['streams'] if s['codec_type'] == 'audio')

    decode_err = subprocess.run([ffmpeg, '-v', 'error', '-i', str(mp4), '-f', 'null', '-'], capture_output=True, text=True)
    measure = subprocess.run([
        ffmpeg, '-hide_banner', '-i', str(mp4),
        '-vf', 'blackdetect=d=0.1:pix_th=0.05',
        '-af', 'loudnorm=I=-15:TP=-1.5:LRA=7:print_format=json',
        '-f', 'null', '-'
    ], capture_output=True, text=True)

    loud = json.loads(re.findall(r'\{\s*"input_i"[\s\S]*?\}', measure.stderr)[-1])
    blacks = re.findall(r'black_start:.*', measure.stderr)
    width, height = int(vstream['width']), int(vstream['height'])
    duration = round(float(probe['format']['duration']), 3)
    lufs = float(loud['input_i'])
    tp = float(loud['input_tp'])

    checks = {
        'landscape16x9': width > height and abs((width / height) - (16 / 9)) < 0.02,
        'overMinDuration': duration > args.min_sec,
        'fullDecodeOk': decode_err.returncode == 0 and not decode_err.stderr.strip(),
        'zeroBlackFrames': len(blacks) == 0,
        'loudnessInRange': -16.5 <= lufs <= -13.5,
        'truePeakSafe': tp <= -1.0,
    }
    report = {
        'file': mp4.name,
        'sizeMB': round(mp4.stat().st_size / (1024 * 1024), 2),
        'width': width,
        'height': height,
        'fps': vstream['r_frame_rate'],
        'videoCodec': vstream['codec_name'],
        'pixFmt': vstream['pix_fmt'],
        'audioCodec': astream['codec_name'],
        'audioSampleRate': int(astream['sample_rate']),
        'audioChannels': int(astream['channels']),
        'durationSec': duration,
        'blackSegments': blacks,
        'integratedLufs': lufs,
        'truePeakDbtp': tp,
        'lraLu': float(loud['input_lra']),
        'checks': checks,
        'passed': all(checks.values()),
        'hearingNote': 'Measured via ffmpeg loudnorm/ffprobe/blackdetect; human ear review not claimed.',
    }

    out_json = Path(args.out_json) if args.out_json else (mp4.parent / '成片检查.json')
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report['passed']:
        sys.exit(1)


if __name__ == '__main__':
    main()
