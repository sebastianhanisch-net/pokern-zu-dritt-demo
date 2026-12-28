"""Die Messzahlen aus README und App-Texten, über dieselben Funktionen wie in der App (ohne die Gegenlese-Zahlen der Planung in der README)."""

import re
from pathlib import Path

import pytest

import pzd_constants as C
import pzd_data as D
import pzd_evaluation as ev
import pzd_familie as M
import pzd_spiel as S

ROOT = Path(__file__).resolve().parent.parent


def test_runs_are_close_to_equilibria():
    assert D.seeds() == tuple(range(1, 49)) and D.steps() == 3000
    s = ev.stats(ev.overview())
    assert s.n_pure == 8 and s.pure_max <= 0.0001                      # „höchstens 0,0001“
    assert ev.de(s.pure_max, 5) == "0,00007"
    for seed in C.RUNS_MAIN:
        gain, _ = S.gains(D.run(seed))
        assert gain.max() <= 0.0001, seed


def test_mixing_numbers_of_runs_one_to_eight():
    o = ev.overview()
    s = ev.stats(o)
    assert len(o.gains) == 512 and s.n_mixed == 504
    assert ev.de(s.median) == "0,009"
    assert round(100 * s.share_over_clear) == 45
    assert round(100 * (1 - s.share_over_tiny)) == 24
    assert ev.de(s.largest) == "0,142" and s.largest_combo == (8, 3, 6)
    assert s.n_over_clear == 227 and s.n_over_clear_seat1 == 227
    assert ev.de(float(o.gains[:, 1:].max())) == "0,005"               # Sitz 2 und 3 nie mehr als 0,005
    assert float(o.gains[:, 1:].max()) <= 0.005


def test_shares_of_the_overview_chart():
    o = ev.overview()
    assert ev.shares(o.largest) == pytest.approx([128 / 512, 157 / 512, 115 / 512, 80 / 512, 32 / 512])
    assert sum(ev.shares(o.largest)) == pytest.approx(1.0)


def test_other_groups_of_eight_runs():
    rows = ev.group_stats()
    assert len(rows) == 6 and [g[0] for g in C.RUN_GROUPS] == [1, 9, 17, 25, 33, 41]
    assert ev.de(min(r.median for r in rows)) == "0,008" and ev.de(max(r.median for r in rows)) == "0,015"
    assert round(100 * min(r.share_over_clear for r in rows)) == 40 and round(100 * max(r.share_over_clear for r in rows)) == 54
    assert ev.de(min(r.largest for r in rows)) == "0,094" and ev.de(max(r.largest for r in rows)) == "0,146"
    for r in rows:
        assert r.n_over_clear_seat1 == r.n_over_clear > 0
        assert r.pure_max <= 0.00015


def test_two_player_numbers():
    t = ev.two_stats()
    assert t.n_pure == 8 and t.n_mixed == 56 and len(t.all_gains) == 64
    assert t.pure_max <= 0.0003 and t.mixed_max <= 0.0003
    assert ev.de(t.pure_max, 5) == "0,00026" and ev.de(t.mixed_max, 5) == "0,00027"    # im Plan-Abschnitt der README
    assert t.bound_slack >= -1e-12
    assert ev.shares(t.all_gains) == [1.0, 0.0, 0.0, 0.0, 0.0]


def test_seat_one_practically_never_opens_with_a_bet():
    params = [ev.run_params(seed) for seed in C.RUNS_MAIN]
    assert max(p.open_bet for p in params) < 0.001                                     # „weniger als 0,1 %“


def test_the_window_explains_the_gain_of_seat_one():
    e = ev.explanation()
    assert (e.n_over_clear, e.n_outside, e.n_bluff, e.n_value) == (227, 227, 176, 51)
    assert 0.007 < e.max_error <= 0.008                               # App rundet auf: „höchstens 0,008“
    assert e.max_gain_inside <= 0.004 and ev.de(e.max_gain_inside) == "0,004"


def test_the_window_holds_in_every_group_of_eight_runs():
    for group in C.RUN_GROUPS:
        e = ev.explanation(group)
        assert e.n_outside == e.n_over_clear > 0, group
        assert e.max_error <= 0.009, group


def test_readme_error_bound_over_all_512_combinations():
    assert max(ev.explanation(g).max_error for g in C.RUN_GROUPS[:1]) <= 0.008


