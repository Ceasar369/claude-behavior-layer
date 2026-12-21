# line.sh — starts the real program of this name, or hands heavy work to line.py, which joins this Mac's line.
# Its folder is first on every session's PATH, so no hook changes a command and no approval widens.

here=${0%/*}
# The first program named $1 on PATH, past any folder holding this file: a fix copy's, or the project's.
real() {
  set -f
  IFS=:
  for at in $PATH; do
    [ -x "$at/$1" ] && [ ! -e "$at/line.sh" ] && printf %s "$at/$1" && break
  done
}
program=$(real "${0##*/}")
[ -n "$program" ] || { echo "${0##*/}: not found" >&2; exit 127; }
# Work already in the line takes no second turn: it would wait on itself.
[ -z "$TEST_LIMIT_HELD$TEST_LIMIT_KEPT$LINE_JOINED" ] || exec "$program" "$@"

walks='playwright|puppeteer|chromium'
typed= heavy=
case "$*" in
  *-test.py*|*--test*|*tsc*|*biome*|*static-check*|*[Pp]laywright*|*[Pp]uppeteer*|*[Cc]hromium*) heavy=1 ;;
esac
# A program piped in is kept in a file, so it is read here and still runs after.
if { [ $# = 0 ] || [ "$1" = - ]; } && [ ! -t 0 ]; then
  typed=$(mktemp) && cat >"$typed" && exec <"$typed"
  grep -qiE "$walks" "$typed" && heavy=1
elif [ -z "$heavy" ]; then
  for word; do
    case $word in -c|-e|-m|-p|--eval|--print) break ;; -*) continue ;; esac
    [ -f "$word" ] && { grep -qiE "$walks" "$word" && heavy=1; break; }
  done
fi
[ -z "$heavy" ] || exec "$(real python3)" "$here/line.py" "$typed" "$program" "$@"
[ -z "$typed" ] || rm -f "$typed"
exec "$program" "$@"
