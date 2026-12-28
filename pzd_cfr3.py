"""CFR⁺ für Kuhn-Poker zu dritt: abwechselnde Aktualisierung, gekappte Regrets, linear gewichtete Durchschnittsstrategie, Zufallsstart.

Reine Python-Schleifen mit Grundrechenarten: dieselbe Rechnung gibt auf jeder Plattform dieselben Zahlen. Der Zufallsstart sind gleichverteilte Anfangsregrets aus SplitMix64
in der Reihenfolge von `pzd_spiel.KEYS` (je Informationsmenge erst `p`, dann `b`).

Für drei Spieler gibt es keine Garantie, dass dieses Verfahren gegen ein Gleichgewicht läuft (Szafron, Gibson und Sturtevant 2013, S. 1). Ob ein Lauf nahe an einem liegt,
misst die Demo am Ende über den Gewinn durch Abweichen."""

from pzd_rng import SplitMix64
from pzd_spiel import DEALS, KEY_INDEX, KEYS, N_KEYS, payoff, terminal

STEPS = 3000


def solve(seed: int, steps: int = STEPS) -> list[float]:
    """Durchschnittsstrategie nach `steps` Schritten: 48 Wahrscheinlichkeiten für `b` (Reihenfolge wie `pzd_spiel.KEYS`)."""
    rng = SplitMix64(seed)
    reg = [[rng.uniform(), rng.uniform()] for _ in range(N_KEYS)]
    avg = [[0.0, 0.0] for _ in range(N_KEYS)]
    keys_of_seat = [[i for i in range(N_KEYS) if len(KEYS[i][1]) % 3 == p] for p in range(3)]

    # Baum einmal je Austeilung flach ablegen: innerer Knoten = (Sitz, Stelle im Strategiefeld, Kind p, Kind b), Ende = Liste der drei Gewinne.
    def build(cards, h):
        if terminal(h):
            return payoff(cards, h)
        seat = len(h) % 3
        return (seat, KEY_INDEX[(cards[seat], h)], build(cards, h + "p"), build(cards, h + "b"))

    trees = [build(cards, "") for cards in DEALS]
    chance = 1.0 / len(DEALS)

    def traverse(node, r0, r1, r2, update, weight, delta):
        if type(node) is list:
            return node[update]
        seat, k, child_p, child_b = node
        a, b = reg[k]
        a = a if a > 0.0 else 0.0
        b = b if b > 0.0 else 0.0
        q = b / (a + b) if a + b > 0 else 0.5
        p = 1 - q
        if seat == 0:
            u0 = traverse(child_p, r0 * p, r1, r2, update, weight, delta)
            u1 = traverse(child_b, r0 * q, r1, r2, update, weight, delta)
        elif seat == 1:
            u0 = traverse(child_p, r0, r1 * p, r2, update, weight, delta)
            u1 = traverse(child_b, r0, r1 * q, r2, update, weight, delta)
        else:
            u0 = traverse(child_p, r0, r1, r2 * p, update, weight, delta)
            u1 = traverse(child_b, r0, r1, r2 * q, update, weight, delta)
        v = p * u0 + q * u1
        if seat == update:
            if seat == 0:
                others, own = chance * r1 * r2, r0
            elif seat == 1:
                others, own = chance * r0 * r2, r1
            else:
                others, own = chance * r0 * r1, r2
            d, m = delta[k], avg[k]
            d[0] += others * (u0 - v)
            d[1] += others * (u1 - v)
            m[0] += weight * own * p
            m[1] += weight * own * q
        return v

    for t in range(1, steps + 1):
        for p in range(3):
            delta = [[0.0, 0.0] for _ in range(N_KEYS)]
            for tree in trees:
                traverse(tree, 1.0, 1.0, 1.0, p, t, delta)
            for k in keys_of_seat[p]:
                for a in range(2):
                    reg[k][a] = max(reg[k][a] + delta[k][a], 0.0)
    return [(a[1] / (a[0] + a[1])) if a[0] + a[1] > 0 else 0.5 for a in avg]

