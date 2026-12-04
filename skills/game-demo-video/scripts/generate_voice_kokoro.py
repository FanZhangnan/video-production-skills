#!/usr/bin/env python3
"""Local offline Mandarin neural TTS (Kokoro ONNX v1.0) with exact sentence captions.

Usage:
  python generate_voice_kokoro.py --script assets/audio/approved-script.json --out-dir assets/audio
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from misaki.zh import ZHG2P


DEFAULT_ENGLISH_IPA = {
    'Toy': 'tˈɔɪ',
    'AI': 'ˌeɪˈaɪ',
    'Agent': 'ˈeɪdʒənt',
    'Token': 'tˈoʊkən',
    'B': 'bˈiː',
}


def chunks(text: str):
    sentences = [s for s in re.findall(r'[^。！？!?；]+[。！？!?；]?', text) if s.strip()]
    output = []
    for sentence in sentences:
        if len(sentence) <= 30:
            output.append(sentence)
            continue
        clauses = [s for s in re.findall(r'[^，,：:]+[，,：:]?', sentence) if s]
        current = ''
        for clause in clauses:
            if current and len(current + clause) > 30:
                output.append(current)
                current = ''
            current += clause
        if current:
            output.append(current)
    return output


def srt_time(value: float) -> str:
    ms = round(value * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def main():
    parser = argparse.ArgumentParser(description='Synthesize Mandarin VO + sentence captions via Kokoro ONNX.')
    parser.add_argument('--script', required=True, help='Path to approved-script.json')
    parser.add_argument('--out-dir', required=True, help='Output directory for WAV/SRT/audio-manifest.json')
    parser.add_argument('--voice', default='zm_yunxi', help='Kokoro voice id (default: zm_yunxi)')
    parser.add_argument('--speed', type=float, default=1.03, help='Speaking speed (default: 1.03)')
    parser.add_argument('--model', default=os.path.expanduser('~/.cache/hyperframes/tts/models/kokoro-v1.0.onnx'))
    parser.add_argument('--voices', default=os.path.expanduser('~/.cache/hyperframes/tts/voices/voices-v1.0.bin'))
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = Path(args.model).resolve()
    voices_path = Path(args.voices).resolve()
    ffmpeg = shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'

    approved = json.loads(Path(args.script).read_text(encoding='utf-8'))
    g2p = ZHG2P()
    engine = Kokoro(str(model_path), str(voices_path))

    def to_phonemes(text: str) -> str:
        value = g2p(text)[0]
        for token, ipa in DEFAULT_ENGLISH_IPA.items():
            value = value.replace(token, ipa)
        # Common Mandarin polyphone fix: 还得 (hái děi)
        value = value.replace('xai↗ tɤ↗', 'xai↗ tei↓')
        unknown = set(value) - set(engine.tokenizer.vocab)
        if unknown:
            raise ValueError(f'Unsupported phonemes for "{text}": {unknown}')
        return value

    segments = []
    for segment in approved:
        pieces = [np.zeros(1800, dtype=np.float32)]
        offset = 0.075
        captions = []
        for sentence in chunks(segment['text']):
            audio, sr = engine.create(to_phonemes(sentence), voice=args.voice, speed=args.speed, is_phonemes=True, trim=True)
            if sr != 24000:
                raise RuntimeError(f'Unexpected Kokoro sample rate: {sr}')
            duration = len(audio) / sr
            captions.append({'text': sentence, 'start': round(offset, 6), 'end': round(offset + duration, 6)})
            pieces.append(audio)
            pause = 0.12 if sentence[-1] in '。！？!?；' else 0.07
            pieces.append(np.zeros(round(pause * sr), dtype=np.float32))
            offset += duration + pause
        pieces.append(np.zeros(1400, dtype=np.float32))
        raw = out_dir / f"{segment['id']}-raw.wav"
        final = out_dir / f"{segment['id']}.wav"
        sf.write(raw, np.concatenate(pieces), 24000, subtype='PCM_16')
        subprocess.run([
            ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-i', str(raw),
            '-af', 'loudnorm=I=-18:TP=-3:LRA=11', '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', str(final)
        ], check=True)
        raw.unlink()
        info = sf.info(final)
        item = {
            **segment,
            'file': f'assets/audio/{final.name}',
            'duration': round(info.duration, 6),
            'sampleRate': info.samplerate,
            'channels': info.channels,
            'captions': captions,
            'timingMethod': 'individually_synthesized_sentence_bounds',
        }
        segments.append(item)
        (out_dir / f"{segment['id']}.srt").write_text(
            '\n\n'.join(f'{i + 1}\n{srt_time(c["start"])} --> {srt_time(c["end"])}\n{c["text"]}' for i, c in enumerate(captions)) + '\n',
            encoding='utf-8',
        )
        print(json.dumps({'id': item['id'], 'duration': item['duration']}, ensure_ascii=False), flush=True)

    music_manifest_path = out_dir / 'music-manifest.json'
    music = json.loads(music_manifest_path.read_text(encoding='utf-8')) if music_manifest_path.exists() else {}
    manifest = {
        'provider': 'local-kokoro-onnx',
        'voice': args.voice,
        'speed': args.speed,
        'modelSampleRate': 24000,
        'outputSampleRate': 48000,
        'segments': segments,
        **music,
        'totalVoiceDuration': round(sum(s['duration'] for s in segments), 6),
        'sources': {
            'kokoroModel': 'https://huggingface.co/hexgrad/Kokoro-82M',
            'modelLicense': 'Apache-2.0',
            'modelSha256': hashlib.sha256(model_path.read_bytes()).hexdigest(),
            'voicesSha256': hashlib.sha256(voices_path.read_bytes()).hexdigest(),
        },
    }
    (out_dir / 'audio-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'totalVoiceDuration': manifest['totalVoiceDuration'], 'segments': len(segments)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
