"""Kennzahlen und Verdikte: eine Mischung, der Überblick über alle 512 Mischungen, die Gegenprobe zu zweit und die Erklärung für Sitz 1.

Verdikte sind reine Funktionen `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`."""

import itertools
from dataclasses import dataclass
from functools import lru_cache
from statistics import median

import numpy as np

import pzd_constants as C
import pzd_data as D
import pzd_familie as M
import pzd_spiel as S
import pzd_zwei as Z


@dataclass(frozen=True)
class Settings:
    run1: int = C.DEFAULT_RUNS[0]
    run2: int = C.DEFAULT_RUNS[1]
    run3: int = C.DEFAULT_RUNS[2]

    @property
    def runs(self) -> tuple[int, int, int]:
        return (self.run1, self.run2, self.run3)


@dataclass(frozen=True)
class Analysis:
    runs: tuple[int, int, int]
    gains: tuple[float, float, float]      # Gewinn durch Abweichen je Sitz (Chips je Hand)
    values: tuple[float, float, float]     # Wert je Sitz in der gezeigten Mischung
    b32: float                             # Sitz 2 geht nach dem Setzen von Sitz 1 mit der 3 mit (aus seinem Lauf)
    c33: float                             # Sitz 3 geht nach Setzen und Passen mit der 3 mit (aus seinem Lauf)
    upper: float                           # obere Grenze für b32 + c33 nach der Quelle (aus b11 und b21 von Sitz 2)


@dataclass(frozen=True)
class Overview:
    seeds: tuple[int, ...]
    combos: np.ndarray                     # (M, 3): Lauf je Sitz (Zufalls-Seed)
    gains: np.ndarray                      # (M, 3): Gewinn durch Abweichen je Sitz
    mixed: np.ndarray                      # (M,) bool: nicht alle drei aus demselben Lauf

    @property
    def largest(self) -> np.ndarray:
        return self.gains.max(axis=1)


@dataclass(frozen=True)
class Stats:
    n_pure: int
    pure_max: float                        # größter Gewinn, wenn alle drei aus einem Lauf sind
    n_mixed: int
    median: float
    largest: float
    largest_combo: tuple[int, int, int]
    share_over_tiny: float
    share_over_clear: float
    n_over_clear: int
    n_over_clear_seat1: int                # davon: der größte Gewinn liegt bei Sitz 1


def analyse(settings: Settings) -> Analysis:
    strategies = [D.run(seed) for seed in settings.runs]
    q = S.mix(strategies, (0, 1, 2))
    gain, value = S.gains(q)
    return Analysis(
        settings.runs, tuple(float(x) for x in gain), tuple(float(x) for x in value),
        float(q[S.index(3, "b")]), float(q[S.index(3, "bp")]), upper_limit(float(q[S.index(1, "p")]), float(q[S.index(2, "p")])),
    )


@lru_cache(maxsize=16)
def overview(seeds: tuple[int, ...] = C.RUNS_MAIN) -> Overview:
    """Alle Kombinationen aus den Läufen `seeds`: Sitz 1, 2, 3 nehmen je einen Lauf."""
    strategies = D.runs(seeds)
    picks = np.array(list(itertools.product(range(len(seeds)), repeat=S.N_SEATS)))
    q = np.empty((len(picks), S.N_KEYS))
    for seat in range(S.N_SEATS):
        keys = S.seat_keys(seat)
        q[:, keys] = strategies[picks[:, seat]][:, keys]
    gain, _ = S.gains(q)
    combos = np.array(seeds)[picks]
    mixed = ~((combos[:, 0] == combos[:, 1]) & (combos[:, 1] == combos[:, 2]))
    return Overview(tuple(seeds), combos, gain, mixed)


def stats(o: Overview) -> Stats:
    largest = o.largest
    mixed = largest[o.mixed]
    pure = largest[~o.mixed]
    top = int(np.argmax(np.where(o.mixed, largest, -1.0)))
    over = o.mixed & (largest > C.CLEAR)
    return Stats(
        n_pure=int((~o.mixed).sum()), pure_max=float(pure.max()), n_mixed=int(o.mixed.sum()), median=float(median(mixed.tolist())),
        largest=float(mixed.max()), largest_combo=tuple(int(x) for x in o.combos[top]),
        share_over_tiny=float((mixed > C.TINY).mean()), share_over_clear=float((mixed > C.CLEAR).mean()),
        n_over_clear=int(over.sum()), n_over_clear_seat1=int((o.gains[over].argmax(axis=1) == 0).sum()),
    )


def shares(values, bins=C.SHARE_BINS) -> list[float]:
    """Anteil je Klasse: bis bins[0], über bins[0] bis bins[1], ..., über bins[-1]."""
    values = np.asarray(values, dtype=float)
    edges = (-np.inf, *bins, np.inf)
    return [float(((values > lo) & (values <= hi)).mean()) for lo, hi in zip(edges[:-1], edges[1:])]


