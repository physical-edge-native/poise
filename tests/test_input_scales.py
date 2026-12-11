"""Tests of the input-scale measurement.

See docs/design/2026-12-06-input-scales.md, section "Checks".
"""

import dataclasses

import numpy as np
import pytest

from poise import ipc, massspring, tasks

# Reference values computed on Linux (x86-64). CI checks them on Linux, macOS and Windows.
SCORE_RTOL = 1e-7
# (network, scale) -> (memory capacity, NARMA2 NMSE)
SCORES = {
    ("first", 2.0): (5.312940146869727, 0.33023285227890325),
    ("first", 5.0): (3.8142826132170446, 0.7010678737958076),
    ("first", 10.0): (2.415214918241433, 0.6360257078262858),
    ("hauser", 2.0): (1.7804167117313676, 1.2640306136822996),
    ("hauser", 5.0): (0.8644193413913185, 0.30354865545370247),
    ("hauser", 10.0): (0.21115790146721505, 0.29465187013376065),
}
# information processing capacity of the network with the Hauser settings at scale 1: (epsilon, {degree: capacity})
HAUSER_IPC = (0.0008058160474417309, {1: 8.125650572973397, 2: 0.6063998043239625, 3: 0.0})


def _net(name):
    seed = tasks.NETWORK_SEED
    return massspring.make_network(seed) if name == "first" else massspring.make_hauser_network(seed)


REST = np.array([1.0, 2.0])


def _lengths(rows):
    return np.array(rows, dtype=np.float64)


def test_halved_step_changes_only_the_step():
    net = massspring.make_network(tasks.NETWORK_SEED)
    h = massspring.halved_step(net)
    assert h.params.dt == net.params.dt / 2
    assert h.params.steps_per_sample == 2 * net.params.steps_per_sample
    assert dataclasses.replace(h.params, dt=net.params.dt, steps_per_sample=net.params.steps_per_sample) == net.params
    assert h.k1 is net.k1 and h.pos0 is net.pos0


def test_rule_valid_run():
    a = _lengths([[1.0, 2.0], [1.1, 1.9], [0.9, 2.2]])
    v = massspring.validity_from_lengths(a, a, REST, washout=1)
    assert v.min_length_ratio == pytest.approx(0.9)
    assert v.step_change == 0.0
    assert v.valid


def test_rule_shortest_spring_at_and_below_the_limit():
    at = _lengths([[0.25, 2.0], [1.0, 2.0]])
    assert massspring.validity_from_lengths(at, at, REST, washout=0).valid
    below = _lengths([[1.0, 0.49], [1.0, 2.0]])  # 0.49 / 2 < 0.25
    v = massspring.validity_from_lengths(below, below, REST, washout=0)
    assert v.min_length_ratio == pytest.approx(0.245)
    assert not v.valid


def test_rule_shortest_spring_counts_the_washout():
    a = _lengths([[0.2, 2.0], [1.0, 2.0], [1.0, 2.5]])
    assert not massspring.validity_from_lengths(a, a, REST, washout=1).valid


def test_rule_step_change_below_and_above_the_limit():
    a = _lengths([[1.0, 2.0], [1.0, 3.0]])  # largest stretch after the washout: 1.0
    below = a.copy()
    below[1, 0] += 2.0**-7  # 0.0078125, exact in binary
    assert massspring.validity_from_lengths(a, below, REST, washout=0).valid
    above = a.copy()
    above[1, 0] += 0.0101
    v = massspring.validity_from_lengths(a, above, REST, washout=0)
    assert v.step_change == pytest.approx(0.0101)
    assert not v.valid


def test_rule_step_change_skips_the_washout():
    a = _lengths([[1.0, 2.0], [1.0, 3.0]])
    b = a.copy()
    b[0, 0] += 0.5  # differs only in the washout
    assert massspring.validity_from_lengths(a, b, REST, washout=1).step_change == 0.0


def test_scale_one_short_run_is_valid():
    net = massspring.make_network(tasks.NETWORK_SEED)
    u = tasks.uniform_inputs(tasks.MC_INPUT_SEED, -1.0, 1.0)[:400]
    v = massspring.validity(net, u, washout=200)
    assert v.valid


def test_scale_one_gives_the_stored_scores():
    """Multiplying the input by 1.0 gives the same trajectory bit for bit, so the scores stored in
    test_massspring.py, test_hauser.py and test_ipc.py are the scores at scale 1."""
    net = massspring.make_network(tasks.NETWORK_SEED)
    u = tasks.uniform_inputs(tasks.NARMA2_INPUT_SEED, 0.0, 0.5)[:300]
    assert np.array_equal(massspring.simulate(net, np.multiply(u, 1.0)), massspring.simulate(net, u))


@pytest.mark.parametrize("key", list(SCORES))
def test_scores_at_larger_scales(key):
    name, scale = key
    net = _net(name)
    mc, narma2 = SCORES[key]
    u_mc = tasks.uniform_inputs(tasks.MC_INPUT_SEED, -1.0, 1.0)
    u_na = tasks.uniform_inputs(tasks.NARMA2_INPUT_SEED, 0.0, 0.5)
    assert tasks.memory_capacity(massspring.simulate(net, np.multiply(u_mc, scale)), u_mc).total == \
        pytest.approx(mc, rel=SCORE_RTOL)
    assert tasks.narma2_nmse(massspring.simulate(net, np.multiply(u_na, scale)), u_na) == \
        pytest.approx(narma2, rel=SCORE_RTOL)


def test_hauser_information_processing_capacity():
    u, us = ipc.inputs()
    c = ipc.capacity(massspring.simulate(_net("hauser"), u), u, us)
    eps, by_degree = HAUSER_IPC
    assert c.epsilon == pytest.approx(eps, rel=SCORE_RTOL, abs=1e-12)
    for d, v in by_degree.items():
        assert c.by_degree[d] == pytest.approx(v, rel=SCORE_RTOL, abs=1e-12), d
