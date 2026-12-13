"""Measure the one-leg stand with the rigid and the soft feet (docs/design/2026-12-09-soft-foot-leg-stand.md, #48).

For each foot (and contact) the time step is the largest of 2, 1, 0.5 and 0.25 ms for which every motion is valid at
that step and at half of it, and halving it changes the peaks by at most 2 % and the resting force by at most 0.5 %.
Usage: uv run python scripts/measure_leg_stand.py [--jobs N] > results.txt   (slow: tens of CPU minutes)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse  # noqa: E402
import json  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402

from poise import leg_measure as M  # noqa: E402
from poise import leg_stand as L  # noqa: E402

CANDIDATES = (0.002, 0.001, 0.0005, 0.00025)
FEET = [L.Foot(contact="erg"), L.Foot(contact="stiff"), L.Foot(3e5), L.Foot(1e6), L.Foot(3e6)]
FINE_MESH = (L.Foot(1e6, count=7), M.Motion("drop", 0.010))


def measure_foot(foot: L.Foot) -> dict:
    cache = {}

    def get(motion, dt):
        key = (motion, dt)
        if key not in cache:
            cache[key] = M.run(foot, motion, dt)
        return cache[key]

    report = {"foot": foot.name, "chosen_dt": None, "per_dt": {}}
    for dt in CANDIDATES:
        rows, all_ok = [], True
        for motion in M.MOTIONS:
            a, h = get(motion, dt), get(motion, dt / 2)
            ok_step, worst = M.step_check(a, h)
            ok = ok_step and a.valid and h.valid
            all_ok = all_ok and ok
            rows.append({"motion": motion.name, "ok": ok, "step_change": worst, "valid": a.valid and h.valid,
                         **{k: v for k, v in vars(a).items() if k != "extra"}})
        report["per_dt"][dt] = rows
        if all_ok:
            report["chosen_dt"] = dt
            break
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.jobs) as ex:
        reports = list(ex.map(measure_foot, FEET))
    dt = next(r["chosen_dt"] for r in reports if r["foot"] == "soft 1 MPa") or CANDIDATES[-1]
    fine = M.run(*FINE_MESH, dt)
    print(json.dumps({"feet": reports, "fine_mesh": {"dt": dt, **vars(fine)}}, indent=1, default=str))


if __name__ == "__main__":
    main()
