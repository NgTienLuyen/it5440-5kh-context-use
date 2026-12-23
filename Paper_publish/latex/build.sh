#!/usr/bin/env bash
# Build every paper version from the sources in this folder. Usage: bash build.sh [ieee|conference|springer|vi]
set -u
cd "$(dirname "$0")"
run() { # folder, engine, file
  ( cd "$1" && "$2" -interaction=nonstopmode "$3" >/dev/null; bibtex "$3" >/dev/null
    "$2" -interaction=nonstopmode "$3" >/dev/null; "$2" -interaction=nonstopmode "$3" >/dev/null
    if grep -qE '^!|Citation .* undefined|Reference .* undefined' "$3.log"; then echo "PROBLEM $1/$3 (see $3.log)"; else echo "ok $1/$3: $(grep -oE '\([0-9]+ pages' "$3.log" | tail -1 | tr -d '(')"; fi )
}
w=${1:-all}
[ "$w" = all ] || [ "$w" = ieee ]       && run . pdflatex main
[ "$w" = all ] || [ "$w" = springer ]   && run springer pdflatex main
[ "$w" = all ] || [ "$w" = vi ]         && run vi xelatex paper_khung_vi
if [ "$w" = all ] || [ "$w" = conference ]; then   # main text and appendix read each other's labels, so both .aux files come first
  ( cd conference && for f in main_conf appendix_online; do pdflatex -interaction=nonstopmode $f >/dev/null; done )
  run conference pdflatex main_conf;      run conference pdflatex appendix_online
  run conference pdflatex main_conf_anon; run conference pdflatex appendix_online_anon
fi
exit 0
