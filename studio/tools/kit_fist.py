"""The film fist on astra's kit hands (batch 80).

rig_clips.py closes a hand by turning each finger joint a number of degrees about its own curl axis (its table FIST). That table
was made for the hands sheet3d builds. On the kit hands of hand_mesh.py (batch 73) it leaves the fist loose: the fingertips stop
short of the palm and the thumb stays out to the side. The kit hand brings its own fist: frame 0 of astra's rock-paper-scissors
movement, which hand_mesh.py writes into the model as the clip fingers_rps. That fist closes, with the thumb over the fingers.

So, for a model whose hands hand_mesh.py made (its extras have "hand_mesh"), the fist of rig_clips' clips and of the pictures of
hand_views.py is that frame: each finger joint gets the rotation the kit's fist gives it. A model without the kit hand has no
fingers_rps clip, read() finds nothing, and its clips stay byte for byte as they were.

    read(rig, doc, binc)     keeps the kit's fist on the rig: {finger joint node: its rotation in the fist}; {} without a kit hand
    close(rig, finger, chain, add)   puts one finger's chain into that fist with rig_clips' add(); False when the rig has no kit fist for it
"""
import numpy as np

CLIP = 'fingers_rps'        # astra's rock-paper-scissors as hand_mesh.py names it; its frame 0 is the fist with the thumb across
FRAME = 0
# astra's fist leaves the fingertips 1 to 2 cm off the palm on our people; this much more curl (degrees, joints 1, 2, 3, about
# rig_clips' own curl axes) brings them onto it, measured on woman, walker, doctor and police (tests/test_kit_fist.py)
MORE = (10, 30, 20)


def read(rig, doc, binc):
    """the kit's fist, {node: quaternion (x, y, z, w)} of every finger joint the clip turns, kept on the rig as rig.kit_fist"""
    import rig_clips as rc
    fist = {}
    if 'hand_mesh' in (doc.get('extras') or {}):
        for an in doc.get('animations', []):
            if an.get('name') != CLIP:
                continue
            for ch in an['channels']:
                if ch['target'].get('path') == 'rotation':
                    q = np.asarray(rc.accessor(doc, binc, an['samplers'][ch['sampler']]['output'])[FRAME], float)
                    fist[int(ch['target']['node'])] = q / np.linalg.norm(q)
    rig.kit_fist = fist
    return fist


def delta(rig, j):
    """the turn from joint j's rest to its rotation in the kit's fist, as rig_clips adds it (rest x delta)"""
    import rig_clips as rc
    r0 = np.asarray(rig.rest_rot(j), float)
    inv = np.array([-r0[0], -r0[1], -r0[2], r0[3]]) / float(r0 @ r0)
    return rc.q_mul(inv, rig.kit_fist[j])


def turns(rig, finger, chain):
    """[(joint, turn from its rest)] of one finger in the kit's fist: astra's, and MORE for the four fingers; [] without a kit fist"""
    import rig_clips as rc
    fist = getattr(rig, 'kit_fist', None) or {}
    if not chain or any(j not in fist for j, _ in chain):
        return []
    out = []
    for k, (j, ax) in enumerate(chain):
        d = delta(rig, j)
        if finger != 'thumb':
            d = rc.q_mul(d, rc.q_axis(ax, MORE[min(k, 2)]))
        out.append((j, d))
    return out


def close(rig, finger, chain, add):
    """one finger ([(joint, axis), ...] of rig_clips.find_hands) into the kit's fist with rig_clips' add(); False without one"""
    t = turns(rig, finger, chain)
    for j, d in t:
        add(j, d)
    return bool(t)