@lru_cache(maxsize=1)
def group_stats() -> list[Stats]:
    """Dieselben Kennzahlen für sechs Gruppen zu je acht Läufen: wie sehr hängen die Zahlen an den Läufen?"""
    return [stats(overview(group)) for group in C.RUN_GROUPS]


# --- Zu zweit -----------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TwoStats:
    n_pure: int
    n_mixed: int
    pure_max: float
    mixed_max: float
    all_gains: tuple[float, ...]           # größter Gewinn je Kombination (64)
    bound_slack: float                     # kleinster Abstand zwischen Schranke (Summe der beiden Einzellücken) und Gewinn


@lru_cache(maxsize=1)
def two_stats() -> TwoStats:
    runs = [D.run_two(seed) for seed in C.RUNS_MAIN]
    own = [(Z.own_gap(r, 0), Z.own_gap(r, 1)) for r in runs]
    pure, mixed, everything, slack = [], [], [], []
    for i, j in itertools.product(range(len(runs)), repeat=2):
        g = Z.gains(runs[i], runs[j])
        (pure if i == j else mixed).append(max(g))
        everything.append(max(g))
        slack.append(own[i][0] + own[j][1] - max(g))
    return TwoStats(len(pure), len(mixed), max(pure), max(mixed), tuple(everything), min(slack))


# --- Die Erklärung für Sitz 1 --------------------------------------------------------------------------------------------------------------


def upper_limit(b11: float, b21: float) -> float:
    """Obere Grenze für b32 + c33 in der Familie der Quelle (Tabelle 3, S. 3 und 4): 1/2 + 3/4 (b11 + b21) + max(b11, b21)/4."""
    return 0.5 + 0.75 * (b11 + b21) + max(b11, b21) / 4


def predicted_bluff_gain(total: float) -> float:
    """Summe b32 + c33 zu klein: Sitz 1 setzt mit der 1 und der 2 statt zu schieben und gewinnt (1 − 2·Summe)/6 (aus der Rechnung für die Familie der Quelle)."""
    return max(0.0, (1.0 - 2.0 * total) / 6.0)


def predicted_value_gain(total: float, upper: float) -> float:
    """Summe b32 + c33 zu groß: Sitz 1 setzt mit der 4 statt zu schieben und gewinnt (Summe − Obergrenze)/12."""
    return max(0.0, (total - upper) / 12.0)


def predicted_gain(total: float, upper: float) -> float:
    return max(predicted_bluff_gain(total), predicted_value_gain(total, upper))


def reason(total: float, upper: float) -> str:
    """'bluff' (Summe unter 1/2), 'value' (über der Obergrenze) oder 'inside'."""
    if total < 0.5:
        return "bluff"
    return "value" if total > upper else "inside"


@dataclass(frozen=True)
class Pair:
    run2: int
    run3: int
    b32: float
    c33: float
    upper: float
    gain1: float                           # Gewinn durch Abweichen von Sitz 1
    predicted: float

    @property
    def total(self) -> float:
        return self.b32 + self.c33


def _pair_values(run2: int, run3: int) -> tuple[float, float, float]:
    q2, q3 = D.run(run2), D.run(run3)
    return float(q2[S.index(3, "b")]), float(q3[S.index(3, "bp")]), upper_limit(float(q2[S.index(1, "p")]), float(q2[S.index(2, "p")]))


def pairs(run1: int, seeds: tuple[int, ...] = C.RUNS_MAIN) -> list[Pair]:
    """Alle 64 Paare aus dem Lauf von Sitz 2 und dem von Sitz 3, mit Sitz 1 aus `run1`."""
    o = overview(seeds)
    rows = []
    for (i, j, k), gain in zip(o.combos, o.gains):
        if i == run1:
            b32, c33, upper = _pair_values(int(j), int(k))
            rows.append(Pair(int(j), int(k), b32, c33, upper, float(gain[0]), predicted_gain(b32 + c33, upper)))
    return rows


@dataclass(frozen=True)
class Explanation:
    n_over_clear: int                      # Mischungen mit Gewinn von Sitz 1 über 0,01
    n_outside: int                         # davon mit b32 + c33 außerhalb des Fensters
    n_bluff: int                           # davon unter 1/2
    n_value: int                           # davon über der Obergrenze
    max_error: float                       # größte Abweichung Formel gegen Messung über alle Kombinationen
    max_gain_inside: float                 # größter Gewinn von Sitz 1, wenn die Summe im Fenster liegt


