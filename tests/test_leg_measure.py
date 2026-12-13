"""Tests of the leg-stand motions and checks (docs/design/2026-12-09-soft-foot-leg-stand.md, #48)."""

import platform

import numpy as np
import pytest

from poise import leg_measure as M
from poise import leg_stand as L

# SHA-256 of qpos and qvel after 0.1 s of the 10 mm drop, soft 1 MPa foot, 0.5 ms (MuJoCo 4.0.1), per platform
# (D1, #15). Unlike the smoke test's sheet, this model differs between Linux and Windows on x86-64, so the key is the
# operating system and the architecture. Values from CI (scripts/mujoco_fingerprint.py prints them).
REFERENCES = {
    "Linux-x86-64": "228302cd12df8388343e0750bca5b9061839ea6f5c8386153bdaf0cce9cf27c8",
    "Windows-x86-64": "9290aeedf21aa9f980b0c983c6696ade988207e7455b92d403fb61c43945f59b",
    "Darwin-arm64": "e8b215f49572e3c9c55e138458d48b5548c9d726184a2cccaf10abb26c1eebb9",
}
_ARCH = {"x86_64": "x86-64", "amd64": "x86-64", "arm64": "arm64", "aarch64": "arm64"}


def platform_key() -> str:
    return f"{platform.system()}-{_ARCH.get(platform.machine().lower(), platform.machine())}"


def test_ik_inverts_fk():
    for flex, knee in [(0.6, -1.2), (0.2, -0.5), (0.9, -2.0)]:
        x, z = M.leg_fk(flex, knee)
        assert np.allclose(M.leg_ik(x, z), (flex, knee), atol=1e-12)


def test_step_check_limits():
    a = M.Result(peak_force=100.0, peak_acc=10.0, peak_knee_torque=1.0, rest_force=3.0)
    assert M.step_check(a, M.Result(peak_force=101.0, peak_acc=10.0, peak_knee_torque=1.0, rest_force=3.0))[0]
    assert not M.step_check(a, M.Result(peak_force=97.0, peak_acc=10.0, peak_knee_torque=1.0, rest_force=3.0))[0]
    assert not M.step_check(a, M.Result(peak_force=100.0, peak_acc=10.0, peak_knee_torque=1.0, rest_force=3.03))[0]


def test_validity_rule():
    soft = dict(peak_force=1.0, min_element_volume=0.5, penetration=0.0005)
    assert M.Result(**soft).valid
    assert not M.Result(**{**soft, "penetration": 0.0011}).valid
    assert not M.Result(**{**soft, "min_element_volume": 0.09}).valid
    assert M.Result(peak_force=1.0, penetration=0.005).valid  # rigid foot: penetration is reported, not a condition


def test_soft_foot_run_is_deterministic():
    a = M.run(L.Foot(1e6), M.Motion("drop", 0.01), 0.0005, duration=0.1)
    b = M.run(L.Foot(1e6), M.Motion("drop", 0.01), 0.0005, duration=0.1)
    assert a.fingerprint == b.fingerprint
    key = platform_key()
    if key not in REFERENCES:
        pytest.skip(f"no stored reference for platform {key!r}")
    assert a.fingerprint == REFERENCES[key]
