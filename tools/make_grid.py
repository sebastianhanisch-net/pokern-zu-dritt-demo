"""Rechnet die Läufe vor und schreibt data/tables.json. Aufruf: python tools/make_grid.py

Drei Spieler: CFR⁺ mit den Zufalls-Seeds 1 bis 48 (acht davon sind in der App wählbar, die übrigen zeigen, wie sehr die Zahlen an den Läufen hängen).
Zu zweit: die Zufalls-Seeds 1 bis 8. Jeweils 3000 Schritte."""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pzd_cfr3  # noqa: E402
import pzd_zwei  # noqa: E402

SEEDS = range(1, 49)
SEEDS_TWO = range(1, 9)


def main():
    t0 = time.time()
    three = {}
    for seed in SEEDS:
        three[str(seed)] = pzd_cfr3.solve(seed)
        print(f"Drei Spieler, Zufalls-Seed {seed}: {time.time() - t0:.0f} s", flush=True)
    two = {str(seed): pzd_zwei.solve(seed) for seed in SEEDS_TWO}
    out = ROOT / "data" / "tables.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"steps": pzd_cfr3.STEPS, "three": three, "two": two}, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {out} nach {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
