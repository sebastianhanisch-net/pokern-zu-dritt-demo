"""Konstanten: Regler-Grenzen, Schwellen, Farben und Presets.

Rechenaufwand: die Läufe sind vorgerechnet (data/tables.json). Zur Laufzeit werden 512 Mischungen (dritt) und 64 (zu zweit) bewertet, unter einer Sekunde."""

RUN_MIN, RUN_MAX = 1, 8                              # wählbare Läufe (Zufalls-Seed 1 bis 8)
DEFAULT_RUNS = (1, 2, 3)
RUNS_MAIN = tuple(range(RUN_MIN, RUN_MAX + 1))
RUN_GROUPS = tuple(tuple(range(a, a + 8)) for a in range(1, 48, 8))   # sechs Gruppen zu je acht Läufen (1 bis 8, 9 bis 16, ...)

# Schwellen für den Gewinn durch Abweichen (Chips je Hand, Einsatz 1)
TINY = 0.001                                          # darunter: in der Nähe dessen, was ein einzelner Lauf offenlässt (höchstens 0,0001)
CLEAR = 0.01                                          # darüber: merklich
SHARE_BINS = (TINY, CLEAR, 0.05, 0.1)                 # Klassengrenzen des Überblicks

COLOR_SEATS = ("#4c78a8", "#e8a838", "#2F6B65")
COLOR_LOSS = "#d62728"
COLOR_NEUTRAL = "rgba(150,150,150,0.55)"

PRESETS = {
    "Beispiel gemischt (1 / 2 / 3)": {"r1": 1, "r2": 2, "r3": 3},
    "Ein Lauf für alle (1 / 1 / 1)": {"r1": 1, "r2": 1, "r3": 1},
    "Größter gemessener Fall (8 / 3 / 6)": {"r1": 8, "r2": 3, "r3": 6},
}
PRESET_HELP = {
    "Beispiel gemischt (1 / 2 / 3)": "Sitz 1 aus Lauf 1, Sitz 2 aus Lauf 2, Sitz 3 aus Lauf 3: Sitz 1 gewinnt durch Abweichen rund 0,004 Chips je Hand, ein kleiner Wert. Er liegt unter dem Median der 504 gemischten Fälle (0,009).",
    "Ein Lauf für alle (1 / 1 / 1)": "Alle drei Sitze aus demselben Lauf: der Gewinn durch Abweichen ist bei jedem Sitz höchstens 0,0001 Chips je Hand, das ist der Rest, den das Verfahren nach 3000 Schritten offenlässt.",
    "Größter gemessener Fall (8 / 3 / 6)": "Unter den 512 Kombinationen der acht Läufe die größte: Sitz 1 gewinnt durch Abweichen rund 0,142 Chips je Hand (Einsatz 1).",
}
