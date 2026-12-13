"""One leg of erg on a vertical rail, with a rigid or a soft foot (MuJoCo).

Setup and reasons: docs/design/2026-12-09-soft-foot-leg-stand.md (#48). The leg's numbers are copied from erg's
``models/quadruped.xml`` at erg commit adcb170536fbb0fbda8b05df98725b6167399641 (front-left leg); erg's code is not
imported.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import mujoco
import numpy as np

ERG_COMMIT = "adcb170536fbb0fbda8b05df98725b6167399641"

# --- copied from erg's models/quadruped.xml (FL leg) ---
HIP_MASS = 0.0666
HIP_INERTIA = "1.84201e-05 1.66386e-05 1.13778e-05 4.3453e-07 -3.44865e-07 7.54392e-08"
HIP_COM = "-0.00250811 -0.00575135 0.0120646"
THIGH_MASS = 0.07908
THIGH_INERTIA = "7.48086e-05 6.35012e-05 1.95068e-05 0 0 1.4019e-05"
THIGH_COM = "0 -0.0193197 -0.0190835"
THIGH_LENGTH = 0.095
SHANK_MASS = 0.0171
SHANK_INERTIA = "1.90014e-05 1.90581e-05 6.37833e-07 0 0 0"
SHANK_COM = "0 0 -0.0616959"
FOOT_OFFSET = 0.100  # knee to foot centre
FOOT_RADIUS = 0.012
JOINT_DAMPING, ARMATURE, FRICTIONLOSS = 0.6229, 0.01, 0.05
KP, TORQUE_LIMIT = 10.0, 2.94
FLEX_RANGE = (-1.8, 1.8)
KNEE_RANGE = (-2.6, -0.2)
FRICTION = "0.8 0.02 0.0001"
ROBOT_MASS = 0.6689 + 4 * (HIP_MASS + THIGH_MASS + SHANK_MASS)

# --- the stand (docs/design/2026-12-09-soft-foot-leg-stand.md) ---
MOVING_MASS = ROBOT_MASS / 4.0  # leg plus the rail's carriage
CARRIAGE_MASS = MOVING_MASS - (HIP_MASS + THIGH_MASS + SHANK_MASS)
STAND_HIP_FLEX = 0.6  # standing pose: the foot is nearly under the hip
STAND_KNEE = -1.2
SOFT_DENSITY = 1100.0  # kg/m^3, silicone-like (to check)
SOFT_POISSON = 0.45
SOFT_DAMPING = 0.0005  # material damping of the flex, s (MuJoCo's elasticity damping)
SOFT_COUNT = 5  # flexcomp ellipsoid resolution
# Floor contact, the same for both feet: a direct stiffness (N/m) and damping (N s/m) instead of MuJoCo's default
# time-constant form, which let the soft foot sink through the floor (record, "Change after the first runs").
CONTACT_SOLREF = "-1e8 -1.2e4"  # damping close to critical for the carried mass: 2 * sqrt(1e8 * 0.33)


def soft_foot_mass() -> float:
    return SOFT_DENSITY * 4.0 / 3.0 * np.pi * FOOT_RADIUS**3


def standing_hip_height() -> float:
    """Height of the hip above the floor with the rigid foot touching it in the standing pose."""
    z_knee = THIGH_LENGTH * np.cos(STAND_HIP_FLEX)
    z_foot = FOOT_OFFSET * np.cos(STAND_HIP_FLEX + STAND_KNEE)
    return float(z_knee + z_foot + FOOT_RADIUS)


@dataclass(frozen=True)
class Foot:
    """``young`` is None for erg's rigid sphere, else the soft foot's Young's modulus in Pa.

    ``contact`` is "stiff" (``CONTACT_SOLREF``, required for the soft foot) or "erg" (MuJoCo's default contact, as in
    erg's model; rigid foot only). ``count`` is the soft foot's mesh resolution.
    """

    young: float | None = None
    contact: str = "stiff"
    count: int = SOFT_COUNT

    def __post_init__(self):
        if self.contact not in ("stiff", "erg"):
            raise ValueError(self.contact)
        if self.young is not None and self.contact != "stiff":
            raise ValueError("the soft foot needs the stiff contact (record, finding 1)")

    @property
    def name(self) -> str:
        if self.young is None:
            return f"rigid, {'erg' if self.contact == 'erg' else 'stiff'} contact"
        mesh = "" if self.count == SOFT_COUNT else f", mesh {self.count}"
        return f"soft {self.young / 1e6:g} MPa{mesh}"

    @property
    def solref_attr(self) -> str:
        return f' solref="{CONTACT_SOLREF}"' if self.contact == "stiff" else ""


def _foot_xml(foot: Foot) -> tuple[str, float]:
    """MJCF of the foot inside the shank body, and the mass taken from the shank for it."""
    pos = f"0 0 {-FOOT_OFFSET}"
    if foot.young is None:
        return (f'<geom name="foot" type="sphere" pos="{pos}" size="{FOOT_RADIUS}" contype="1" conaffinity="0" '
                f'friction="{FRICTION}"{foot.solref_attr} mass="0"/>'), 0.0
    m = soft_foot_mass()
    pins = " ".join(str(i) for i in _socket_vertices(foot.count))
    c, sp = foot.count, 2 * FOOT_RADIUS / (foot.count - 1)
    return (f'<flexcomp name="foot" type="ellipsoid" count="{c} {c} {c}" spacing="{sp} {sp} {sp}" dim="3" '
            f'radius="0.0005" mass="{m}" pos="{pos}">'
            f'<elasticity young="{foot.young}" poisson="{SOFT_POISSON}" damping="{SOFT_DAMPING}"/>'
            f'<contact condim="3" friction="{FRICTION}" solref="{CONTACT_SOLREF}" selfcollide="none" contype="1" '
            f'conaffinity="0"/>'
            f'<pin id="{pins}"/></flexcomp>'), m


@lru_cache(maxsize=None)
def _socket_vertices(count: int = SOFT_COUNT) -> tuple[int, ...]:
    """Vertices held by the rigid socket: the centre and every vertex above the foot's equator."""
    sp = 2 * FOOT_RADIUS / (count - 1)
    xml = (f'<mujoco><worldbody><body name="s"><flexcomp name="f" type="ellipsoid" '
           f'count="{count} {count} {count}" spacing="{sp} {sp} {sp}" dim="3" radius="0.0005" mass="0.01"/>'
           f'</body></worldbody></mujoco>')
    m = mujoco.MjModel.from_xml_string(xml)
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    p = d.flexvert_xpos
    centre = int(np.argmin(np.sum(p * p, axis=1)))
    upper = [int(i) for i in np.flatnonzero(p[:, 2] > 1e-9 * FOOT_RADIUS)]
    return tuple(sorted({centre, *upper}))


def model_xml(foot: Foot, timestep: float, drop: float = 0.0, extra_shank_mass: float = 0.0,
              held: bool = False) -> str:
    """The stand as MJCF. ``drop`` raises the rail's start so the foot starts that far above the floor.

    ``held`` fixes the carriage at its height (no rail joint), for the step cycles (record, change 4).
    """
    foot_xml, foot_mass = _foot_xml(foot)
    shank_mass = SHANK_MASS - foot_mass + extra_shank_mass
    if shank_mass <= 0.0:
        raise ValueError("the soft foot is heavier than erg's shank")
    hip_z = standing_hip_height() + drop
    return f"""<mujoco model="leg_stand">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="{timestep}" integrator="discrete"/>
  <default>
    <default class="leg">
      <joint damping="{JOINT_DAMPING}" armature="{ARMATURE}" frictionloss="{FRICTIONLOSS}"/>
    </default>
    <position kp="{KP}" forcerange="{-TORQUE_LIMIT} {TORQUE_LIMIT}"/>
  </default>
  <worldbody>
    <geom name="floor" type="plane" size="1 1 0.1" contype="0" conaffinity="1" friction="{FRICTION}"{foot.solref_attr}/>
    <body name="carriage" pos="0 0 {hip_z}">
      {'' if held else '<joint name="rail" type="slide" axis="0 0 1"/>'}
      <inertial pos="0 0 0" mass="{CARRIAGE_MASS}" diaginertia="1e-4 1e-4 1e-4"/>
      <body name="hip">
        <inertial pos="{HIP_COM}" mass="{HIP_MASS}" fullinertia="{HIP_INERTIA}"/>
        <body name="thigh" pos="0 0 0">
          <inertial pos="{THIGH_COM}" mass="{THIGH_MASS}" fullinertia="{THIGH_INERTIA}"/>
          <joint name="hip_flex" class="leg" axis="0 1 0" range="{FLEX_RANGE[0]} {FLEX_RANGE[1]}"/>
          <body name="shank" pos="0 0 {-THIGH_LENGTH}">
            <inertial pos="{SHANK_COM}" mass="{shank_mass}" fullinertia="{SHANK_INERTIA}"/>
            <joint name="knee" class="leg" axis="0 1 0" range="{KNEE_RANGE[0]} {KNEE_RANGE[1]}"/>
            <site name="shank_end" pos="0 0 {-FOOT_OFFSET + FOOT_RADIUS}"/>
            {foot_xml}
          </body>
        </body>
      </body>
    </body>
  </worldbody>
  <actuator>
    <position name="hip_flex" joint="hip_flex" ctrlrange="{FLEX_RANGE[0]} {FLEX_RANGE[1]}"/>
    <position name="knee" joint="knee" ctrlrange="{KNEE_RANGE[0]} {KNEE_RANGE[1]}"/>
  </actuator>
  <sensor>
    <accelerometer name="shank_acc" site="shank_end"/>
    <actuatorfrc name="knee_load" actuator="knee"/>
  </sensor>
</mujoco>"""


@lru_cache(maxsize=None)
def _missing_mass(foot: Foot) -> float:
    """Mass MuJoCo leaves out of the model: the flex vertices pinned to the shank lose their share of the flex mass."""
    m = mujoco.MjModel.from_xml_string(model_xml(foot, 0.001))
    return MOVING_MASS - float(m.body_subtreemass[m.body("carriage").id])


def build(foot: Foot, timestep: float, drop: float = 0.0,
          held: bool = False) -> tuple[mujoco.MjModel, mujoco.MjData]:
    """The stand with the leg in the standing pose; the moving mass is exactly MOVING_MASS for both feet."""
    m = mujoco.MjModel.from_xml_string(model_xml(foot, timestep, drop, _missing_mass(foot), held))
    d = mujoco.MjData(m)
    d.qpos[m.joint("hip_flex").qposadr[0]] = STAND_HIP_FLEX
    d.qpos[m.joint("knee").qposadr[0]] = STAND_KNEE
    d.ctrl[:] = [STAND_HIP_FLEX, STAND_KNEE]
    mujoco.mj_forward(m, d)
    return m, d


def contact_normal_force(m: mujoco.MjModel, d: mujoco.MjData) -> float:
    """Sum of the normal forces of all contacts with the floor."""
    total = 0.0
    f = np.zeros(6)
    for i in range(d.ncon):
        mujoco.mj_contactForce(m, d, i, f)
        total += f[0]
    return total
