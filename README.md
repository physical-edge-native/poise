# poise

Trials of physical reservoir computing for robot control: a soft robot body used as part of the
computation. Part of the [Physical-Edge Native Architecture](https://physical-edge-native.github.io/) project.

**Status (2026-12-14): research and simulation only, no hardware.** Merged so far:
two simulated mass-spring networks, read by a linear readout and measured against the same readout on the input
alone and on windows of past inputs (memory, a standard nonlinear benchmark called NARMA2, information processing
capacity, and several input scales); in these measurements the windows of past inputs did better than either
network. A MuJoCo model of one leg of erg (the project's small four-legged robot) on a test stand, with a rigid or
a soft foot; the soft foot's touch-down values do not yet converge as the time step shrinks, so none are reported.
Results and their limits: [docs/research/README.md](docs/research/README.md) and [docs/design/](docs/design/).

Scope and decisions: [docs/design/2026-11-25-scope.md](docs/design/2026-11-25-scope.md).

## License

Licensed under either of

- Apache License, Version 2.0 ([LICENSE-APACHE](LICENSE-APACHE))
- MIT license ([LICENSE-MIT](LICENSE-MIT))

at your option.
