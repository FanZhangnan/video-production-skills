#!/usr/bin/env bash
# Slice a 20-25s highlight trailer clip + 3 crisp 1080p gameplay stills from the main demo MP4.
# Usage: bash export_highlight_clips.sh <main.mp4> <out_dir> [clip_start_sec] [clip_dur_sec] [still1] [still2] [still3]
set -euo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

MAIN_MP4="${1:?Usage: export_highlight_clips.sh <main.mp4> <out_dir> [start] [dur] [t1] [t2] [t3]}"
OUT_DIR="${2:?Usage: export_highlight_clips.sh <main.mp4> <out_dir> [start] [dur] [t1] [t2] [t3]}"
CLIP_START="${3:-17.0}"
CLIP_DUR="${4:-23.0}"
STILL_1="${5:-21.0}"
STILL_2="${6:-35.0}"
STILL_3="${7:-75.0}"

mkdir -p "$OUT_DIR"

ffmpeg -y -v error -ss "$CLIP_START" -t "$CLIP_DUR" -i "$MAIN_MP4" \
  -c:v libx264 -preset fast -crf 20 -c:a aac -movflags +faststart \
  "$OUT_DIR/highlight-${CLIP_DUR%.*}s.mp4"

ffmpeg -y -v error -ss "$STILL_1" -i "$MAIN_MP4" -frames:v 1 "$OUT_DIR/01-gameplay-highlight.png"
ffmpeg -y -v error -ss "$STILL_2" -i "$MAIN_MP4" -frames:v 1 "$OUT_DIR/02-core-mechanic.png"
ffmpeg -y -v error -ss "$STILL_3" -i "$MAIN_MP4" -frames:v 1 "$OUT_DIR/03-result-card.png"

ls -lh "$OUT_DIR"
