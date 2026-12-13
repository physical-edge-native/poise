"""Print the MuJoCo version, the platform and the fingerprint of the soft-sheet run (#15).

CI runs this on Linux, macOS and Windows, so the logs show whether the result is the same on each.
Usage: uv run python scripts/mujoco_fingerprint.py
"""

import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mujoco  # noqa: E402

from poise import leg_measure, leg_stand, mujoco_check  # noqa: E402

qpos, qvel = mujoco_check.run()
print(f"mujoco {mujoco.__version__}  {platform.system()} {platform.machine()}")
print(f"soft sheet fingerprint {mujoco_check.fingerprint(qpos, qvel)}")
print(f"soft sheet lowest vertex z {qpos.reshape(-1, 3)[:, 2].min()!r}")
leg = leg_measure.run(leg_stand.Foot(1e6), leg_measure.Motion("drop", 0.01), 0.0005, duration=0.1)
print(f"leg stand fingerprint {leg.fingerprint}")
