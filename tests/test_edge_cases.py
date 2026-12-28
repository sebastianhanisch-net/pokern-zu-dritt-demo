"""Randfälle: entartete Strategien, Gleichstände, Grenzen der Regler."""

import numpy as np
import pytest

import pzd_constants as C
import pzd_evaluation as ev
import pzd_spiel as S


@pytest.mark.parametrize("fill", [0.0, 0.5, 1.0])
def test_extreme_strategies(fill):
    q = np.full(S.N_KEYS, fill)
    gain, value = S.gains(q)
    assert (gain >= -1e-12).all() and value.sum() == pytest.approx(0.0, abs=1e-12)


def test_everyone_always_passes_gives_everyone_zero_by_symmetry():
    assert np.allclose(S.evaluate(np.zeros(S.N_KEYS)), 0.0, atol=1e-12)


def test_ties_in_the_best_response_go_to_passing():
    """Bei „alle passen“ bringt jedes Setzen von Sitz 1 den Gewinn 2; nach einem Passen der anderen gibt es nichts zu vergleichen."""
    q = np.zeros(S.N_KEYS)
    br = S.best_response(q, 1)
    assert br[S.index(1, "b")] == 0.0              # Sitz 2 wird nie erreicht: beide Aktionen gleich, also passen
    gain, _ = S.gains(q)
    assert gain[0] > 0


def test_all_runs_at_their_limits():
    for runs in ((C.RUN_MIN,) * 3, (C.RUN_MAX,) * 3, (C.RUN_MIN, C.RUN_MAX, C.RUN_MIN)):
        a = ev.analyse(ev.Settings(*runs))
        assert all(g >= -1e-12 for g in a.gains) and sum(a.values) == pytest.approx(0.0, abs=1e-12)


def test_shares_are_inclusive_at_the_upper_edge():
    assert ev.shares([0.0, 0.001, 0.01, 0.05, 0.1, 0.2]) == pytest.approx([2 / 6, 1 / 6, 1 / 6, 1 / 6, 1 / 6])


def test_terminal_histories():
    assert len(S.HIST) == 12 and len(S.ENDS) == 13 and S.N_KEYS == 48
    assert [len(S.seat_keys(s)) for s in range(3)] == [16, 16, 16]
    assert S.terminal("ppp") and S.terminal("ppbpp") and not S.terminal("ppbp")
