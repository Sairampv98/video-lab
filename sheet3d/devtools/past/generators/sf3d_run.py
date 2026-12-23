import sys,time,os; sys.path.insert(0,'/home/builder/gen/sf3d_repo'); os.chdir('/home/builder/gen/sf3d_repo')
import torch
from PIL import Image
from sf3d.system import SF3D
t=time.time(); m=SF3D.from_pretrained(sys.argv[1] if len(sys.argv)>1 else 'stabilityai/stable-fast-3d',config_name='config.yaml',weight_name='model.safetensors'); m.eval(); print('load',round(time.time()-t,1),flush=True)
for n in ('person','fox','spider'):
    for v in ('front','a45'):
        t=time.time()
        with torch.no_grad(): g,_=m.run_image([Image.open(f'/home/builder/gen/in/{n}_{v}.png')],bake_resolution=1024,remesh='none',vertex_count=-1)
        (g[0] if isinstance(g,list) else g).export(f'/home/builder/gen/out/sf3d_{n}_{v}.glb',include_normals=True); print(n,v,round(time.time()-t,1),'s',flush=True)
print('ALLDONE')