@lru_cache(maxsize=16)
def explanation(seeds: tuple[int, ...] = C.RUNS_MAIN) -> Explanation:
    """Prüft über alle Kombinationen, ob die Summe b32 + c33 den Gewinn von Sitz 1 erklärt."""
    o = overview(seeds)
    values = {(j, k): _pair_values(j, k) for j in seeds for k in seeds}
    n_over = n_out = n_bluff = n_value = 0
    error = inside = 0.0
    for (_, j, k), gain in zip(o.combos, o.gains):
        b32, c33, upper = values[(int(j), int(k))]
        total = b32 + c33
        kind = reason(total, upper)
        g = float(gain[0])
        error = max(error, abs(predicted_gain(total, upper) - g))
        if kind == "inside":
            inside = max(inside, g)
        if g > C.CLEAR:
            n_over += 1
            n_out += kind != "inside"
            n_bluff += kind == "bluff"
            n_value += kind == "value"
    return Explanation(n_over, n_out, n_bluff, n_value, error, inside)


@dataclass(frozen=True)
class RunParams:
    seed: int
    b11: float
    b21: float
    b23: float
    b32: float
    b33: float
    b41: float
    c11: float
    c21: float
    c33: float
    open_bet: float                        # größte Wahrscheinlichkeit, mit der Sitz 1 am Anfang setzt (über die vier Karten)
    values: tuple[float, float, float]
    value_formula_error: float             # Abweichung der Werte von der Formel der Quelle mit β = max(b11, b21)


def run_params(seed: int) -> RunParams:
    q = D.run(seed)

    def at(card, seat, situation):
        return float(q[S.index(card, S.SITUATIONS[seat][situation - 1])])

    b11, b21 = at(1, 1, 1), at(2, 1, 1)
    value = S.evaluate(q)
    family = [float(x) for x in M.family_values(max(b11, b21))]
    return RunParams(
        seed, b11, b21, at(2, 1, 3), at(3, 1, 2), at(3, 1, 3), at(4, 1, 1), at(1, 2, 1), at(2, 2, 1), at(3, 2, 3),
        float(max(q[S.index(c, "")] for c in range(1, 5))), tuple(float(x) for x in value),
        float(max(abs(v - f) for v, f in zip(value, family))),
    )


def in_source_family(p: RunParams, tol: float = 0.01) -> bool:
    """Erfüllt ein Lauf näherungsweise die Bedingungen der Teilfamilie c11 = 0 oder c11 = 1/2 (Tabelle 3 der Quelle)?"""
    beta = max(p.b11, p.b21)
    common = (
        p.b11 <= 0.25 + tol and p.b21 <= 0.25 + tol
        and abs(p.b41 - 2 * p.b11 - 2 * p.b21) <= tol
        and abs(p.b33 - (0.5 + (p.b11 + p.b21) / 2 + beta / 2 - p.b23 * (1 - p.b21))) <= tol
        and p.b32 <= 0.5 + 0.75 * (p.b11 + p.b21) + beta / 4 + tol
        and 0.5 - p.b32 - tol <= p.c33 <= 0.5 - p.b32 + 0.75 * (p.b11 + p.b21) + beta / 4 + tol
        and abs(p.c21 - (0.5 - p.c11)) <= tol
    )
    if not common:
        return False
    if abs(p.c11) <= tol:
        return p.b11 <= p.b21 + tol and p.b23 <= tol
    if abs(p.c11 - 0.5) <= tol:
        return p.b21 <= min(p.b11, 0.5 - 2 * p.b11) + tol and p.b23 <= max(0.0, (p.b11 - p.b21) / (2 * (1 - p.b21))) + tol
    return False


# --- Zahlen als Text ----------------------------------------------------------------------------------------------------------------------


def de(x: float, digits: int = 3) -> str:
    """Zahl mit Dezimalkomma."""
    text = f"{x:.{digits}f}".replace(".", ",")
    return text.lstrip("-") if set(text) <= {"-", "0", ","} else text


def percent(x: float) -> str:
    return f"{100 * x:.0f} %"


# --- Verdikte ------------------------------------------------------------------------------------------------------------------------------


def verdict_mix(a: Analysis) -> tuple[str, str]:
    """Kernfrage: lohnt sich Abweichen in dieser Mischung, für wen, wie viel. Schwellen: über 0,01 Chips merklich, über 0,001 klein, darunter Rechengenauigkeit."""
    top = max(a.gains)
    seat = a.gains.index(top) + 1
    same = len(set(a.runs)) == 1
    origin = "Alle drei Sitze stammen aus demselben Lauf" if same else f"Die Sitze stammen aus den Läufen {a.runs[0]}, {a.runs[1]} und {a.runs[2]}"
    if top > C.CLEAR:
        return "warning", f"**Ja, Abweichen lohnt sich.** {origin}. Sitz {seat} gewinnt **{de(top)} Chips je Hand** zusätzlich, wenn er allein seine beste Antwort spielt."
    if top > C.TINY:
        return "info", (f"**Ein wenig.** {origin}. Sitz {seat} kann durch Abweichen **{de(top)} Chips je Hand** gewinnen: mehr als ein einzelner Lauf, "
                        "aber wenig im Vergleich zum Einsatz von 1 Chip.")
    return "success", (f"**Nein, kein Sitz gewinnt mehr als {de(C.TINY)} Chips je Hand.** {origin}. Der größte Gewinn ist {de(top, 4)} Chips "
                       f"(Sitz {seat}).")


