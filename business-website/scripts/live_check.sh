#!/usr/bin/env bash
# Check a deployed site the way a visitor or Google would see it.
#   live_check.sh https://example.com /about /pricing [--media /media/hero.mp4] [--redirect /old=/new] [--www]
# Exits 1 if anything fails. A protected preview answers 302 or 401 here: check those in a signed-in browser.
set -uo pipefail
usage() { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; }
case "${1:-}" in -h|--help|"") usage; exit 0;; esac
base=${1%/}; shift; pages=(/); media=(); redirects=(); www=0; fail=0
while [ $# -gt 0 ]; do
  case $1 in --media) media+=("$2"); shift 2;; --redirect) redirects+=("$2"); shift 2;; --www) www=1; shift;;
    /*) pages+=("$1"); shift;; *) echo "unknown argument: $1" >&2; exit 2;; esac
done
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
get() { curl -sS -m 25 "$@"; }
bad() { echo "FAIL  $*"; fail=1; }
titles="$tmp/titles"; : > "$titles"
for p in "${pages[@]}"; do
  code=$(get -o "$tmp/p" -w '%{http_code}' "$base$p") || code=000
  title=$(tr '\n' ' ' < "$tmp/p" 2>/dev/null | sed -n 's/.*<title>\([^<]*\)<.*/\1/p')
  canon=$(tr '\n' ' ' < "$tmp/p" 2>/dev/null | grep -oE '<link[^>]*rel="canonical"[^>]*>' | sed -n 's/.*href="\([^"]*\)".*/\1/p' | head -1)
  [ "$code" = 200 ] && echo "ok    $p  \"$title\"  canonical=${canon:-none}" || bad "$p returned $code"
  [ -n "$title" ] || bad "$p has no <title> in its HTML"
  if grep -qxF "$title" "$titles"; then bad "$p has the same title as another page (per-page HTML is not being served)"; fi
  echo "$title" >> "$titles"
done
get -o "$tmp/home" "$base/"
icons=$(tr '\n' ' ' < "$tmp/home" | grep -oE '<link[^>]*rel="(icon|shortcut icon|apple-touch-icon|manifest)"[^>]*>' | sed -n 's/.*href="\([^"]*\)".*/\1/p')
[ -n "$icons" ] || bad "no icon links in the homepage HTML"
for i in $icons /robots.txt /sitemap.xml; do
  case $i in http*) u=$i;; *) u="$base/${i#/}";; esac
  r=$(get -o /dev/null -w '%{http_code} %{content_type}' "$u")
  case $r in 200\ text/html*) bad "$i returns the app's HTML, not a file";; 200*) echo "ok    $i  $r";; *) bad "$i  $r";; esac
done
for m in ${media[@]+"${media[@]}"}; do
  get -r 0-60 -o "$tmp/m" "$base$m"
  size=$(get -I "$base$m" | tr -d '\r' | awk 'tolower($1)=="content-length:"{print $2}' | tail -1)
  if grep -q git-lfs "$tmp/m" 2>/dev/null; then bad "$m is a Git LFS pointer (turn on LFS in the host's project settings)"
  elif [ "${size:-0}" -lt 10000 ]; then bad "$m is only ${size:-0} bytes"
  else echo "ok    $m  $size bytes"; fi
done
for r in ${redirects[@]+"${redirects[@]}"}; do
  got=$(get -o /dev/null -w '%{http_code} %{redirect_url}' "$base${r%%=*}")
  case $got in 301*"${r#*=}"|308*"${r#*=}") echo "ok    ${r%%=*} -> $got";; *) bad "${r%%=*} -> $got (wanted a permanent redirect to ${r#*=})";; esac
done
if [ $www = 1 ]; then
  host=${base#https://}; got=$(get -o /dev/null -w '%{http_code} %{redirect_url}' "https://www.$host/")
  case $got in 301*|308*) echo "ok    www -> $got";; *) bad "www.$host -> $got";; esac
fi
code=$(get -o /dev/null -w '%{http_code}' "$base/this-page-does-not-exist-$RANDOM")
[ "$code" = 404 ] && echo "ok    unknown URLs return 404" || echo "note  unknown URLs return $code: a soft 404. Ship a 404.html and remove the catch-all rewrite."
[ $fail = 0 ] && echo "All checks passed." || echo "Some checks failed."
exit $fail
