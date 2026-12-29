import sys, json, time, resource, numpy as np
from PIL import Image
from gnm.prediction.predictors import landmarks
M, SET, which = sys.argv[1], sys.argv[2], sys.argv[3]
t = time.time(); m = landmarks.LandmarkModel.from_custom_dir(f'{M}/glr_head_{which}'); load = time.time() - t
rss_load = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
recs = json.load(open(f'{SET}/set.json')); out = []
for r in recs:
    img = np.asarray(Image.open(f'{SET}/{r["name"]}.png').convert('RGB'))
    gt = np.load(f'{SET}/{r["name"]}.npz')
    t = time.time(); p = m.predict_from_image(img); dt = time.time() - t
    xy = np.asarray(p.image_coordinates)[0]; sg = np.asarray(p.sigmas)[0, :, 0]
    err = np.linalg.norm(xy[:663] - gt['xy'][:663], axis=1)
    out.append(dict(name=r['name'], yaw=r['yaw'], expr=r['expr'], s=round(dt, 2), err_mean=float(err.mean()), err_med=float(np.median(err)),
                    err_vis=float(err[gt['visible'][:663]].mean()), sigma_mean=float(sg[:663].mean())))
    np.save(f'{SET}/../res/glr_{which}_{r["name"]}.npy', xy)
    print(out[-1], flush=True)
res = dict(model=which, load_s=load, rss_after_load_MB=rss_load, peak_rss_MB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, per_picture=out)
json.dump(res, open(f'{SET}/../res/glr_{which}.json', 'w'), indent=1)
for y in (0, 30, 60):
    a = [o for o in out if o['yaw'] == y]
    print(which, 'yaw', y, 'err px', round(np.mean([o['err_mean'] for o in a]), 2), 'sigma', round(np.mean([o['sigma_mean'] for o in a]), 2), 's', round(np.mean([o['s'] for o in a]), 2))
print('load', round(load, 1), 's  peak MB', round(res['peak_rss_MB']))
