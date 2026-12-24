# score.py LOG...: one line per garment from measure.py's long output (old logs have no SCORE line)
import re, sys, numpy as np
for f in sys.argv[1:]:
    print(f.split('/')[-1][:-4])
    for l in open(f, encoding='utf8'):
        m = re.match(r'\s+(\w+)\s+in%=\[(.*?)\] deep=\[(.*?)\] poke%=\[(.*?)\] str=\[(.*?)\] worst=\[(.*?)\]', l)
        if m:
            v = [np.array(eval('[' + x + ']'), float) for x in m.groups()[1:]]
            print(f"   {m[1]:8s} inside {v[0].mean():5.1f} %  deepest {v[1].max():4.0f} mm  poke {v[2].mean():5.1f} %  stretch {v[3].mean():5.1f} %  worst {v[4].max():5.0f} %")
        elif 'outer skirt' in l: print('   layers  ', {k: round(float(np.mean(eval(x))), 1) for k, x in re.findall(r"'(\d-\d)': (\[.*?\])", l)})
