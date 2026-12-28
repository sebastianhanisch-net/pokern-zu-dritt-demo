"""Kuhn-Poker zu dritt: Baum, Bewertung und beste Antwort (nur numpy und Standardbibliothek).

Regeln (nach Szafron, Gibson und Sturtevant 2013, S. 2): vier Karten 1 bis 4, jeder der drei Spieler bekommt eine andere, jeder zahlt 1 ein. Reihum ab Sitz 1 schiebt man
oder setzt 1. Nach einem Setzen passen die beiden anderen nacheinander oder gehen mit. Schieben alle, gewinnt die höchste Karte; sonst die höchste Karte unter denen, die im
Spiel sind.

Schreibweise: ein Verlauf ist eine Folge aus `p` (schieben oder passen) und `b` (setzen oder mitgehen). Eine **Strategie** ist ein Feld aus 48 Zahlen: je Informationsmenge
(Karte, Verlauf) die Wahrscheinlichkeit für `b`. Sitz am Zug ist `len(verlauf) % 3`; die 16 Informationsmengen eines Sitzes sind die seiner vier Verläufe mal vier Karten.
Die Zahl an Stelle `index(karte, verlauf)` gehört zum Sitz am Zug. Alle Auszahlungen sind ganze Zahlen (Chips)."""

import itertools
from fractions import Fraction

import numpy as np

N_CARDS = 4
N_SEATS = 3
DEALS = tuple(itertools.permutations(range(N_CARDS), N_SEATS))   # 24 Austeilungen, gleich wahrscheinlich


def terminal(h: str) -> bool:
    """Spiel zu Ende: nach dreimal Schieben, oder wenn nach dem ersten Setzen jeder andere einmal geantwortet hat."""
    if "b" not in h:
        return len(h) == N_SEATS
    return len(h) - h.index("b") == N_SEATS


def payoff(cards, h: str) -> list[int]:
    """Gewinn oder Verlust je Sitz in Chips am Ende eines Verlaufs."""
    put = [1, 1, 1]
    for k, a in enumerate(h):
        if a == "b":
            put[k % 3] += 1
    alive = [0, 1, 2] if "b" not in h else [k % 3 for k in range(h.index("b"), len(h)) if h[k] == "b"]
    win = max(alive, key=lambda s: cards[s])
    pot = sum(put)
    return [(pot if s == win else 0) - put[s] for s in range(3)]


