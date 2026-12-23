import sys,time; sys.path.insert(0,'/home/builder/gen/TripoSR')
import numpy as np, torch
from PIL import Image
from tsr.system import TSR
t=time.time(); m=TSR.from_pretrained('stabilityai/TripoSR',config_name='config.yaml',weight_name='model.ckpt'); m.renderer.set_chunk_size(8192); print('load',round(time.time()-t,1),flush=True)
for n in ('person','fox','spider'):
    for v in ('front','a45'):
        a=np.asarray(Image.open(f'/home/builder/gen/in/{n}_{v}.png').resize((512,512),Image.LANCZOS)).astype(np.float32)/255
        im=Image.fromarray(((a[...,:3]*a[...,3:]+0.5*(1-a[...,3:]))*255).astype(np.uint8))
        t=time.time()
        with torch.no_grad(): sc=m([im],device='cpu'); t1=time.time(); me=m.extract_mesh(sc,True,resolution=256)[0]
        me.export(f'/home/builder/gen/out/triposr_{n}_{v}.glb'); print(n,v,'infer',round(t1-t,1),'mesh',round(time.time()-t1,1),len(me.vertices),flush=True)
print('ALLDONE')
