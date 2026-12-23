# mk.sh : builds sculpta (from WORK/sculpta-src) and sheet3d (from this repo) into WORK/newbin, on Linux or in Git Bash on Windows.
# SHEET3D_WORK: work folder. SHEET3D_RUST: folder with rustup/ and cargo/ (without it, the cargo on PATH).
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
CARGO=cargo; R="${SHEET3D_RUST:-}"; [ -n "$R" ] || [ $OS = linux ] || R=D:/video-studio-out/tools/rust; [ -z "$R" ] || R="$(up "$R")"
if [ -n "$R" ] && [ -x "$R/cargo/bin/cargo$EXE" ]; then CARGO="$R/cargo/bin/cargo$EXE"; export RUSTUP_HOME="$(native "$R/rustup")" CARGO_HOME="$(native "$R/cargo")"; fi
command -v "$CARGO" >/dev/null || { echo "no cargo: install Rust (https://rustup.rs)"; exit 1; }
mkdir -p "$S/newbin"
[ -d "$S/sculpta-src" ] || { mkdir -p "$S/sculpta-src" && tar xzf "$REPO/sheet3d/engine-source/sculpta-src.tar.gz" -C "$S/sculpta-src"; }
(cd "$S/sculpta-src/sculpta" && CARGO_TARGET_DIR="$(native "$S/target-sculpta")" "$CARGO" build --release --locked -j 6 -p sculpta-cli > "$S/build_sculpta.log" 2>&1) & A=$!
(cd "$REPO/sheet3d" && CARGO_TARGET_DIR="$(native "$S/target-sheet3d")" "$CARGO" build --release --locked -j 6 > "$S/build_sheet3d.log" 2>&1) & B=$!
wait $A; a=$?; wait $B; b=$?; echo "sculpta rc=$a"; echo "sheet3d rc=$b"
grep -E "^(error|warning)" -A6 "$S/build_sculpta.log" "$S/build_sheet3d.log" | cut -c1-220 | head -50
[ $a = 0 ] && [ $b = 0 ] || { echo "build failed: newbin is unchanged"; exit 1; }
cp -n "$REPO"/sheet3d/bin/$OS/* "$S/newbin/" 2>/dev/null; cp "$S/target-sculpta/release/sculpta$EXE" "$S/target-sheet3d/release/sheet3d$EXE" "$S/newbin/"
