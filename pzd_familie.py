"""Der Fall aus der Quelle: die Gleichgewichtsfamilie von Szafron, Gibson und Sturtevant (AAMAS 2013), in Brüchen.

Parameter `a_jk`, `b_jk`, `c_jk` der Quelle = Wahrscheinlichkeit der aggressiven Aktion (setzen oder mitgehen) von Sitz 1, 2, 3 mit Karte j in Lage k (Tabelle 1 der Quelle;
`pzd_spiel.SITUATIONS`). Werte je Hand mit κ = 1/24: Sitz 1 −κ(1/2 + β), Sitz 2 −κ/2, Sitz 3 κ(1 + β), β = max(b11, b21) zwischen 0 und 1/4 (S. 3 und 4)."""

from fractions import Fraction as F

from pzd_spiel import N_CARDS, N_KEYS, N_SEATS, SITUATIONS, best_response_exact, index, values_exact

KAPPA = F(1, 24)


def profile(a: dict, b: dict, c: dict) -> list:
    """48 Brüche aus den Parametern je Sitz: {(Karte, Lage): Wahrscheinlichkeit}. Mit der höchsten Karte gehen alle mit (Lagen 2 bis 4); alles Übrige ist 0."""
    q = [F(0)] * N_KEYS
    for seat, params in enumerate((a, b, c)):
        for k, h in enumerate(SITUATIONS[seat], 1):
            for card in range(1, N_CARDS + 1):
                value = params.get((card, k), F(0))
                if card == N_CARDS and k >= 2:
                    value = F(1)
                q[index(card, h)] = F(value)
    return q


def family(b11, b21, b32) -> list:
    """Ein Mitglied der Teilfamilie mit c11 = 0 (Tabelle 3 der Quelle): b11 ≤ b21 ≤ 1/4 und b32 ≤ 1/2 + 3/4 (b11 + b21) + β/4."""
    b11, b21, b32 = F(b11), F(b21), F(b32)
    beta = max(b11, b21)
    a = {(3, 3): F(1, 2)}
    b = {(1, 1): b11, (2, 1): b21, (3, 2): b32, (3, 3): F(1, 2) + (b11 + b21) / 2 + beta / 2, (4, 1): 2 * b11 + 2 * b21}
    c = {(2, 1): F(1, 2), (3, 3): F(1, 2) - b32, (4, 1): F(1)}
    return profile(a, b, c)


def family_values(beta) -> list:
    return [-KAPPA * (F(1, 2) + beta), -KAPPA / 2, KAPPA * (1 + beta)]


def table_four() -> list:
    """Die Mischung aus Tabelle 4 der Quelle (S. 5): Sitz 2 und Sitz 3 spielen Strategien aus verschiedenen Gleichgewichten."""
    a = {(3, 3): F(1, 2)}
    b = {(1, 1): F(1, 4), (2, 3): F(1, 8), (3, 3): F(5, 8), (4, 1): F(1, 2)}
    c = {(2, 1): F(1, 2), (3, 3): F(1, 4), (4, 1): F(1)}
    return profile(a, b, c)


def table_four_gains() -> tuple[list, list]:
    """(Werte, Gewinn durch Abweichen je Sitz) der Mischung aus Tabelle 4, exakt."""
    q = table_four()
    values = values_exact(q)
    return values, [best_response_exact(q, s) - values[s] for s in range(N_SEATS)]


def single_moves(seat: int) -> list[tuple]:
    """Alle einzelnen Umstellungen eines Sitzes (eine Informationsmenge ganz auf 0 oder 1), die sich in Tabelle 4 lohnen: (Karte, Lage, alt, neu, Gewinn)."""
    q = table_four()
    base = values_exact(q)[seat]
    out = []
    for k, h in enumerate(SITUATIONS[seat], 1):
        for card in range(1, N_CARDS + 1):
            i = index(card, h)
            for new in (F(0), F(1)):
                changed = list(q)
                changed[i] = new
                gain = values_exact(changed)[seat] - base
                if gain > 0:
                    out.append((card, k, q[i], new, gain))
    return out
