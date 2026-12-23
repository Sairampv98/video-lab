# cl.sh TAG : close-ups of cuff, hands, tail, armpits -> ab/close_TAG.png
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"; PY="${PYTHON:-}"; [ -n "$PY" ] || { [ $OS = windows ] && PY="$REPO/.venv/Scripts/python.exe" || PY="${VL_ROOT:-$HOME/video-lab-linux}/venvs/main/bin/python"; }; cd "$REPO/studio"; B=$S/ab/$1; rm -f $S/ab/c_*.png
v() { node tools/model_views.mjs "$(native $B/$2/model.glb)" --out "$(native $S/ab/c_$1.png)" --hand ${3:+--centre $3} 2>&1 | grep -iE "error" | head -2; }
v 1 person & v 2 bhasuraka & v 3 sample & wait; v 4 walker & v 5 bhasuraka 0,0.62,0 & v 6 person 0,1.18,0.2 & wait
"$PY" -I -c "
from PIL import Image; import sys; from pathlib import Path
r=Path(sys.argv[1]); f=sorted(r.glob('c_?.png'))
s=Image.new('RGB',(2000,1500))
for i,p in enumerate(f): m=Image.open(p).convert('RGB').resize((1000,500)); s.paste(m,((i%2)*1000,(i//2)*500))
s.save(r/('close_'+sys.argv[2]+'.png'))
b=Image.new('RGB',(1600,800)); m=Image.open(r/sys.argv[2]/'bhasuraka/body.png').convert('RGB'); n=Image.open(r/sys.argv[2]/'person/body.png').convert('RGB'); print(m.size)
b.paste(m.resize((1600,800)).crop((0,0,1200,800)).resize((800,533)),(0,0)); b.paste(n.resize((1600,800)).crop((0,0,1200,800)).resize((800,533)),(800,0)); b.save(r/('body_'+sys.argv[2]+'.png'))" "$(native $S/ab)" $1
