# MuJoCo pinned for the soft foot, and how its results are reproduced

Date: 2026-12-07. Issue: #15. The maintainer decided on 2026-11-26 to settle this before the next soft body (#11).
The soft-foot design (`2026-11-27-soft-foot-for-erg.md`, decision 5) makes it the first step of the foot study. This
record was written by an AI assistant during a scheduled night run. **The maintainer chose D1** on 2026-12-11 (see
"Decision" at the end).

## Pinned version

- `mujoco-core==4.0.1` in `pyproject.toml` and `uv.lock`. This is the simulator and its Python bindings only. The
  `mujoco` package of the 4.x series also installs a viewer (`mujoco-studio`, `glfw`, `pyopengl`), which poise does
  not need.
- **Why 4.0.1 and not 4.1.0** (released 2026-12-01): erg's lock file uses 4.0.1 (erg commit `be2e59b`), and the
  foot model will copy erg's leg dimensions. Using the same simulator version as erg avoids a difference that has
  nothing to do with the foot. This is not a cross-repository contract, and poise does not import erg's code.
- Moving the version is its own issue later, with the checks below run again.

## What changed in MuJoCo that matters here

Found while writing the smoke test, with 4.0.1:

- Flex elasticity (`<elasticity young=...>`) is **no longer integrated under the implicit integrators**
  (`implicit`, `implicitfast`). Loading such a model fails with an error. The accepted choices are the `discrete`
  integrator or `Euler` with a small step.
- With the default `elastic2d` (none), a two-dimensional flex has no elastic forces, so the sheet falls freely.
  `elastic2d="both"` (stretching and bending) is needed.
- `Euler` with a 1 ms step was unstable at Young's moduli of 1 MPa and above. `discrete` was stable from 0.1 to
  10 MPa, so the smoke test uses `discrete`, which also does not accept `<edge stiffness/damping>`.

These are notes for the foot model, not decisions about it.

## Smoke test

`poise/models/soft_sheet.xml` and `poise/mujoco_check.py`: a 5 × 5 sheet (8 cm × 8 cm, 50 g, Young's modulus
1 MPa, Poisson's ratio 0.3, 2 mm thick) pinned at two corners, hanging under gravity. One vertex is pushed
sideways by a ±0.05 N square wave. 2000 steps of 1 ms. Contacts are disabled, and the simulation runs on one
thread (no thread pool is set up).

- `tests/test_mujoco.py`: the pinned version is installed; the model loads with the expected sizes; **two runs
  give the same positions and velocities bit for bit**; the sheet hangs and stays finite.
- `scripts/mujoco_fingerprint.py` (run by `scripts/ci-check.sh` on every platform): prints a SHA-256 of the final
  positions and velocities, so the CI logs show whether the platforms agree. It is printed, not checked.

## The decision for the maintainer: D1 or D2

The mass-spring networks are already bit-exact across platforms, by construction (`poise/massspring.py`). MuJoCo is
not built for that.

According to #15, MuJoCo guarantees bit-exact results only for the same version on the same architecture (x86-64
builds use AVX, ARM builds use NEON). This record repeats that statement from the issue; the MuJoCo documentation was
not checked again for it. CI runs Linux (x86-64), macOS
(ARM64) and Windows (x86-64).

| | D1: bit-exact per platform | D2: one reference, a stated tolerance |
|---|---|---|
| What is stored | one reference result per platform (three; two for the smoke test, see the evidence below) | one reference result (Linux x86-64) |
| What CI checks | each platform matches its own reference exactly | every platform matches the reference within a tolerance on the **final measures** (for example a readout's error), written before measuring |
| Strengths | catches any change on any platform; follows the project's rule "bit-exact where possible" | one number per result in the records; a result means the same everywhere |
| Weaknesses | three references to keep; does not show that platforms agree with each other; a new runner image (new compiler) can break a reference without a real change | needs a tolerance and its reason for each measure; can hide a small real change below the tolerance |

**Recommendation: D1 for the simulation, plus D2-style tolerances for the reported measures where the platforms
differ.** D1 keeps the project's rule of bit-exact results where possible and catches changes earliest. The
records then report the Linux reference value, and state how far the other platforms' values are from it, as
the mass-spring records already do for readout scores (relative tolerance 1e-7, because of BLAS and LAPACK).

### Evidence from CI

From the first CI run of this pull request (commit `4481388`, GitHub-hosted runners, one run each):

| Platform | Fingerprint (SHA-256 of final positions and velocities) | Lowest vertex z (m) |
|---|---|---|
| Linux x86-64 (`ubuntu-latest`) | `58e986f0…65f01d1` | −0.07466990266381841 |
| Windows x86-64 (`windows-latest`) | `58e986f0…65f01d1` (**same as Linux**) | −0.07466990266381841 |
| macOS ARM64 (`macos-latest`) | `9826079b…3b47b91dd` (**differs**) | −0.0746699026638185 |

- The two x86-64 platforms agree bit for bit, although their operating systems and compilers differ.
- macOS on ARM64 differs. After 2000 steps the lowest vertex differs by about 1e-16 m (in the last digit printed),
  a relative difference of about 1e-15.
- So for this model, D1 would need **two** references (x86-64 and ARM64), not three. This is one small model with no
  contacts, so it does not show how far the platforms drift apart in a longer run with contacts, as the foot will
  have.

## Decision (2026-12-11)

The maintainer chose **D1: bit-exact per platform** (relayed on #15 on 2026-12-11; implemented in #50):

- MuJoCo results are checked bit for bit against **one stored reference per architecture**: x86-64 (Linux and Windows
  in CI) and ARM64 (macOS in CI). For the smoke test these are the fingerprints in the table above, stored in
  `tests/test_mujoco.py`. A machine of another architecture skips the check with a message.
- **Reported measures** give the Linux (x86-64) value and state how far the ARM64 value is from it.
- Moving the MuJoCo version, or a change of CI runner that changes a fingerprint, updates the references in its own
  pull request, with the reason stated.

