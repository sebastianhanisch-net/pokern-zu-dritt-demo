"""Gegenprobe zu zweit: Kuhn-Poker mit drei Karten, acht CFR⁺-Läufe mit Zufallsstart und alle 64 Mischungen (Code aus der Wurzeldemo, Kopien).

Eine Strategie zu zweit ist hier eine flache Liste aus 12 Zahlen: erst die 6 Informationsmengen von Sitz 1, dann die 6 von Sitz 2 (Reihenfolge des Baums), jeweils die
Wahrscheinlichkeit für „Setzen/Mitgehen“."""

from functools import lru_cache

import pzd_cfr as C
import pzd_games as G
import pzd_strategy as S
from pzd_rng import SplitMix64
from pzd_tree import build

STEPS = 3000
N_KEYS_TWO = 12
GAME_VALUE = -1.0 / 18.0        # Spielwert für Sitz 1 (in der Wurzeldemo auf vier Wegen gerechnet)


@lru_cache(maxsize=1)
def tree():
    return build(G.Kuhn(3))


def solve(seed: int, steps: int = STEPS) -> list[float]:
    """Durchschnittsstrategie eines Laufs als 12 Wahrscheinlichkeiten für die zweite Aktion."""
    T = tree()
    solver = C.CFRSolver(T, "cfrplus", init_regrets=C.random_regrets(T, SplitMix64(seed)))
    for _ in range(steps):
        solver.step()
    avg = solver.average()
    return [row[1] for p in (0, 1) for row in avg[p]]


def profile(flat_first, flat_second):
    """Verhaltensstrategie des Baums aus zwei flachen Läufen: Sitz 1 aus `flat_first`, Sitz 2 aus `flat_second`."""
    T = tree()
    rows = [flat_first[: T.ninfo[0]], flat_second[T.ninfo[0]:]]
    return [[[1.0 - q, q] for q in rows[p]] for p in (0, 1)]


def gains(first, second) -> tuple[float, float]:
    """Gewinn durch Abweichen je Sitz (Chips je Hand) für die Mischung: beste Antwort minus Wert, den der Sitz jetzt hat."""
    T = tree()
    st = profile(first, second)
    value = S.profile_value(T, st)
    b0, _ = S.best_response(T, st, 0)
    b1, _ = S.best_response(T, st, 1)
    return b0 - value, b1 + value


def own_gap(flat, seat: int) -> float:
    """Was die Strategie von `seat` allein offenlässt: Wert der besten Antwort des anderen über dessen Spielwert hinaus (hängt nur von `flat` und `seat` ab)."""
    T = tree()
    st = profile(flat, flat)
    other = 1 - seat
    best, _ = S.best_response(T, st, other)
    return best - (GAME_VALUE if other == 0 else -GAME_VALUE)
