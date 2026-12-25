"""Six and eight legs walk like insects and spiders: the order in which the legs step, for rig_clips.py.

rig_clips.py walks four legs or more alike, in diagonal pairs (left and right against each other, front and back against
each other). That suits four legs; six and eight need sets that keep the body on enough feet:

  * six legs (an insect): two sets of three, the tripod gait. Left 1, right 2 and left 3 step together, then right 1,
    left 2 and right 3;
  * eight legs (a spider): two sets of four, the same way round: left 1, right 2, left 3, right 4, then the others.

Legs are counted from the front on each side (the character faces +X). All of them bend their knees the same way;
four legs keep rig_clips' front legs that bend like elbows. With rig_clips' share of the cycle a foot
stands (more than half), one whole set is always on the ground: three feet or more for six legs, four or more for eight.
Bodies with fewer than six legs are left exactly as they were.

It also reads sheet3d's names for many legs, leg<k>_<bone>_<side> (leg1_1_l, leg1_2_l .. leg3_4_r; side l, r or c for
a leg in the middle), which rig_clips.py's own names (leg_1_l, fleg_1_l) do not cover.
"""
import re

LEG = re.compile(r'leg(\d+)_(\d+)_([lrc])')


def chain_key(name):
    """(rig_clips' chain key, the bone's number) for one of sheet3d's many-leg bones, else None. The key's side has three
    letters, so rig_clips tells front from back by where the leg is and checks that it reaches the floor."""
    m = LEG.fullmatch(name)
    return (('leg', f'n{m[1]}{m[3]}'), int(m[2])) if m else None


def set_phases(rig, legs):
    """give each leg of a body with six legs or more its 'phase', the part of the cycle (0 or 0.5) at which it steps"""
    if len(legs) < 6:
        return
    for side in ('l', 'r', 'c'):
        row = sorted((l for l in legs if l['side'] == side), key=lambda l: -rig.pos(l['chain'][0])[0])     # front first
        for i, leg in enumerate(row):
            leg['phase'] = 0.5 * ((i + (side == 'r')) % 2)
            leg['front'] = False        # all knees bend one way: rig_clips bends a front leg like an elbow, which also
                                        # lifts its foot later than the others and breaks up the set


def phase(leg, before, whole):
    """the leg's phase in rig_clips' units (whole = 1 for a part of the cycle, 2 pi for radians); before, when it has none"""
    return whole * leg['phase'] if 'phase' in leg else before
