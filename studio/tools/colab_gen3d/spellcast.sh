#!/bin/bash
# Spellcast3D's 3D stage on Colab without its web page: bash spellcast.sh code | install | views
# (https://github.com/IgorAherne/Spellcast3d, AGPL-3.0, run as it is, nothing of it copied into video-lab; its Pixal3D fork is MIT)
# code: the repository at the commit that was read. install: its own installer, only the part `pixal3d` (Python packages 8 GB, weights 27 GB and 14 GB of
# half-size copies). views: the weights for several pictures (22 GB and 14 GB of copies). Needs 50 GB free. `views` deletes the weights for one
# picture first, so run it last.
set -e; cd /content; S=/content/src/spellcast3d; PIN=5b2e910ff7e156f197f090cb89dedd72bf4eb933; export SPELLCAST_NO_PAUSE=1 PATH=$PATH:/root/.local/bin
case $1 in
code) [ -d $S ] || git clone -q https://github.com/IgorAherne/Spellcast3d.git $S; git -C $S checkout -q $PIN; (cd $S && . tools/environment.sh && "$PY" -V); echo "code: ready";;
install) cd $S; . tools/environment.sh; "$PY" code/install.py --only pixal3d --yes; df -h /content | tail -1; echo "install: ready";;
views) cd $S; H=models/pixal3d/hub/models--TencentARC--Pixal3D      # the weights for one picture go first: both do not fit on Colab's disk beside the other models
  for f in $(find $H/snapshots -name '*flow*' -name '*.safetensors' ! -name '*_mv*'); do rm -f "$(readlink -f $f)" "$f"; done
  V=code/venvs/pixal3d/bin/python; H=models/pixal3d/hub; REV=$(cat $H/models--TencentARC--Pixal3D/refs/main)
  FILES=$(cd code && ../$V -c "from spellcast.install import models; print(*models.PIXAL3D_MULTI_VIEW_FILES)")
  HF_HOME=$S/models/pixal3d $V code/spellcast/launchers/mv_download.py --cache-dir $S/$H --revision $REV $FILES
  (cd code/pixal3d && HF_HOME=$S/models/pixal3d ../venvs/pixal3d/bin/python -m pixal3d.staged.weights $S/$H/models--TencentARC--Pixal3D/snapshots/$REV) || true      # ends with 1: it also looks for the weights deleted above, so count the files instead
  n=$(find $H/models--TencentARC--Pixal3D/snapshots/$REV -name '*_mv*.safetensors' | wc -l); [ $n -ge 4 ] || { echo "views: only $n of 4 weights"; exit 1; }; df -h /content | tail -1; echo "views: ready";;
esac
