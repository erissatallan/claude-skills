#!/usr/bin/env bash
# Turn one source clip into web files: a capped 1080p and 720p MP4 plus a poster.
#   encode_video.sh SOURCE OUT_PREFIX [--start S] [--duration S] [--poster S] [--crop W:H:X:Y] [--fps N] [--audio]
# Writes OUT_PREFIX-1080.mp4 (when the source is big enough), OUT_PREFIX-720.mp4 and OUT_PREFIX.jpg. Never upscales. Silent unless --audio.
# --poster is a time in the output clip: pick a frame that says something, not the first one.
set -euo pipefail
usage() { sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; }
case "${1:-}" in -h|--help|"") usage; exit 0;; esac
[ $# -ge 2 ] || { usage >&2; exit 2; }
src=$1; out=$2; shift 2
start=0; dur=; poster=1; crop=; fps=; audio=0
while [ $# -gt 0 ]; do
  case $1 in
    --start) start=$2; shift 2;; --duration) dur=$2; shift 2;; --poster) poster=$2; shift 2;;
    --crop) crop=$2; shift 2;; --fps) fps=$2; shift 2;; --audio) audio=1; shift;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done
command -v ffmpeg >/dev/null || { echo "ffmpeg is not installed (macOS: brew install ffmpeg)" >&2; exit 1; }
[ -f "$src" ] || { echo "no such file: $src" >&2; exit 1; }
if head -c 60 "$src" | grep -q git-lfs; then echo "$src is a Git LFS pointer, not a video: run 'git lfs pull'" >&2; exit 1; fi
mkdir -p "$(dirname "$out")"
probe() { ffprobe -v error -select_streams v:0 -show_entries "$1" -of csv=p=0 "$2" | head -1 | tr -d ','; }

encode() { # short-side crf maxrate bufsize
  local vf=""
  [ -n "$crop" ] && vf="crop=$crop,"
  vf="${vf}scale='if(gt(iw,ih),-2,min($1,trunc(iw/2)*2))':'if(gt(iw,ih),min($1,trunc(ih/2)*2),-2)'"
  [ -n "$fps" ] && vf="$vf,fps=$fps"
  local a=(-an); [ "$audio" = 1 ] && a=(-c:a aac -b:a 96k)
  local t=(); [ -n "$dur" ] && t=(-t "$dur")
  ffmpeg -nostdin -hide_banner -loglevel error -y -ss "$start" -i "$src" ${t[@]+"${t[@]}"} -vf "$vf" \
    -c:v libx264 -preset slow -crf "$2" -maxrate "$3" -bufsize "$4" -pix_fmt yuv420p -movflags +faststart "${a[@]}" "$out-$1.mp4"
}
w=$(probe stream=width "$src"); h=$(probe stream=height "$src")
[ -n "$crop" ] && { w=${crop%%:*}; h=$(echo "$crop" | cut -d: -f2); }
short=$(( w < h ? w : h )); big="$out-720.mp4"
encode 720 26 1100k 2200k & p2=$!
if [ "$short" -gt 720 ]; then big="$out-1080.mp4"; encode 1080 24 2200k 4400k; else echo "source is only ${short}px on its short side, so no 1080p version"; fi
wait $p2
len=$(probe format=duration "$big")
awk "BEGIN{exit !($poster < $len)}" || { echo "--poster $poster is past the end of the ${len}s clip: no poster written" >&2; exit 1; }
ffmpeg -nostdin -hide_banner -loglevel error -y -ss "$poster" -i "$big" -frames:v 1 -vf "scale='min(1280,iw)':-2:out_range=full,format=yuvj420p" -q:v 5 "$out.jpg"
ls -lh "$big" "$out-720.mp4" "$out.jpg" | awk '{print $5, $NF}' | uniq
echo "Next: contact_sheet.sh $big and look at every frame before publishing."
