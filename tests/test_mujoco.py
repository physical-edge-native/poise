"""Smoke test of the pinned MuJoCo (#15): a small flex model loads and steps deterministically.

See docs/design/2026-12-07-mujoco-pin-and-reproducibility.md. Only "the same result twice on the same
machine" is required here. Whether results must also agree across platforms is the maintainer's decision.
"""

import mujoco
import numpy as np

from poise import mujoco_check

PINNED_VERSION = "4.0.1"


def test_pinned_version():
    assert mujoco.__version__ == PINNED_VERSION


def test_model_loads():
    m = mujoco.MjModel.from_xml_path(str(mujoco_check.MODEL))
    assert m.nflex == 1
    assert m.nflexvert == 25
    assert m.nbody == 1 + 23  # world and the 23 free vertices (2 are pinned to the world)
    assert m.opt.disableflags & mujoco.mjtDisableBit.mjDSBL_CONTACT


def test_same_result_twice():
    a = mujoco_check.run()
    b = mujoco_check.run()
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert mujoco_check.fingerprint(*a) == mujoco_check.fingerprint(*b)


def test_sheet_hangs_and_stays_finite():
    qpos, qvel = mujoco_check.run()
    assert np.isfinite(qpos).all() and np.isfinite(qvel).all()
    z = qpos.reshape(-1, 3)[:, 2]
    assert -0.15 < z.min() < -0.01  # it hangs below the pinned corners but is held by the elasticity
