"""Tests of the one-leg stand (docs/design/2026-12-09-soft-foot-leg-stand.md, #48). Rigid foot only so far."""

import mujoco
import numpy as np

from poise import leg_stand as L


def test_masses_copied_from_erg():
    assert abs(L.ROBOT_MASS - 1.32002) < 1e-9
    assert abs(L.MOVING_MASS - L.ROBOT_MASS / 4) < 1e-12
    assert L.CARRIAGE_MASS > 0


def _settle(foot, dt, seconds, drop):
    m, d = L.build(foot, dt, drop=drop)
    peak = 0.0
    for _ in range(int(round(seconds / dt))):
        mujoco.mj_step(m, d)
        peak = max(peak, L.contact_normal_force(m, d))
    return m, d, peak


def test_rigid_foot_carries_the_weight():
    """Resting contact force equals the carried weight within 0.5 % (record, section Checks)."""
    m, d, _ = _settle(L.Foot(None), 0.002, 1.0, drop=0.01)
    weight = L.MOVING_MASS * float(-m.opt.gravity[2])
    assert abs(L.contact_normal_force(m, d) - weight) / weight < 0.005
    assert np.isfinite(d.qpos).all()


def test_rigid_foot_same_result_twice():
    a = _settle(L.Foot(None), 0.002, 0.3, drop=0.01)
    b = _settle(L.Foot(None), 0.002, 0.3, drop=0.01)
    assert np.array_equal(a[1].qpos, b[1].qpos) and a[2] == b[2]


def test_soft_foot_keeps_the_moving_mass():
    """MuJoCo drops the mass of flex vertices pinned to the shank; build() puts it back."""
    m, _ = L.build(L.Foot(1e6), 0.001)
    assert abs(m.body_subtreemass[m.body("carriage").id] - L.MOVING_MASS) < 1e-12