def _histories() -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Alle Entscheidungsverläufe und alle Endverläufe in Vorordnung (p vor b)."""
    inner, ends = [], []

    def rec(h):
        if terminal(h):
            ends.append(h)
            return
        inner.append(h)
        rec(h + "p")
        rec(h + "b")

    rec("")
    return tuple(inner), tuple(ends)


HIST, ENDS = _histories()                       # 12 Entscheidungsverläufe, 13 Endverläufe
N_KEYS = len(HIST) * N_CARDS                    # 48 Informationsmengen
KEYS = tuple((c, h) for h in HIST for c in range(N_CARDS))
KEY_INDEX = {k: i for i, k in enumerate(KEYS)}

# Die vier Lagen je Sitz in der Nummerierung der Quelle (Szafron u. a. 2013, Tabelle 1): Lage k des Sitzes s ist SITUATIONS[s][k - 1].
SITUATIONS = (("", "ppb", "pbp", "pbb"), ("p", "b", "ppbp", "ppbb"), ("pp", "pb", "bp", "bb"))


def index(card: int, h: str) -> int:
    """Stelle der Informationsmenge (Karte 1 bis 4, Verlauf) im Strategiefeld."""
    return KEY_INDEX[(card - 1, h)]


def seat_of(h: str) -> int:
    return len(h) % 3


def seat_keys(seat: int) -> list[int]:
    """Die 16 Stellen des Strategiefelds, die Sitz `seat` (0 bis 2) gehören."""
    return [i for i, (_, h) in enumerate(KEYS) if seat_of(h) == seat]


def mix(strategies, pick) -> np.ndarray:
    """Jeder Sitz nimmt seine Informationsmengen aus einer eigenen Strategie: `pick[s]` ist die Nummer (Index in `strategies`) für Sitz s."""
    out = np.empty(N_KEYS)
    for s in range(N_SEATS):
        out[seat_keys(s)] = np.asarray(strategies[pick[s]])[seat_keys(s)]
    return out


# --- Tabellen der Endknoten für die vektorisierte Bewertung ---------------------------------------------------------------------------------

_DEPTH = 5                                       # längster Verlauf: fünf Entscheidungen
_IDX = np.full((len(DEALS) * len(ENDS), _DEPTH), N_KEYS, dtype=np.int64)   # N_KEYS = Platzhalter mit Wahrscheinlichkeit 1
_ACT = np.ones((len(DEALS) * len(ENDS), _DEPTH), dtype=bool)
_PAY = np.zeros((len(DEALS) * len(ENDS), N_SEATS))
for _d, _cards in enumerate(DEALS):
    for _e, _end in enumerate(ENDS):
        _row = _d * len(ENDS) + _e
        for _pos in range(len(_end)):
            _IDX[_row, _pos] = KEY_INDEX[(_cards[_pos % 3], _end[:_pos])]
            _ACT[_row, _pos] = _end[_pos] == "b"
        _PAY[_row] = payoff(_cards, _end)


def _batch(q) -> np.ndarray:
    q = np.asarray(q, dtype=float)
    return q[None, :] if q.ndim == 1 else q


def _factors(q) -> np.ndarray:
    """Wahrscheinlichkeit jeder Entscheidung auf jedem Weg: Feld (Zahl der Strategien, Wege, Tiefe)."""
    ones = np.ones((q.shape[0], 1))
    p = np.concatenate([q, ones], axis=1)[:, _IDX]
    return np.where(_ACT, p, 1.0 - p)


def evaluate(q) -> np.ndarray:
    """Erwarteter Gewinn je Sitz (Chips je Hand). `q`: eine Strategie (48,) oder viele (M, 48); Rückgabe (3,) bzw. (M, 3)."""
    qb = _batch(q)
    out = _factors(qb).prod(axis=2) @ _PAY / len(DEALS)
    return out[0] if np.ndim(q) == 1 else out


def best_response(q, seat: int) -> np.ndarray:
    """Beste Antwort von `seat` (0 bis 2) auf die Strategien der beiden anderen: eine oder viele Strategien mit den eigenen Stellen auf 0 oder 1.

    Je Informationsmenge die Aktion mit dem größeren kontrafaktischen Wert, von den späten Lagen zu den frühen (ein Sitz entscheidet auf jedem Weg höchstens
    zweimal). Bei Gleichstand wird geschoben oder gepasst."""
    qb = _batch(q).copy()
    lengths = sorted({len(h) for h in HIST if seat_of(h) == seat}, reverse=True)
    for length in lengths:
        for h in [x for x in HIST if seat_of(x) == seat and len(x) == length]:
            for c in range(N_CARDS):
                k = KEY_INDEX[(c, h)]
                rows = np.where((_IDX == k).any(axis=1))[0]
                if rows.size == 0:
                    continue
                idx, act = _IDX[rows], _ACT[rows]
                p = np.concatenate([qb, np.ones((qb.shape[0], 1))], axis=1)[:, idx]
                f = np.where(act, p, 1.0 - p)
                pos = np.arange(_DEPTH)
                own_before = (pos % 3 == seat) & (pos <= length)     # eigene Entscheidungen bis hier zählen nicht (kontrafaktisch)
                f[:, :, own_before] = 1.0
                weight = f.prod(axis=2) * _PAY[rows, seat][None, :]
                chose_b = act[:, length]
                qb[:, k] = (weight[:, chose_b].sum(axis=1) > weight[:, ~chose_b].sum(axis=1)).astype(float)
    return qb[0] if np.ndim(q) == 1 else qb


def gains(q) -> tuple[np.ndarray, np.ndarray]:
    """(Gewinn durch Abweichen je Sitz, Wert je Sitz): wie viel ein Sitz allein zusätzlich gewinnt, wenn er seine beste Antwort spielt und die anderen bleiben."""
    qb = _batch(q)
    value = evaluate(qb)
    gain = np.zeros_like(value)
    for s in range(N_SEATS):
        gain[:, s] = evaluate(best_response(qb, s))[:, s] - value[:, s]
    if np.ndim(q) == 1:
        return gain[0], value[0]
    return gain, value


def values_exact(q) -> list[Fraction]:
    """Werte je Sitz in Brüchen: `q` ist eine Folge aus 48 Brüchen (für den Fall aus der Quelle)."""
    total = [Fraction(0)] * N_SEATS
    for cards in DEALS:
        for end in ENDS:
            reach = Fraction(1, len(DEALS))
            for pos in range(len(end)):
                p = q[KEY_INDEX[(cards[pos % 3], end[:pos])]]
                reach *= p if end[pos] == "b" else 1 - p
            if reach:
                pay = payoff(cards, end)
                for s in range(N_SEATS):
                    total[s] += reach * pay[s]
    return total


def best_response_exact(q, seat: int) -> Fraction:
    """Wert der besten Antwort eines Sitzes in Brüchen (unabhängig von der vektorisierten Fassung, als Schleife geschrieben)."""
    cur = list(q)
    lengths = sorted({len(h) for h in HIST if seat_of(h) == seat}, reverse=True)

    def value(cards, h):
        if terminal(h):
            return payoff(cards, h)[seat]
        p = cur[KEY_INDEX[(cards[seat_of(h)], h)]]
        return (1 - p) * value(cards, h + "p") + p * value(cards, h + "b")

    for length in lengths:
        for h in [x for x in HIST if seat_of(x) == seat and len(x) == length]:
            for c in range(N_CARDS):
                cf = [Fraction(0), Fraction(0)]
                for cards in DEALS:
                    if cards[seat] != c:
                        continue
                    reach = Fraction(1, len(DEALS))
                    for pos in range(len(h)):
                        if pos % 3 != seat:
                            p = cur[KEY_INDEX[(cards[pos % 3], h[:pos])]]
                            reach *= p if h[pos] == "b" else 1 - p
                    for a, ch in enumerate("pb"):
                        cf[a] += reach * value(cards, h + ch)
                cur[KEY_INDEX[(c, h)]] = Fraction(int(cf[1] > cf[0]))
    return values_exact(cur)[seat]
