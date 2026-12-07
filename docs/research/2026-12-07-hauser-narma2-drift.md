# Does the network with the Hauser settings still drift after the washout in NARMA2?

Date: 2026-12-07. Issue: #45. Written by an AI assistant during a scheduled night run.
**This is a diagnostic outside the pre-registered setup.** No stored score changes, and nothing here changes the
measurements in `docs/design/`. The coordinator chose this form on 2026-12-06 (#45, option A).

## Question

In the input-scale measurement (#34, PR #44, `docs/design/2026-12-06-input-scales.md`), the NARMA2 error of the
network with the settings of Hauser et al. 2011 jumped across scales: 0.40, 1.26, 0.30 and 0.29 at scales 1, 2, 5
and 10. Its readout reached an error of about 0.15 on the training part at every scale. The mean of its spring
lengths differed between the training and test parts by about 0.7 training standard deviations (median over
springs). The NARMA2 input has a mean of 0.25, so the body is pushed by a constant force on average, and this
network relaxes with a time constant of about 15 s, longer than the 4 s washout. Does the state still drift during
training and testing, and does that explain the gap?

## Method

The stored NARMA2 run (input seed 3, uniform in [0, 0.5], 200 + 2000 + 1000 samples, the same readout) was
repeated with **one change at a time**:

1. **Washout 2000 samples** (40 s, about 2.7 relaxation time constants). 1800 extra samples (seed 4, same
   distribution) are put **before** the stored input. So the training and test inputs are exactly the stored ones
   and only the history before them is longer. The NARMA2 target in the training and test parts is unchanged, bit
   for bit (checked: the recurrence forgets its start).
2. **Mean removed**: the force uses `u − 0.25` instead of `u` (0.25 is the mean of the input distribution). The
   target is still built from `u`. The washout stays at 200.
3. Both changes together (not asked for, shown for completeness).

For each run: the normalised error on the training and test parts, and the shift of the mean of each spring length
between the two parts, in training standard deviations (median and largest over springs that move). The first
network is shown next to it as a reference. The script is at the end. It was run on main at commit `7b8f8a1`
(the scale-2 rows add `S = 2.0`, which multiplies every input to the simulation).

## Results

| Network | Scale | Run | Training error | Test error | Mean shift, median / largest |
|---|---|---|---|---|---|
| Hauser settings | 1 | stored setup | 0.147 | **0.396** | 0.69 / 1.81 |
| Hauser settings | 1 | washout 2000 | 0.147 | 0.221 | 0.16 / 1.57 |
| Hauser settings | 1 | mean removed | 0.148 | 0.209 | 0.11 / 2.16 |
| Hauser settings | 1 | both | 0.149 | 0.275 | 0.10 / 2.02 |
| Hauser settings | 2 | stored setup | 0.150 | **1.264** | 0.69 / 1.58 |
| Hauser settings | 2 | washout 2000 | 0.147 | 0.374 | 0.16 / 1.52 |
| Hauser settings | 2 | mean removed | 0.147 | 0.274 | 0.11 / 2.15 |
| Hauser settings | 2 | both | 0.148 | 0.241 | 0.10 / 2.02 |
| first | 1 | stored setup | 0.292 | 0.347 | 0.24 / 1.03 |
| first | 1 | washout 2000 | 0.281 | 0.351 | 0.35 / 1.03 |
| first | 1 | mean removed | 0.262 | 0.444 | 0.08 / 1.03 |
| first | 1 | both | 0.267 | 0.374 | 0.06 / 1.03 |

A second check: the median over springs of the mean of each standardised spring length in windows of 400
samples (stored setup, scale 1). Hauser settings: 2.29, 0.72, 0.26, 0.51, 0.53, 0.58, 0.66, 0.79. First network:
0.89, 1.06, 0.90, 0.56, 0.75, 0.85, 0.48, 0.54.

## Findings

1. **For the network with the Hauser settings, the start of the run explains much of the train/test gap.** Either
   change alone cuts the shift of the spring lengths' means to a quarter or less (0.69 to 0.16 or 0.11) and lowers
   the test error from 0.396 to 0.21–0.22 at scale 1. At scale 2 the outlier 1.264 falls to 0.24–0.37. The training error
   does not change (about 0.15). So the stored NARMA2 scores of this network partly measure a state that has not
   settled, not only what the body computes.
2. **It is not a clean, steady drift.** The window means show a large offset at the start (2.29 in the first 400
   samples, which reach past the 200-sample washout). After that they wander (0.26–0.79), and the first network
   wanders about as much (0.48–1.06). The slow modes make the means fluctuate in both networks. What separates
   the Hauser-settings network is the start-up offset.
3. **A gap remains.** Even with the changes, its test error (0.21–0.37) is clearly above its training error
   (0.15). The two changes together are not better than each alone at scale 1 (0.275). With only one input
   sequence, differences of this size between the variants should not be read as meaningful.
4. **The first network does not benefit.** A longer washout leaves it at 0.351, and removing the mean makes it worse
   (0.444). So a change to the setup would not improve both bodies, and it should not be chosen by score.
5. **The conclusion that the bodies do worse than short windows of past inputs does not depend on this.** The
   best value here (0.209) is still above D-val's 0.153 and far above P3's 0.004
   (`docs/design/2026-11-27-delayed-input-baseline.md`).

## What follows (not decided here)

As the coordinator set out in #45: if the setup should change (a longer washout or the mean removed, the same for
every network), that change is written in a design record **before** anything is re-measured. Because it would
change stored results, that pull request goes to the maintainer. Arguments to weigh:

- a longer washout keeps the input and the target as they are and only lets the body settle. It costs simulation
  time (2000 extra samples per run), and it changes no input or target;
- removing the mean changes what the body is driven with, and it made the first network worse;
- leaving the setup as it is, with this note as a stated limit of the NARMA2 scores of the Hauser-settings
  network, is also possible.

## Script

Run with `PYTHONPATH=. uv run python <script>` from the repository root.

```python
import numpy as np
from poise import massspring as m, readout, tasks

W, NTR, NTE = tasks.WASHOUT, tasks.N_TRAIN, tasks.N_TEST
EXTRA = 1800  # prepended samples, so that the washout becomes 2000 and training and test inputs stay the same
u = tasks.uniform_inputs(tasks.NARMA2_INPUT_SEED, 0.0, 0.5)
pre = tasks.uniform_inputs(4, 0.0, 0.5, n=EXTRA)

def evaluate(x, y, w):
    ftr, fte = x[w:w + NTR], x[w + NTR:w + NTR + NTE]
    ytr, yte = y[w:w + NTR], y[w + NTR:w + NTR + NTE]
    r = readout.fit(ftr, ytr)
    sd = ftr.std(0)
    moving = sd > 0
    shift = np.abs(fte.mean(0) - ftr.mean(0))[moving] / sd[moving]
    return tasks.nmse(ytr, r.predict(ftr)), tasks.nmse(yte, r.predict(fte)), float(np.median(shift)), float(np.max(shift))

for name, net in [("first", m.make_network(1)), ("hauser", m.make_hauser_network(1))]:
    y = tasks.narma2_target(u)
    print(name, "stored setup", evaluate(m.simulate(net, u), y, W))
    up = np.concatenate([pre, u])
    yp = tasks.narma2_target(up)
    print(name, "washout 2000", evaluate(m.simulate(net, up), yp, W + EXTRA))
    print(name, "mean removed", evaluate(m.simulate(net, np.subtract(u, 0.25)), y, W))
    print(name, "both", evaluate(m.simulate(net, np.subtract(up, 0.25)), yp, W + EXTRA))
    print(name, "target change", np.max(np.abs(yp[EXTRA + W:] - y[W:])))

# window means (stored setup)
for name, net in [("first", m.make_network(1)), ("hauser", m.make_hauser_network(1))]:
    x = m.simulate(net, u)
    sd = x[200:2200].std(0)
    mv = sd > 0
    z = (x[:, mv] - x[200:2200, mv].mean(0)) / sd[mv]
    print(name, [float(np.median(np.abs(z[a:a + 400].mean(0)))) for a in range(0, 3200, 400)])
```
