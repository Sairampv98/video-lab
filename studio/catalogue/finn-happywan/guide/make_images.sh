#!/usr/bin/env bash
# Remake this guide's pictures: prompt cards drawn from the prompt file itself (nothing was generated).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/finn-happywan/guide
$PY -I tools/guide/term.py $C/raw/prompt_b1.txt $C/img/prompt_b1.png "Wan 2.2 prompt - clip E2-B1" --mark "^Horizontal=>Frame and look in one line" --mark "^Shot 1=>One camera move - one action" --mark "^Constraints=>No text - numbers - logos"
$PY -I tools/guide/term.py $C/raw/prompt_b3.txt $C/img/prompt_b3.png "Wan 2.2 prompt - clip E2-B3" --mark "^Shot 1=>The payoff - straight to one hook"
$PY -I tools/guide/build_guide.py catalogue/finn-happywan
