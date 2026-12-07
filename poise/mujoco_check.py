"""A small MuJoCo flex model stepped deterministically, for the reproducibility check of #15.

See docs/design/2026-12-07-mujoco-pin-and-reproducibility.md.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import mujoco
import numpy as np

MODEL = Path(__file__).resolve().parent / "models" / "soft_sheet.xml"
STEPS = 2000
PUSHED_BODY = 1  # the first free vertex of the sheet
PUSH_AMPLITUDE = 0.05  # newtons, along x


def push(t: int) -> float:
    """Sideways force on one vertex at step t: a slow square wave, so no transcendental function is used."""
    return PUSH_AMPLITUDE if (t // 250) % 2 == 0 else -PUSH_AMPLITUDE


def run(steps: int = STEPS) -> tuple[np.ndarray, np.ndarray]:
    """Step the sheet from rest and return (qpos, qvel) at the end."""
    model = mujoco.MjModel.from_xml_path(str(MODEL))
    data = mujoco.MjData(model)
    for t in range(steps):
        data.xfrc_applied[:] = 0.0
        data.xfrc_applied[PUSHED_BODY, 0] = push(t)
        mujoco.mj_step(model, data)
    return data.qpos.copy(), data.qvel.copy()


def fingerprint(qpos: np.ndarray, qvel: np.ndarray) -> str:
    return hashlib.sha256(np.concatenate([qpos, qvel]).astype(np.float64).tobytes()).hexdigest()
