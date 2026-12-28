"""Orakel: dieselben Größen auf einem anderen Rechenweg (eigene Spielregeln, eigene Rekursion, Aufzählung aller reinen Strategien, Brüche).

Der Weg hier benutzt aus der Demo nur die Reihenfolge der 48 Informationsmengen (`pzd_spiel.KEYS`), nie deren Auszahlungen, Baum oder Bewertung."""

import itertools
import random
from fractions import Fraction as F

import numpy as np
import pytest

import pzd_cfr3
import pzd_data as D
import pzd_familie as M
import pzd_spiel as S
import pzd_zwei as Z
from pzd_rng import SplitMix64

DEALS = list(itertools.permutations(range(4), 3))


def done(h):
    """Spielende: dreimal geschoben, oder nach dem ersten Setzen hat jeder der anderen beiden geantwortet."""
    first = h.find("b")
    return len(h) == 3 if first < 0 else len(h) == first + 3


def won(cards, h):
    """Gewinn je Sitz, unabhängig geschrieben: Einsätze mitzählen, im Spiel ist, wer nicht gepasst hat."""
    paid = [1, 1, 1]
    inside = [True, True, True]
    bet = False
    for turn, action in enumerate(h):
        who = turn % 3
        if action == "b":
            paid[who] += 1
            if not bet:
                bet = True
                inside = [False, False, False]
            inside[who] = True
    best = max((s for s in range(3) if inside[s]), key=lambda s: cards[s])
    return [sum(paid) - paid[s] if s == best else -paid[s] for s in range(3)]


def value_of(q, cards, h=""):
    """Erwartete Gewinne ab Verlauf h; q: Wörterbuch (Karte, Verlauf) -> Wahrscheinlichkeit für b."""
    if done(h):
        return won(cards, h)
    p = q[(cards[len(h) % 3], h)]
    a, b = value_of(q, cards, h + "p"), value_of(q, cards, h + "b")
    return [(1 - p) * x + p * y for x, y in zip(a, b)]


def total(q):
    rows = [value_of(q, d) for d in DEALS]
    return [sum(r[i] for r in rows) / len(DEALS) for i in range(3)]


def as_dict(vector):
    return {key: float(vector[i]) for i, key in enumerate(S.KEYS)}


def best_pure(q, seat):
    """Beste Antwort durch Aufzählen aller 2**16 reinen Strategien des Sitzes."""
    keys = [key for key in S.KEYS if len(key[1]) % 3 == seat]
    bit = {k: i for i, k in enumerate(keys)}
    pure = np.arange(1 << 16, dtype=np.int64)
    weight: dict = {}
    for d in DEALS:
        stack = [("", 1.0 / len(DEALS), 0, 0)]
        while stack:
            h, reach, mask, want = stack.pop()
            if done(h):
                weight[(mask, want)] = weight.get((mask, want), 0.0) + reach * won(d, h)[seat]
                continue
            who = len(h) % 3
            key = (d[who], h)
            for a, ch in enumerate("pb"):
                if who == seat:
                    b = 1 << bit[key]
                    stack.append((h + ch, reach, mask | b, want | b * a))
                else:
                    pr = q[key] if a else 1 - q[key]
                    stack.append((h + ch, reach * pr, mask, want))
    result = np.zeros(1 << 16)
    for (mask, want), w in weight.items():
        result += w * ((pure & mask) == want)
    return float(result.max())


def random_profile(seed):
    rng = random.Random(seed)
    return np.array([rng.choice([0.0, 1.0, rng.random()]) for _ in range(S.N_KEYS)])


def test_rules_match_the_hand_cases():
    assert won((3, 2, 1), "ppp") == [2, -1, -1]          # alle schieben: höchste Karte gewinnt 3, Einsatz 1
    assert won((0, 1, 2), "bpp") == [2, -1, -1]          # Sitz 1 setzt, beide passen
    assert won((0, 1, 2), "bbb") == [-2, -2, 4]
    assert won((3, 0, 1), "ppbpp") == [-1, -1, 2]         # Sitz 3 setzt, beide passen


def test_payoff_of_the_demo_matches_the_independent_rules():
    for d in DEALS:
        for h in S.ENDS:
            assert S.payoff(d, h) == won(d, h), (d, h)


def test_evaluation_matches_the_recursion_on_random_profiles():
    for seed in range(25):
        q = random_profile(seed)
        assert np.allclose(S.evaluate(q), total(as_dict(q)), atol=1e-12), seed


@pytest.mark.parametrize("seed", range(6))
def test_best_response_matches_the_enumeration_of_all_pure_strategies(seed):
    q = random_profile(100 + seed)
    d = as_dict(q)
    for seat in range(3):
        best = S.evaluate(S.best_response(q, seat))[seat]
        assert best == pytest.approx(best_pure(d, seat), abs=1e-12), seat


def test_best_response_matches_the_enumeration_on_the_largest_mix():
    q = S.mix([D.run(s) for s in (8, 3, 6)], (0, 1, 2))
    gain, value = S.gains(q)
    for seat in range(3):
        assert gain[seat] == pytest.approx(best_pure(as_dict(q), seat) - value[seat], abs=1e-12)


def test_batched_evaluation_matches_single_evaluation():
    many = np.stack([random_profile(s) for s in range(7)])
    gain, value = S.gains(many)
    for i, q in enumerate(many):
        g, v = S.gains(q)
        assert np.allclose(g, gain[i]) and np.allclose(v, value[i])


