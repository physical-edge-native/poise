"""Scripted motions and measures for the one-leg stand (docs/design/2026-12-09-soft-foot-leg-stand.md, #48)."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from math import atan2, cos, pi, sin

import mujoco
import numpy as np

from . import leg_stand as L

# erg/gait.py at erg commit 1355c5c4708971af971f319d3315ee0c20906f03
GAIT_PERIOD = 0.45
STEP_HEIGHT = 0.012

DROP_HEIGHTS = (0.005, 0.010, 0.020)
DROP_SECONDS = 1.0
STANCE_PERIODS = (0.5, 1.0)
STANCE_AMPLITUDE = 0.2
STANCE_SETTLE = 0.5
STANCE_SECONDS = 3.0
STEP_CYCLES = 5

SETTLE_SPEED = 1e-3  # m/s
MIN_ELEMENT_VOLUME = 0.1  # fraction of rest volume
MAX_PENETRATION = 1e-3  # m
PEAK_TOLERANCE = 0.02
REST_TOLERANCE = 0.005
VERTEX_RADIUS = 0.0005


def leg_ik(x: float, z: float) -> tuple[float, float]:
    """Hip flexion and knee angles that put the foot centre at (x, z) relative to the hip (erg's formula, knee < 0)."""
    a, b = L.THIGH_LENGTH, L.FOOT_OFFSET
    r2 = x * x + z * z
    c = (r2 - a * a - b * b) / (2 * a * b)
    knee = -np.arccos(min(1.0, max(-1.0, c)))
    phi = atan2(-x, -z)
    flex = phi - atan2(b * sin(knee), a + b * cos(knee))
    return float(flex), float(knee)


def leg_fk(flex: float, knee: float) -> tuple[float, float]:
    a, b = L.THIGH_LENGTH, L.FOOT_OFFSET
    return -a * sin(flex) - b * sin(flex + knee), -a * cos(flex) - b * cos(flex + knee)


@dataclass(frozen=True)
class Motion:
    kind: str  # "drop", "stance" or "steps"
    value: float = 0.0  # drop height (m) or stance period (s)

    @property
    def name(self) -> str:
        if self.kind == "drop":
            return f"drop {self.value * 1000:g} mm"
        if self.kind == "stance":
            return f"stance cycle {self.value:g} s"
        return f"steps ({STEP_CYCLES} cycles)"


MOTIONS = ([Motion("drop", h) for h in DROP_HEIGHTS] + [Motion("stance", p) for p in STANCE_PERIODS]
           + [Motion("steps")])


@dataclass
class Result:
    peak_force: float = 0.0
    peak_acc: float = 0.0
    peak_knee_torque: float = 0.0
    rest_force: float = float("nan")
    settle_time: float = float("nan")
    max_displacement: float = float("nan")  # soft foot: largest vertex displacement relative to the socket (m)
    max_volume_change: float = float("nan")  # soft foot: largest |relative change| of the foot's volume
    min_element_volume: float = float("nan")  # soft foot: smallest element volume / its rest volume
    penetration: float = 0.0  # deepest point of the foot below the floor (m), at least 0
    speed: float = 0.0  # simulated seconds per wall-clock second
    fingerprint: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def valid(self) -> bool:
        """The record's validity rule, for the soft foot: elements keep 10 % of their volume, no vertex 1 mm deep.

        For the rigid foot the penetration is reported but not a validity condition (the record sets it for the
        soft foot's vertices; with erg's default contact the rigid sphere sinks several millimetres by design).
        """
        if np.isnan(self.min_element_volume):
            return bool(np.isfinite(self.peak_force))
        return bool(self.penetration <= MAX_PENETRATION and self.min_element_volume >= MIN_ELEMENT_VOLUME
                    and np.isfinite(self.peak_force))


def _elements(m: mujoco.MjModel) -> np.ndarray:
    n = m.flex_elemnum[0]
    adr = m.flex_elemdataadr[0]
    return m.flex_elem[adr: adr + 4 * n].reshape(n, 4)


def _tet_volumes(p: np.ndarray, elem: np.ndarray) -> np.ndarray:
    a, b, c, d = (p[elem[:, k]] for k in range(4))
    return np.einsum("ij,ij->i", np.cross(b - a, c - a), d - a) / 6.0


def _in_shank_frame(m, d, p):
    sid = m.body("shank").id
    return (p - d.xpos[sid]) @ d.xmat[sid].reshape(3, 3)


def run(foot: L.Foot, motion: Motion, dt: float, duration: float | None = None) -> Result:
    """Run one motion; ``duration`` (s) shortens the run (tests only)."""
    held = motion.kind == "steps"
    drop = motion.value if motion.kind == "drop" else 0.0
    m, d = L.build(foot, dt, drop=drop, held=held)
    soft = m.nflex > 0
    knee_act = m.actuator("knee").id
    acc_adr = m.sensor("shank_acc").adr[0]
    if soft:
        elem = _elements(m)
        p0 = d.flexvert_xpos.copy()
        vol0 = _tet_volumes(p0, elem)  # signed; elements may be oriented either way, the ratio is what matters
        local0 = _in_shank_frame(m, d, p0)
    foot_geom = None if soft else m.geom("foot").id

    if motion.kind == "drop":
        seconds, measure_from = DROP_SECONDS, 0.0
    elif motion.kind == "stance":
        seconds, measure_from = STANCE_SETTLE + STANCE_SECONDS, STANCE_SETTLE
    else:
        seconds, measure_from = STEP_CYCLES * GAIT_PERIOD, 0.0
    if duration is not None:
        seconds = duration
    n = int(round(seconds / dt))
    x0, z0 = leg_fk(L.STAND_HIP_FLEX, L.STAND_KNEE)
    r = Result()
    last_moving = 0.0
    t_wall = time.perf_counter()
    for k in range(n):
        t = k * dt
        if motion.kind == "stance" and t >= STANCE_SETTLE:
            d.ctrl[1] = L.STAND_KNEE + STANCE_AMPLITUDE * sin(2 * pi * (t - STANCE_SETTLE) / motion.value)
        elif motion.kind == "steps":
            s = (t / GAIT_PERIOD) % 1.0
            z = z0 if s < 0.5 else z0 + STEP_HEIGHT * sin(pi * (s - 0.5) / 0.5)
            d.ctrl[:] = leg_ik(x0, z)
        mujoco.mj_step(m, d)
        t = (k + 1) * dt
        if motion.kind == "drop" and abs(d.qvel[0]) > SETTLE_SPEED:
            last_moving = t
        if t < measure_from:
            continue
        r.peak_force = max(r.peak_force, L.contact_normal_force(m, d))
        r.peak_acc = max(r.peak_acc, float(np.linalg.norm(d.sensordata[acc_adr: acc_adr + 3])))
        r.peak_knee_torque = max(r.peak_knee_torque, abs(float(d.actuator_force[knee_act])))
        if soft:
            p = d.flexvert_xpos
            r.penetration = max(r.penetration, -(float(p[:, 2].min()) - VERTEX_RADIUS))
            vol = _tet_volumes(p, elem)
            r.min_element_volume = float(np.nanmin([r.min_element_volume, (vol / vol0).min()]))
            dv = abs(np.abs(vol).sum() / np.abs(vol0).sum() - 1.0)
            r.max_volume_change = float(np.nanmax([r.max_volume_change, dv]))
            disp = np.linalg.norm(_in_shank_frame(m, d, p) - local0, axis=1).max()
            r.max_displacement = float(np.nanmax([r.max_displacement, disp]))
        else:
            r.penetration = max(r.penetration, -(float(d.geom_xpos[foot_geom][2]) - L.FOOT_RADIUS))
    r.speed = seconds / (time.perf_counter() - t_wall)
    if motion.kind == "drop":
        r.rest_force = L.contact_normal_force(m, d)
        r.settle_time = last_moving
    r.fingerprint = hashlib.sha256(np.concatenate([d.qpos, d.qvel]).tobytes()).hexdigest()
    return r


def step_check(a: Result, half: Result) -> tuple[bool, float]:
    """Whether halving the step changes the peaks by at most 2 % and the resting force by at most 0.5 %."""
    worst = 0.0
    for x, y in ((a.peak_force, half.peak_force), (a.peak_acc, half.peak_acc),
                 (a.peak_knee_torque, half.peak_knee_torque)):
        worst = max(worst, abs(x - y) / max(abs(y), 1e-12))
    ok = worst <= PEAK_TOLERANCE
    if not np.isnan(a.rest_force):
        rest = abs(a.rest_force - half.rest_force) / max(abs(half.rest_force), 1e-12)
        ok = ok and rest <= REST_TOLERANCE
    return bool(ok), worst
