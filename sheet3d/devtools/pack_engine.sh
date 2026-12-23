# pack_engine.sh [--write] : makes sculpta-src.tar.gz and sculpta-changes.patch from WORK/sculpta-src, and checks that the patch on a
# clean upstream copy gives the same files. Without --write the result stays in WORK/pack. Needs a clone of Sculpta at the commit
# in engine-patches/BASE_COMMITS.txt, in WORK/upstream/sculpta. A new source file: add its name to WORK/pack_extra.txt first.
set -eu
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"; E="$REPO/sheet3d"
UP="$S/upstream/sculpta"; P="$S/pack"; SRC="$S/sculpta-src"
[ -d "$UP/.git" ] || { echo "no clone of Sculpta in $UP"; exit 1; }
[ -z "$(git -C "$UP" status --porcelain)" ] || { echo "$UP is not clean"; exit 1; }
mkdir -p "$P"; tar tzf "$E/engine-source/sculpta-src.tar.gz" > "$P/list.txt"; [ ! -f "$S/pack_extra.txt" ] || cat "$S/pack_extra.txt" >> "$P/list.txt"
tar czf "$P/sculpta-src.tar.gz" -C "$SRC" -T "$P/list.txt"
G="git -c core.autocrlf=false -c core.safecrlf=false"; C="$P/check_$(date +%s)"; mkdir "$C"
$G -C "$UP" archive HEAD | tar x -C "$C"; (cd "$C" && git init -q . && $G add -A && $G -c user.name=pack -c user.email=pack@localhost commit -q -m base)
while read -r f; do mkdir -p "$C/$(dirname "${f#sculpta/}")"; cp "$SRC/$f" "$C/${f#sculpta/}"; done < "$P/list.txt"
(cd "$C" && $G add -A && $G diff --cached > "$P/sculpta-changes.patch" && $G reset -q --hard && $G apply --whitespace=nowarn "$P/sculpta-changes.patch")
bad=0; while read -r f; do cmp -s "$SRC/$f" "$C/${f#sculpta/}" || { echo "DIFFERENT $f"; bad=1; }; done < "$P/list.txt"
echo "files $(wc -l < "$P/list.txt"), changed $(grep -c '^diff --git' "$P/sculpta-changes.patch"), check $([ $bad = 0 ] && echo ok || echo FAILED)"; [ $bad = 0 ]
if [ "${1:-}" = --write ]; then cp "$P/sculpta-src.tar.gz" "$E/engine-source/"; cp "$P/sculpta-changes.patch" "$E/engine-patches/"; echo "written"; fi
