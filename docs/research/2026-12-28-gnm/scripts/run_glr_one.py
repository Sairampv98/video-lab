"""one inference per picture: the ROI comes from the small model's points (saved by run_glr.py), refinement 0"""
import sys, json, time, resource, numpy as np
from PIL import Image
from gnm.prediction.predictors import landmarks
M, SET, which, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(',')
t = time.time(); m = landmarks.LandmarkModel.from_custom_dir(f'{M}/glr_head_{which}'); load = time.time() - t
out = []
for n in names:
    img = np.asarray(Image.open(f'{SET}/{n}.png').convert('RGB')); gt = np.load(f'{SET}/{n}.npz')
    roi = m.roi_from_points(np.load(f'{SET}/../res/glr_small_{n}.npy'))
    t = time.time(); p = m.predict_from_image(img, roi=roi, refinement_steps=0); dt = time.time() - t
    xy = np.asarray(p.image_coordinates)[0]; sg = np.asarray(p.sigmas)[0, :, 0]
    err = np.linalg.norm(xy[:663] - gt['xy'][:663], axis=1)
    out.append(dict(name=n, s=round(dt, 2), err_mean=float(err.mean()), err_med=float(np.median(err)), sigma_mean=float(sg[:663].mean())))
    np.save(f'{SET}/../res/glr1_{which}_{n}.npy', xy); print(out[-1], flush=True)
json.dump(dict(model=which, load_s=load, peak_rss_MB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, per_picture=out),
          open(f'{SET}/../res/glr1_{which}.json', 'w'), indent=1)
print('done', which, round(load, 1), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
