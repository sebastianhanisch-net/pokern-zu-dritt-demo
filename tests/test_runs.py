"""Die vorgerechneten Läufe in data/tables.json: Stichproben neu gerechnet (als Band, Gleitkomma je Plattform) und in sich geprüft."""

import numpy as np
import pytest

import pzd_cfr3
import pzd_data as D
import pzd_zwei


@pytest.mark.parametrize("seed", [1, 8, 33])
def test_three_player_run_recomputed(seed):
    assert np.allclose(pzd_cfr3.solve(seed), D.run(seed), atol=1e-8)


@pytest.mark.parametrize("seed", [1, 5])
def test_two_player_run_recomputed(seed):
    assert np.allclose(pzd_zwei.solve(seed), D.run_two(seed), atol=1e-8)


def test_stored_strategies_are_probabilities():
    for seed in D.seeds():
        q = D.run(seed)
        assert q.shape == (48,) and (q >= 0).all() and (q <= 1).all()
    for seed in range(1, 9):
        q = D.run_two(seed)
        assert len(q) == 12 and all(0 <= x <= 1 for x in q)


def test_different_seeds_give_different_runs():
    assert not np.allclose(D.run(1), D.run(2), atol=1e-3)
