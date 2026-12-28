"""Die Module für Spielbaum, CFR, beste Antwort und Zufall sind wörtliche Kopien der Wurzeldemo (nur das Modul-Präfix in den Importen geändert).

Liegt das Original nicht neben diesem Ordner (CI), überspringt sich der Vergleich; die bekannten Werte des Generators werden immer geprüft."""

from pathlib import Path

import pytest

from pzd_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / "verdeckte-information-demo"
MODULES = ("games", "tree", "cfr", "rng", "strategy")


@pytest.mark.parametrize("name", MODULES)
def test_copy_is_verbatim_apart_from_the_header_and_the_prefix(name):
    mine = (ROOT / f"pzd_{name}.py").read_text(encoding="utf-8").splitlines()
    assert mine[0] == f"# Wörtliche Kopie von verdeckte-information-demo/vdi_{name}.py (nur das Modul-Präfix in den Importen geändert)"
    original = SOURCE / f"vdi_{name}.py"
    if not original.exists():
        pytest.skip("Original liegt nicht im Portfolio-Ordner")
    expected = original.read_text(encoding="utf-8").replace("vdi_", "pzd_").splitlines()
    assert mine[1:] == expected, "die Kopie weicht vom Original ab: Änderungen gehören ins Original, danach neu kopieren"


def test_copied_generator_has_the_documented_stream():
    rng = SplitMix64(0)
    assert [rng.next() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