def test_source_family_points_have_no_gain_and_the_formula_values():
    for b11, b21, b32 in ((0, 0, F(1, 4)), (F(1, 8), F(1, 8), 0), (F(1, 4), F(1, 4), F(1, 2)), (0, F(1, 4), F(1, 8))):
        q = M.family(b11, b21, b32)
        beta = max(F(b11), F(b21))
        values = S.values_exact(q)
        assert values == M.family_values(beta), (b11, b21, b32)
        assert [S.best_response_exact(q, s) - values[s] for s in range(3)] == [0, 0, 0]
        assert np.allclose(S.gains(np.array([float(x) for x in q]))[0], 0.0, atol=1e-12)


def test_the_bluff_gain_formula_of_the_source_holds_exactly_for_family_members():
    """Setzen mit der 1 oder 2 statt schieben bringt Sitz 1 genau κ (2 − 4 (b32 + c33)) = (1 − 2 s) / 12 je Karte."""
    for i in range(9):
        for j in range(9):
            q = M.family(F(1, 8), F(1, 8), F(1, 4))
            b32, c33 = F(i, 8), F(j, 8)
            q[S.index(3, "b")], q[S.index(3, "bp")] = b32, c33
            base = S.values_exact(q)[0]
            for card in (1, 2):
                changed = list(q)
                changed[S.index(card, "")] = F(1)
                assert S.values_exact(changed)[0] - base == (1 - 2 * (b32 + c33)) / 12


def test_values_sum_to_zero():
    for seed in range(10):
        assert S.evaluate(random_profile(seed)).sum() == pytest.approx(0.0, abs=1e-12)


def _cfr_independent(seed, steps, F=F):
    """CFR⁺ mit denselben Anfangsregrets, unabhängig geschrieben (Austeilungen in einem Durchlauf, erst dann aktualisieren). F: Zahlentyp (Brüche oder float)."""
    rng = SplitMix64(seed)
    regret = {key: [F(rng.uniform()), F(rng.uniform())] for key in S.KEYS}
    average = {key: [F(0), F(0)] for key in S.KEYS}

    def policy(key):
        a, b = regret[key]
        return F(1, 2) if a + b == 0 else b / (a + b)

    for t in range(1, steps + 1):
        for seat in range(3):
            change = {key: [F(0), F(0)] for key in S.KEYS}

            def go(d, h, reach):
                if done(h):
                    return F(won(d, h)[seat])
                who = len(h) % 3
                key = (d[who], h)
                p = policy(key)
                pr = (1 - p, p)
                values = []
                for a, ch in enumerate("pb"):
                    r = list(reach)
                    r[who] *= pr[a]
                    values.append(go(d, h + ch, r))
                v = pr[0] * values[0] + pr[1] * values[1]
                if who == seat:
                    others = F(1, len(DEALS))
                    for o in range(3):
                        if o != who:
                            others *= reach[o]
                    for a in range(2):
                        change[key][a] += others * (values[a] - v)
                        average[key][a] += t * reach[who] * pr[a]
                return v

            for d in DEALS:
                go(d, "", [F(1)] * 3)
            for key in S.KEYS:
                if len(key[1]) % 3 == seat:
                    regret[key] = [max(regret[key][a] + change[key][a], F(0)) for a in range(2)]
    return [float(average[k][1] / (average[k][0] + average[k][1])) for k in S.KEYS]


def test_the_three_player_solver_matches_an_exact_reimplementation_for_one_step():
    """In Brüchen nur ein Schritt: die Nenner wachsen so schnell, dass schon zwei Schritte zu lange dauern."""
    assert np.allclose(pzd_cfr3.solve(1, 1), _cfr_independent(1, 1), atol=1e-12)


@pytest.mark.parametrize("seed", [1, 5])
def test_the_three_player_solver_matches_an_independent_reimplementation_for_twenty_steps(seed):
    assert np.allclose(pzd_cfr3.solve(seed, 20), _cfr_independent(seed, 20, F=lambda a, b=1: float(a) / b), atol=1e-9)


def test_two_player_gap_depends_only_on_the_own_strategy():
    runs = [D.run_two(s) for s in (1, 2, 3)]
    for x in runs:
        T = Z.tree()
        import pzd_strategy as P

        gaps = []
        for y in runs:
            gap1, _, _ = P.exploitability(T, Z.profile(y, x), Z.GAME_VALUE)     # Sitz 1 antwortet auf x (Sitz 2)
            gaps.append(gap1)
        assert max(gaps) - min(gaps) < 1e-15
        assert gaps[0] == pytest.approx(Z.own_gap(x, 1), abs=1e-12)


def test_two_player_mix_never_exceeds_the_sum_of_the_two_own_gaps():
    runs = [D.run_two(s) for s in range(1, 9)]
    for x, y in itertools.product(runs, repeat=2):
        bound = Z.own_gap(x, 0) + Z.own_gap(y, 1)
        assert max(Z.gains(x, y)) <= bound + 1e-12


def test_two_player_game_value_matches_the_lp():
    linprog = pytest.importorskip("scipy.optimize").linprog
    T = Z.tree()
    pure = list(itertools.product((0, 1), repeat=T.ninfo[0]))
    import pzd_strategy as P

    def st(a, b):
        return [[[1.0 - x, float(x)] for x in a], [[1.0 - x, float(x)] for x in b]]

    matrix = np.array([[P.profile_value(T, st(a, b)) for b in pure] for a in pure])
    n = len(pure)
    res = linprog(c=[0] * n + [-1], A_ub=np.hstack([-matrix.T, np.ones((len(pure), 1))]), b_ub=np.zeros(n), A_eq=[[1] * n + [0]], b_eq=[1],
                  bounds=[(0, None)] * n + [(None, None)], method="highs")
    assert res.status == 0
    assert -res.fun == pytest.approx(Z.GAME_VALUE, abs=1e-9)
