"""Smoke test of the pinned MuJoCo (#15): a small flex model loads and steps deterministically.

See docs/design/2026-12-07-mujoco-pin-and-reproducibility.md. The maintainer chose D1 (#15, #50): the result is
checked bit for bit against one stored reference per architecture.
"""

import platform

import mujoco
import numpy as np
import pytest

from poise import mujoco_check

PINNED_VERSION = "4.0.1"

# SHA-256 of the final positions and velocities of the soft-sheet run, per architecture (MuJoCo 4.0.1).
# x86-64: Linux and Windows in CI; ARM64: macOS in CI (PR #47's runs).
REFERENCES = {
    "x86-64": "58e986f05e7f9ead08112a77028316472422d5bec933edbf6a575bd2665f01d1",
    "arm64": "9826079bdbf458b648f0fc41739e12afaad8c9e6e363e1ea529f1ed3b47b91dd",
}
_ARCHITECTURES = {"x86_64": "x86-64", "amd64": "x86-64", "arm64": "arm64", "aarch64": "arm64"}


def architecture() -> str | None:
    return _ARCHITECTURES.get(platform.machine().lower())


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


def test_matches_the_reference_of_this_architecture():
    arch = architecture()
    if arch is None:
        pytest.skip(f"no stored reference for architecture {platform.machine()!r}")
    assert mujoco_check.fingerprint(*mujoco_check.run()) == REFERENCES[arch]
