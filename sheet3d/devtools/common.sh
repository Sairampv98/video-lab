# common.sh : folders for the scripts here, on Linux and in Git Bash on Windows. Sourced, not run.
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; REPO="$(cd "$D/../.." && pwd)"
if command -v cygpath >/dev/null 2>&1; then OS=windows; EXE=.exe; up() { cygpath -u "$1"; }; native() { cygpath -w "$1"; }; else OS=linux; EXE=; up() { echo "$1"; }; native() { echo "$1"; }; fi
S="$(up "${SHEET3D_WORK:-$REPO/dl/sheet3d_tests/tools}")"; mkdir -p "$S"
