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

Measured on 2026-12-06 with `uv run python scripts/measure_mass_spring.py --scales`. Nothing in the setup above
was changed after measuring. The tests store the values named in "Checks".

### Validity

23 of the 24 runs are valid. **One is invalid**: the network with the Hauser settings, information processing
capacity input, s = 10. One spring shrinks to 20.0 % of its rest length, and halving the step changes the
lengths by 8.9 % of the largest stretch, so it breaks both conditions. Its capacity was not computed.

| Network | Input | s = 1 | s = 2 | s = 5 | s = 10 |
|---|---|---|---|---|---|
| first | memory capacity | 0.938 / 2.9e-3 | 0.862 / 3.0e-3 | 0.601 / 3.0e-3 | 0.489 / 3.5e-3 |
| first | NARMA2 | 0.974 / 7.3e-4 | 0.930 / 6.1e-4 | 0.746 / 1.7e-4 | 0.494 / 4.0e-4 |
| first | capacity | 0.917 / 2.5e-3 | 0.817 / 2.4e-3 | 0.560 / 1.9e-3 | 0.384 / 3.3e-3 |
| Hauser settings | memory capacity | 0.905 / 9.7e-4 | 0.826 / 9.3e-4 | 0.673 / 8.5e-4 | 0.418 / 1.2e-3 |
| Hauser settings | NARMA2 | 0.886 / 1.2e-4 | 0.763 / 4.5e-4 | 0.539 / 4.6e-4 | 0.524 / 3.8e-4 |
| Hauser settings | capacity | 0.883 / 9.6e-4 | 0.776 / 9.6e-4 | 0.516 / 9.5e-4 | **0.200 / 8.9e-2 (invalid)** |

Each cell: shortest spring / rest length, then the length change when the step is halved as a fraction of the
largest stretch. Limits: at least 0.25, and at most 1e-2.

### Memory capacity and NARMA2

| Readout on | s = 1 | s = 2 | s = 5 | s = 10 |
|---|---|---|---|---|
| first network, memory capacity | 5.74 | 5.31 | 3.81 | 2.42 |
| network with the Hauser settings, memory capacity | 3.23 | 1.78 | 0.86 | 0.21 |
| first network, NARMA2 NMSE | 0.347 | 0.330 | 0.701 | 0.636 |
| network with the Hauser settings, NARMA2 NMSE | 0.396 | 1.264 | 0.304 | 0.295 |

Baselines, the same at every scale: current input only 0.03 and 0.401; D-val 30.00 and 0.153; P3 5.03 and
0.004 (memory capacity and NARMA2 NMSE).

### Information processing capacity

| Network | s | Degree 1 | Degree 2 | Degree 3 | Total | ε |
|---|---|---|---|---|---|---|
| first | 1 | 9.176 | 2.046 | 0.004 | 11.226 | 6.5e-4 |
| first | 2 | 8.361 | 1.940 | 0.004 | 10.306 | 6.5e-4 |
| first | 5 | 6.901 | 0.954 | 0.003 | 7.857 | 7.1e-4 |
| first | 10 | 5.822 | 0.934 | 0.006 | 6.763 | 8.3e-4 |
| Hauser settings | 1 | 8.126 | 0.606 | 0 | 8.732 | 8.1e-4 |
| Hauser settings | 2 | 7.323 | 0.570 | 0 | 7.893 | 7.8e-4 |
| Hauser settings | 5 | 6.328 | 0.403 | 0 | 6.731 | 8.9e-4 |
| Hauser settings | 10 | invalid | | | | |

The first network's values at s = 1 and 2 are the same as those measured at amplitudes 1 and 2 in #13, as
required.

### Against the expectations written before measuring

- **Validity: one run fewer than expected.** The expectation was that all 24 runs would be valid, and it named
  the network with the Hauser settings under the memory-capacity and capacity inputs at s = 10 as the closest to
  the limit. The capacity run there (20,200 samples) broke both conditions. The memory-capacity run with the
  same input distribution (3200 samples) stayed valid, at 0.418. So the longer run reached a deformation that
  the shorter one did not.
- **Memory capacity fell with scale in both networks, as expected**: by a factor of 2.4 in the first network
  and 15 in the network with the Hauser settings between s = 1 and 10.
- **No degree-3 capacity appeared, against the expectation for s = 10.** The first network's degree 3 stayed at
  0.003–0.006, which is the chance level that the input-only baseline also shows (0.002). The network with the
  Hauser settings had exactly 0 at degree 3 at every valid scale. Degree 2 *fell* with scale in both networks.
  Larger inputs reduced capacity at every degree. They did not move it from degree 1 to higher degrees.
- **NARMA2 did not improve in the first network, against the expectation.** It got slightly better at s = 2
  (0.330) and then worse than the input-only baseline at s = 5 and 10 (0.70 and 0.64 against 0.401).
- **NARMA2 did improve in the network with the Hauser settings at s = 5 and 10**, as expected (0.30 and 0.29
  against 0.40 at s = 1), but its degree-2 and degree-3 capacity did not rise, against the expectation. At
  s = 2 its error was 1.26, worse than predicting the mean of the target.
- **Neither body comes near D-val (0.153) or P3 (0.004) at any scale, as expected.**

### What it shows

- Within the range where the model is valid, larger input forces do not turn either body into a better
  nonlinear processor for a linear readout. The materials' cubic terms are excited more, as #30 found, but
  this does not show up as degree-2 or degree-3 capacity. What larger inputs do is cost linear memory.
- The best NARMA2 error of any body at any scale (0.295, network with the Hauser settings, s = 10) is still
  about twice D-val's error and 70 times P3's.
- The result that the bodies do worse than short windows of past inputs (`2026-11-27-delayed-input-baseline.md`)
  holds at every input scale measured here, so it is not an effect of the input scale that happened to be used.

### What it does not show, and an observation for a follow-up

- One network per setting (seed 1), one sampling interval (20 ms) and one input distribution per task.
- **The NARMA2 scores of the network with the Hauser settings are unstable across scales** (0.40, 1.26, 0.30,
  0.29), unlike its capacities, which change smoothly. A check made after measuring, not part of the setup
  above: its readout reaches an error of about 0.15 on the training part at every scale, against 0.30–1.26 on
  the test part. The mean of its spring lengths also differs between the training and the test part by
  0.5–0.85 training standard deviations (median over springs), against 0.24–0.55 for the first network. The
  NARMA2 input has a mean of 0.25, not 0, so the body is pushed by a constant force on average. The network with
  the Hauser settings relaxes with a time constant of about 15 s (`2026-11-27-hauser-network.md`), longer than
  the 4 s washout. One possible reading is that its state still drifts during the training and test parts and
  the readout does not carry over. This was not tested. The NARMA2 scores of this network, at s = 1 included,
  should be read with that in mind until a follow-up checks it.