@pytest.mark.parametrize("b11,b21", [("0", "0"), ("1/16", "3/16"), ("1/4", "1/4")])
def test_window_formula_is_exact_for_family_members(b11, b21):
    """Strategien der Familie mit c11 = 0, nur b32 und c33 verschoben: Gewinn unter dem Fenster (1 − 2 s)/6, darüber (s − Obergrenze)/12."""
    from fractions import Fraction as F

    b11, b21 = F(b11), F(b21)
    upper = F(1, 2) + F(3, 4) * (b11 + b21) + max(b11, b21) / 4
    for b32, c33 in ((F(0), F(1, 8)), (F(1, 8), F(1, 8)), (F(1, 4), F(1, 4)), (F(1, 2), F(1, 4)), (F(3, 4), F(3, 4)), (F(1), F(1))):
        q = M.family(b11, b21, F(1, 4))
        q[S.index(3, "b")], q[S.index(3, "bp")] = b32, c33
        values = S.values_exact(q)
        gain = S.best_response_exact(q, 0) - values[0]
        s = b32 + c33
        assert float(gain) == pytest.approx(ev.predicted_gain(float(s), float(upper)), abs=1e-12), (b32, c33)


def test_the_runs_split_the_sum_very_differently():
    b32 = [ev.run_params(seed).b32 for seed in C.RUNS_MAIN]
    assert ev.de(min(b32), 2) == "0,00" and ev.de(max(b32), 2) == "0,46"


def test_runs_lie_in_the_source_family():
    params = [ev.run_params(seed) for seed in C.RUNS_MAIN]
    assert all(ev.in_source_family(p, 0.01) for p in params)
    assert sorted(p.seed for p in params if abs(p.c11) <= 0.011) == [1, 2, 5, 6]
    assert sorted(p.seed for p in params if abs(p.c11 - 0.5) <= 0.011) == [3, 4, 7, 8]
    assert max(p.value_formula_error for p in params) <= 0.0001


def test_values_of_the_runs():
    values = [ev.run_params(seed).values for seed in C.RUNS_MAIN]
    seat1, seat2, seat3 = ([v[i] for v in values] for i in range(3))
    assert ev.de(min(seat3)) == "0,044" and ev.de(max(seat3)) == "0,049"
    assert ev.de(min(seat1)) == "-0,028" and ev.de(max(seat1)) == "-0,023"
    assert all(ev.de(v) == "-0,021" for v in seat2)
    assert seat2 == pytest.approx([-1 / 48] * 8, abs=1e-4)


def test_source_table_four():
    from fractions import Fraction as F

    values, gains = M.table_four_gains()
    assert values == [F(-1, 48), F(-1, 32), F(5, 96)]
    assert gains == [F(1, 12), F(1, 96), F(0)]
    assert [(card, k, old, new, gain) for card, k, old, new, gain in M.single_moves(0)] == [(1, 1, 0, 1, F(1, 24)), (2, 1, 0, 1, F(1, 24))]
    q = M.table_four()
    assert q[S.index(3, "b")] == 0 and q[S.index(3, "bp")] == F(1, 4)
    assert (1 - 2 * F(1, 4)) / 6 == F(1, 12)
    assert gains[1] == F(1, 24) * F(1, 4)                              # κ·β mit β = 1/4


def test_default_mix_and_the_largest_mix():
    assert ev.de(max(ev.analyse(ev.Settings(1, 2, 3)).gains)) == "0,004"
    assert ev.de(max(ev.analyse(ev.Settings(8, 3, 6)).gains)) == "0,142"
    assert max(ev.analyse(ev.Settings(1, 1, 1)).gains) <= 0.0001
    assert ev.analyse(ev.Settings(1, 2, 3)).gains[0] < ev.stats(ev.overview()).median


def test_readme_table_numbers_are_the_ones_tested_here():
    """Die README nennt die gemessenen Zahlen wörtlich: ein vertippter Wert fällt hier auf."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in ("0,0001", "0,009", "45 %", "24 %", "0,142", "227", "0,005", "0,008 bis 0,015", "40 % und 54 %", "0,094 bis 0,146", "0,0003", "unter 0,1 %",
                   "176 darunter", "51 darüber", "0,008 ab", "0,004", "0,044 und 0,049", "−0,028 und −0,023", "1/12", "1/96"):
        assert needle in text, needle


def test_readme_names_the_number_of_tests():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"Testzahl: (\d+)", text)
    assert m
    import subprocess
    import sys

    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")], capture_output=True, text=True, cwd=ROOT).stdout
    total = int(re.search(r"(\d+) tests? collected", out).group(1))
    assert int(m.group(1)) == total
