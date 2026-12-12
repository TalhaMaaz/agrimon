#!/usr/bin/env bash
# Render the 13 pipeline clips and prepare them for the presentation deck.
#
#   notebooks/animation/render.sh            # all scenes, 1080p
#   QUALITY=l notebooks/animation/render.sh  # quick 480p preview
#   notebooks/animation/render.sh S08Pixels   # one scene
#
# Output (all under media/, gitignored):
#   media/clips/NN_<Scene>.mp4      H.264, last frame held 90 s (the deck loops a clip while its
#                                   slide is shown; the hold keeps it from restarting mid-talk)
#   media/clips/NN_<Scene>.png      poster: the frame at 0.9 s (title only), shown before the click
#   media/clips/NN_<Scene>_end.png  the finished frame, for handouts and PDF export
#   media/clips/pipeline_full.mp4   all clips back to back, no holds, for rehearsal
set -euo pipefail
cd "$(dirname "$0")/../.."

DATA_DIR="${DATA_DIR:-../agrimon/data}"                  # the main checkout's data/ (never committed)
PY_DATA="${PY_DATA:-$HOME/miniforge3/envs/agrimon-spikes/bin/python}"
MANIM="${MANIM:-$HOME/miniforge3/envs/agrimon-anim/bin/manim}"
QUALITY="${QUALITY:-h}"                                  # l = 480p15 preview, h = 1080p
LAB="${LAB:-talha@172.30.33.30}"                         # lab PC, for the full run's tile assignment
HOLD_S="${HOLD_S:-90}"

ALL=(S01Pipeline S02Outlines S03Images S04CropMap S05Overview S06Clean S07Labels S08Pixels S09Images S10Fetch S11Store S12Schema S13Next)
SCENES=("${@:-${ALL[@]}}")

mkdir -p media/cache media/clips
if [ ! -s media/cache/field_tiles.csv ]; then
  ssh "$LAB" 'cd ~/agrimon/data/processed/v1 && ~/miniforge3/envs/agrimon-spikes/bin/python -' \
    < notebooks/animation/lab_field_tiles.py > media/cache/field_tiles.csv
fi
"$PY_DATA" notebooks/animation/prep_data.py --data-dir "$DATA_DIR" \
  --out media/cache/anim_data.json --field-tiles media/cache/field_tiles.csv

for S in "${SCENES[@]}"; do
  n=0
  for i in "${!ALL[@]}"; do [ "${ALL[$i]}" = "$S" ] && n=$((i + 1)); done
  nn=$(printf '%02d' "$n")
  "$MANIM" -q"$QUALITY" --fps 30 --disable_caching --media_dir media/manim \
    notebooks/animation/pipeline.py "$S"
  src=$(ls -t media/manim/videos/pipeline/*/"$S".mp4 | head -1)
  # Hold the last frame; re-encode for broad playback (H.264, yuv420p, fast start, no audio).
  ffmpeg -loglevel error -y -i "$src" -vf "tpad=stop_mode=clone:stop_duration=${HOLD_S}" \
    -c:v libx264 -preset slow -crf 22 -pix_fmt yuv420p -movflags +faststart -an "media/clips/${nn}_${S}.mp4"
  ffmpeg -loglevel error -y -ss 0.9 -i "$src" -frames:v 1 "media/clips/${nn}_${S}.png"
  ffmpeg -loglevel error -y -sseof -0.1 -i "$src" -frames:v 1 "media/clips/${nn}_${S}_end.png"
  echo "$nn $S -> $(du -h "media/clips/${nn}_${S}.mp4" | cut -f1)"
done

# Rehearsal copy: the raw scenes back to back.
: > media/clips/concat.txt
for S in "${ALL[@]}"; do
  f=$(ls -t media/manim/videos/pipeline/*/"$S".mp4 2>/dev/null | head -1 || true)
  [ -n "$f" ] && echo "file '$PWD/$f'" >> media/clips/concat.txt
done
ffmpeg -loglevel error -y -f concat -safe 0 -i media/clips/concat.txt -c:v libx264 -crf 22 \
  -pix_fmt yuv420p -movflags +faststart -an media/clips/pipeline_full.mp4
echo "full: $(du -h media/clips/pipeline_full.mp4 | cut -f1)"