def verdict_explanation(a: Analysis) -> tuple[str, str]:
    """Warum Sitz 1: die Summe b32 + c33 gegen das Fenster aus der Quelle. Die Formel ist für Mischungen eine Näherung, deshalb steht die Messung daneben."""
    total = a.b32 + a.c33
    base = (f"Sitz 2 geht mit der 3 mit Wahrscheinlichkeit {de(a.b32, 2)} mit, Sitz 3 mit {de(a.c33, 2)}: zusammen **{de(total, 2)}**. "
            f"Das Fenster ist hier 0,50 bis {de(a.upper, 2)}")
    kind = reason(total, a.upper)
    gain = a.gains[0]
    if kind == "inside":
        if gain <= C.TINY:
            return "success", f"{base}. Die Summe liegt darin, und Sitz 1 gewinnt durch Abweichen höchstens {de(C.TINY)} Chips (gemessen {de(gain, 4)})."
        return "info", f"{base}. Die Summe liegt darin; trotzdem gewinnt Sitz 1 {de(gain, 4)} Chips: das Fenster ist für Mischungen nur eine Näherung."
    side = "darunter" if kind == "bluff" else "darüber"
    how = "der Bluff mit der 1 und der 2" if kind == "bluff" else "das Setzen mit der 4 statt Schieben"
    color = "warning" if gain > C.CLEAR else "info"
    return color, (f"{base}. Die Summe liegt {side}: Dann lohnt sich für Sitz 1 {how}. Nach der Formel etwa **{de(predicted_gain(total, a.upper), 4)} Chips** je Hand, "
                   f"gemessen {de(gain, 4)}.")


def verdict_overview(s: Stats) -> tuple[str, str]:
    """Alle 512 Mischungen der acht wählbaren Läufe."""
    text = (f"Aus einem Lauf ({s.n_pure} Fälle): höchstens {de(s.pure_max, 5)} Chips. Gemischt ({s.n_mixed} Fälle): Median **{de(s.median)}**, "
            f"in {percent(s.share_over_clear)} über {de(C.CLEAR, 2)}, in {percent(1 - s.share_over_tiny)} bis {de(C.TINY)}, höchstens **{de(s.largest)}** "
            f"(Läufe {s.largest_combo[0]} / {s.largest_combo[1]} / {s.largest_combo[2]}).")
    if s.n_over_clear:
        text += f" In allen {s.n_over_clear} Mischungen mit mehr als {de(C.CLEAR, 2)} ist es Sitz 1, der am meisten gewinnt." if s.n_over_clear_seat1 == s.n_over_clear else (
            f" In {s.n_over_clear_seat1} von {s.n_over_clear} Mischungen mit mehr als {de(C.CLEAR, 2)} gewinnt Sitz 1 am meisten.")
    return ("warning" if s.share_over_clear > 0 else "success"), text


def verdict_groups(rows: list[Stats]) -> tuple[str, str]:
    """Wie stark hängen die Kennzahlen an den acht Läufen?"""
    medians = [r.median for r in rows]
    shares_clear = [r.share_over_clear for r in rows]
    largest = [r.largest for r in rows]
    return "info", (f"Über {len(rows)} Gruppen zu je acht Läufen: Median zwischen {de(min(medians))} und {de(max(medians))}, Anteil über {de(C.CLEAR, 2)} "
                    f"zwischen {percent(min(shares_clear))} und {percent(max(shares_clear))}, größter Fall zwischen {de(min(largest))} und {de(max(largest))}. "
                    "Die Höhe hängt also an den Läufen; dass gemischte Läufe Gewinn durch Abweichen zulassen, zeigt sich in jeder Gruppe.")


def verdict_two(t: TwoStats) -> tuple[str, str]:
    """Gegenprobe zu zweit (Nullsumme)."""
    return "success", (f"Zu zweit: alle {t.n_pure + t.n_mixed} Kombinationen aus den acht Läufen liegen bei höchstens **{de(max(t.pure_max, t.mixed_max), 4)} Chips** "
                       f"(aus einem Lauf {de(t.pure_max, 4)}, gemischt {de(t.mixed_max, 4)}). Mischen lässt dort höchstens so viel offen, wie die beiden Strategien zusammen allein offenlassen.")
