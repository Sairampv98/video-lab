# Run: NatronRenderer -t dump_params.py   Prints the script names of the parameters of the nodes the comp uses.
import NatronEngine
app = app1
for pid in ['fr.inria.openfx.ReadPNG', 'fr.inria.openfx.WritePNG', 'net.sf.openfx.MergePlugin', 'net.sf.openfx.GradePlugin',
            'net.sf.cimg.CImgBloom', 'net.sf.openfx.Radial', 'net.sf.openfx.SeGrain', 'net.sf.openfx.LensDistortion']:
    n = app.createNode(pid)
    print('NODE', pid, n.getScriptName(), 'inputs', [n.getInputLabel(i) for i in range(n.getMaxInputCount())])
    print('  PARAMS', ' '.join(p.getScriptName() for p in n.getParams() if p.getScriptName() and not p.getScriptName().startswith('_'))[:900])
quit()
