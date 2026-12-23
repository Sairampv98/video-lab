
# TRELLIS.2 reads DINOv3's tokens before its last learned norm, then normalises them without learned numbers.
# The ONNX copy gives them after that norm (LN(h)*w+b, eps 1e-5), so the same tokens are (out-b)/w.
import onnx, onnxruntime as ort, numpy as np, torch
from onnx import numpy_helper
from PIL import Image
D='/content/g/d3/onnx/'
class Dino3:
    image_size=512
    def __init__(s):
        g=onnx.load(D+'model.onnx',load_external_data=False).graph
        names=[i.name for i in g.initializer]; nw=[n for n in names if n.endswith('norm.weight') and 'layer.' not in n]; nb=[n for n in names if n.endswith('norm.bias') and 'layer.' not in n]
        s.info=(nw,nb,[(i.name,[d.dim_param or d.dim_value for d in i.type.tensor_type.shape.dim]) for i in g.input],[(o.name,[d.dim_param or d.dim_value for d in o.type.tensor_type.shape.dim]) for o in g.output],[ (n.op_type,list(n.input),[(a.name,a.f if a.type==1 else a.i) for a in n.attribute]) for n in g.node if any(x in nw+nb for x in n.input)])
        t={i.name:i for i in g.initializer}
        from onnx.external_data_helper import load_external_data_for_tensor as L
        def get(n):
            i=t[n]
            if i.data_location==1: L(i,D)
            return numpy_helper.to_array(i).copy()
        s.w,s.b=(torch.from_numpy(get(x[0])).float() for x in (nw,nb))
        s.s=ort.InferenceSession(D+'model.onnx',providers=['CPUExecutionProvider'])
    def to(s,d): return s
    cuda=cpu=lambda s,*a: s
    def raw(s,ims):
        x=np.stack([np.asarray(i.convert('RGB').resize((s.image_size,)*2,Image.LANCZOS),np.float32)/255 for i in ims])
        x=((x-[0.485,0.456,0.406])/[0.229,0.224,0.225]).astype(np.float32).transpose(0,3,1,2)
        return torch.from_numpy(s.s.run(['last_hidden_state'],{'pixel_values':x})[0])
    def __call__(s,ims):
        return ((s.raw(ims)-s.b)/s.w)
