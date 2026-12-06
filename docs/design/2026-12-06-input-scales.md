# The mass-spring networks at several input scales

Date: 2026-12-06. Issue: #34. The measurement was proposed during a scheduled night run, and the coordinator
chose option A on 2026-11-27: start once the Hauser-style network (#14) and information processing capacity
(#13) are on main. The details below were chosen by an AI assistant during a scheduled night run, which also
wrote this record. The setup and the expectations were written and committed **before** any score at a new
scale was computed. The results are added at the end.

## Why

Both networks are driven by input forces whose size nobody chose on purpose: inputs uniform in [−1, 1] (or
[0, 0.5] for NARMA2) times weights uniform in [−1, 1]. At that scale both bodies are almost linear in their
materials. The cubic spring force is 1e-7 to 1e-5 of the linear one (median;
`docs/research/2026-11-27-spring-nonlinear-range.md`, #30). The cubic terms start to matter at about ten
times the input. The model stays valid with the 1 ms step up to ten times, but not at thirty times
(`docs/research/2026-11-27-input-scale-validity.md`, #32). So the measured gap between the bodies and the
baselines may depend mostly on this input scale. This measurement shows how much the scores move with it.

The body is not changed and nothing is chosen by score. Every scale below is reported, whatever its result.
The input scale is a property of how the body is driven, not of the body, and no scale is singled out as
"the" result.

## Setup

- **Scales**: s = 1, 2, 5 and 10. The input force on each input mass becomes `w · s · u(t)`. Only the input
  to the simulation is scaled. Targets are built from the unscaled `u` (memory capacity: `u(t−k)`;
  NARMA2: the same `y` as before; information processing capacity: the same Legendre functions of `u`).
- **Bodies**: the first network (`2026-11-26-mass-spring-tasks.md`, seed 1) and the network with the
  settings of Hauser et al. 2011 (`2026-11-27-hauser-network.md`, seed 1), both unchanged.
- **Measures**, with exactly the inputs, seeds, split, readout and scores of the records above:
  - memory capacity over delays 1–30 (input seed 2);
  - NARMA2 normalised mean squared error (input seed 3);
  - information processing capacity by degree, with its threshold ε
    (`2026-11-27-information-processing-capacity.md`: input seed 2, surrogate seed 99, 10,000 + 10,000
    samples). For the network with the Hauser settings this is also its first information processing
    capacity, including at s = 1.
- **Baselines are not measured again.** The readout standardises every feature, and the targets do not
  depend on s. So a readout on scaled copies of the input (current input, D87, D-val, P3) gives the same
  scores as on the input itself, up to rounding. Their values from the earlier records are shown next to the
  bodies.
- **Validity rule**, checked on every run (network × input × scale), on the full run of that measure:
  1. every spring keeps at least 25 % of its rest length, at the end of every sample, over the whole run
     (washout included);
  2. a second run with half the step (0.5 ms, 40 steps per sample) changes no spring length by more than 1 %
     of the largest stretch `|length − rest length|` of the 1 ms run. Both maxima are taken over all springs
     and all samples after the first 200 (the washout).

  A run that breaks either condition is reported as **invalid** with the two numbers, and its score is not
  computed. No scale is re-run with a smaller step in this measurement; that would be a separate issue.
  Lengths are only checked at the end of each 20 ms sample, as the readout sees them. Shorter lengths inside a
  sample are not seen.

## Checks

- The validity rule is a function of the two runs' spring lengths (`poise/massspring.py`). Unit tests check it
  on small hand-made arrays: each condition alone, at its boundary, and the washout being skipped in rule 2.
- The step-halving helper doubles `steps_per_sample` and halves `dt` and changes nothing else (test).
- At s = 1 the new code path gives exactly the stored scores of the earlier records (test), so the scale
  parameter does not change anything at the old scale.
- The memory capacity and NARMA2 scores of both networks at s = 2, 5 and 10, and the information processing
  capacity of the network with the Hauser settings at s = 1, are stored in the tests. They are compared on
  Linux, macOS and Windows with a relative tolerance of 1e-7 (same reason as before: the readout uses BLAS and
  LAPACK, which round differently). The simulations themselves are bit-exact. The other information
  processing capacities are not stored, to keep CI short (each takes about 15 s per platform).

## What is expected before measuring

- **Validity.** All 24 runs valid. On the first 1200 samples, the shortest spring at s = 10 kept 42–52 % of its
  rest length, and halving the step changed lengths by at most 0.4 % of the largest stretch (#32). The full
  runs are longer (3200 and 20,200 samples) and may reach shorter springs. The runs closest to the limit are
  the network with the Hauser settings under the memory-capacity input (and the information processing
  capacity input, which has the same distribution) at s = 10.
- **First network.** Its information processing capacity was already measured at amplitudes 0.25–4 (#13): the
  total fell from 11.6 to 8.5, degree 1 fell from 10.0 to 7.4, degree 2 peaked near 1 and fell at 4, and
  degree 3 stayed at chance level. The values at s = 1 and 2 must repeat those exactly (same code). Expected
  beyond: memory capacity keeps falling with s, and degree-3 capacity may rise above chance only at s = 10,
  where the cubic spring force reaches 1–30 % of the linear one in the most stretched 1 % of cases (#30).
  NARMA2 may improve slightly at s = 5–10. A large improvement is not expected.
- **Network with the Hauser settings.** Its cubic terms are stronger, and at s = 10 under the NARMA2 input the
  cubic spring force reaches the linear one in the most stretched 1 % of cases (#30). So it is the more likely
  of the two to show degree-2 and degree-3 capacity and a better NARMA2 at s = 5–10. Its memory capacity is
  expected to fall with s.
- **Against the baselines.** P3 (NARMA2 error 0.004) and D-val (0.153) are not expected to be reached at any
  scale. Either outcome, including scores that get worse with s, is the result.

## Results

(Added after measuring.)
