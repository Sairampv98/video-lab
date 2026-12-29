"""GNM's own single-image fitting pipeline (as in its examples/fit_gnm_to_image.py), models from local folders, on made-up heads"""
import sys, json, time, resource, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from gnm.prediction import gnm_loader
from gnm.prediction.fitter import collection as collection_module, first_order_fitter, forward, parameters as parameters_module, sample_data_loader
from gnm.prediction.fitter.losses import face_losses
from gnm.prediction.fitter.processors import box as box_processor, gmr as gmr_processor, intrinsics, landmark_weights, landmarks as landmarks_processor, pipeline as pipeline_module, pnp_initializer
from gnm.prediction.fitter.scenarios import collection_builder, presets, scenario
from gnm.prediction.fitter.visualization import gnm_mesh
from gnm.prediction.predictors import gmr, landmarks
from gnm.prediction.predictors.detectors import iterative_detector
from gnm.shape import gnm_jax, gnm_numpy
from PIL import Image
M, SET, names, OUT = sys.argv[2], sys.argv[3], sys.argv[4].split(','), sys.argv[5]
t0 = time.time()
lm = landmarks.LandmarkModel.from_custom_dir(f'{M}/glr_head_small')
gm = gmr.GMRModel.from_custom_dir(f'{M}/gmr_head', signature='inference_with_camera_to_image')
gnm_np = gnm_numpy.GNM.from_custom_file(f'{M}/gnm_head.npz'); gnm_loader._maybe_register_fitter_vertex_groups(gnm_np)
gnm_jnp = gnm_jax.GNM.from_gnm(gnm_np); load = time.time() - t0
H = G.Shape(f'{M}/gnm_head.npz'); face = H.groups['hockey_mask'] > .5
def align(a, b):
    ca, cb = a.mean(0), b.mean(0); A, B = a - ca, b - cb
    U, S, Vt = np.linalg.svd(A.T @ B); d = np.sign(np.linalg.det(U @ Vt)); D = np.diag([1, 1, d]); R = U @ D @ Vt; s = (S * np.diag(D)).sum() / (A ** 2).sum()
    return float(1000 * np.linalg.norm(s * A @ R + cb - b, axis=1).mean())
val = lambda p: np.asarray(getattr(p, 'value', p))
out = []
for n in names:
    sample = sample_data_loader.load_sample(f'{SET}/{n}.png'); gt = np.load(f'{SET}/{n}.npz')
    builder = collection_builder.CollectionBuilder.from_scenario(scenario.Scenario.SINGLE_PERSON_IMAGE, gnm_np=gnm_np, image_processor=sample.image_processor)
    fitter = first_order_fitter.FirstOrderFitter(stages=presets.single_image_preset(),
        forward_fn=lambda parameters, collection: forward.landmark_fitting_forward(gnm_jnp=gnm_jnp, parameters=parameters, collection=collection),
        losses=face_losses.build_face_loss(gnm_np=gnm_np), verbose=False)
    pipe = pipeline_module.ProcessorPipeline(processors=(builder.processors[0], box_processor.IndependentImageBoxProcessor(detector=iterative_detector.IterativeDetector(model=lm)),
        landmarks_processor.DenseLandmarksProcessor(model=lm, refinement_steps=0), *builder.processors[1:], landmark_weights.OutOfFrameWeightsProcessor(),
        intrinsics.IntrinsicsFromImageSizeProcessor(focal_scale=float(sys.argv[6]) if len(sys.argv) > 6 else 1.0), gmr_processor.GMRProcessor(model=gm, gnm_np=gnm_np), pnp_initializer.GNMPnPInitializer(gnm_np=gnm_np), fitter))
    t = time.time(); obs, fit = pipe.process(collection_module.Collection(), parameters_module.FittingParameters()); dt = time.time() - t
    idn = val(fit.gnm.identity).reshape(-1)[:253]; ex = val(fit.gnm.expression).reshape(-1)[:383]
    g_gmr = np.load(f'{SET}/../res/gmr_{n}.npz')
    rec = dict(name=n, s=round(dt, 1), fit_full_mm=align(H.verts(idn, ex)[face], gt['verts'][face]), gmr_full_mm=align(H.verts(g_gmr['identity'], g_gmr['expression'])[face], gt['verts'][face]),
               fit_identity_mm=align(H.verts(idn)[face], H.verts(gt['identity'])[face]), fit_expression_mm=float(1000 * np.linalg.norm((np.tensordot(ex - gt['expression'], H.E, 1))[face], axis=1).mean()))
    out.append(rec); print(rec, flush=True)
    np.savez(f'{SET}/../res/fit_{n}.npz', identity=idn, expression=ex)
    try:
        vis = gnm_mesh.GNMMeshVisualizer(gnm_np=gnm_np); t = time.time()
        try: im = np.asarray(vis.visualize(obs, fit)[0, 0, 0])
        finally: vis.close()
        Image.fromarray(im.astype(np.uint8)).save(f'{OUT}/fit_overlay_{n}.png'); rec['overlay_s'] = round(time.time() - t, 1)
    except Exception as e:
        rec['overlay_error'] = repr(e)[:300]; print('overlay failed', rec['overlay_error'])
json.dump(dict(load_s=load, peak_rss_MB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, per_picture=out), open(f'{SET}/../res/fit_' + (sys.argv[6] if len(sys.argv) > 6 else '1') + '.json', 'w'), indent=1)
print('load', round(load, 1), 'peak MB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024))
