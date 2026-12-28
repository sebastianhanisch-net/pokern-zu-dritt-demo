"""Die vorgerechneten Läufe aus data/tables.json (erzeugt von tools/make_grid.py)."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

DATA_FILE = Path(__file__).resolve().parent / "data" / "tables.json"


@lru_cache(maxsize=1)
def _load() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def steps() -> int:
    return _load()["steps"]


def seeds() -> tuple[int, ...]:
    return tuple(sorted(int(s) for s in _load()["three"]))


def run(seed: int) -> np.ndarray:
    """Durchschnittsstrategie (48 Zahlen) des Laufs mit diesem Zufalls-Seed, zu dritt."""
    return np.array(_load()["three"][str(seed)])


def runs(seed_list) -> np.ndarray:
    return np.stack([run(s) for s in seed_list])


def run_two(seed: int) -> list[float]:
    """Durchschnittsstrategie (12 Zahlen) zu zweit."""
    return list(_load()["two"][str(seed)])
