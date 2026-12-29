#!/usr/bin/env bash
# Tile frames of a video into one or more images, to check for plates, faces, names, "demo" labels and end cards.
#   contact_sheet.sh VIDEO [OUT_PREFIX] [--every SECONDS] [--from S] [--to S] [--cols N]
# Default: one frame every 2 s, 6 per row, 30 per sheet. Frame N of the whole run is at from + (N-1) x every.
# For a blur boundary use a small window: --from 21.8 --to 23.4 --every 0.1
set -euo pipefail
usage() { sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; }
case "${1:-}" in -h|--help|"") usage; exit 0;; esac
v=$1; shift; out="${v%.*}-sheet"
if [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; then out=$1; shift; fi
every=2; from=0; to=; cols=6
while [ $# -gt 0 ]; do
  case $1 in --every) every=$2; shift 2;; --from) from=$2; shift 2;; --to) to=$2; shift 2;; --cols) cols=$2; shift 2;;
    *) echo "unknown option: $1" >&2; exit 2;; esac
done
command -v ffmpeg >/dev/null || { echo "ffmpeg is not installed" >&2; exit 1; }
[ -f "$v" ] || { echo "no such file: $v" >&2; exit 1; }
range=(-ss "$from"); [ -n "$to" ] && range+=(-to "$to")
# no drawtext: many builds ship without it, so times are worked out from position instead
ffmpeg -nostdin -hide_banner -loglevel error -y "${range[@]}" -i "$v" -vf "fps=1/$every,scale=320:-2,tile=${cols}x5:padding=6:color=white" -fps_mode vfr "$out-%02d.png"
ls "$out"-*.png
echo "Read left to right: frame N is at $from + (N-1) x $every seconds, $((cols * 5)) frames per sheet."
