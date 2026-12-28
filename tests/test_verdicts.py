"""Verdikte an von Hand gesetzten Werten: jede Zahl im Text und jede Schwelle der Art steht hier."""

import numpy as np

import pzd_constants as C
import pzd_evaluation as ev


def _analysis(gains, runs=(1, 2, 3), b32=0.2, c33=0.4, upper=0.7):
    return ev.Analysis(runs, gains, (-0.02, -0.02, 0.04), b32, c33, upper)


def test_verdict_mix_clear_gain_is_a_warning():
    kind, text = ev.verdict_mix(_analysis((0.142, 0.001, 0.0)))
    assert kind == "warning" and "Sitz 1 gewinnt **0,142 Chips je Hand**" in text and "aus den Läufen 1, 2 und 3" in text


def test_verdict_mix_small_gain_is_info():
    kind, text = ev.verdict_mix(_analysis((0.0, 0.0, 0.004)))
    assert kind == "info" and "Sitz 3" in text and "**0,004 Chips je Hand**" in text


def test_verdict_mix_rounding_level_is_success_and_names_one_run():
    kind, text = ev.verdict_mix(_analysis((0.00005, 0.00007, 0.00001), runs=(1, 1, 1)))
    assert kind == "success" and "demselben Lauf" in text and "0,001" in text and "0,0001 Chips (Sitz 2)" in text


def test_verdict_mix_thresholds_are_exclusive():
    assert ev.verdict_mix(_analysis((C.CLEAR, 0.0, 0.0)))[0] == "info"
    assert ev.verdict_mix(_analysis((C.TINY, 0.0, 0.0)))[0] == "success"


def test_verdict_explanation_below_the_window():
    kind, text = ev.verdict_explanation(_analysis((0.139, 0.0, 0.0), b32=0.0, c33=0.08))
    assert kind == "warning" and "zusammen **0,08**" in text and "0,50 bis 0,70" in text and "darunter" in text and "Bluff" in text
    assert "**0,1400 Chips**" in text and "gemessen 0,1390" in text


def test_verdict_explanation_above_the_window():
    kind, text = ev.verdict_explanation(_analysis((0.004, 0.0, 0.0), b32=0.3, c33=0.5, upper=0.75))
    assert kind == "info" and "darüber" in text and "mit der 4" in text and "**0,0042 Chips**" in text and "gemessen 0,0040" in text


def test_verdict_explanation_inside_the_window():
    kind, text = ev.verdict_explanation(_analysis((0.0001, 0.0, 0.0), b32=0.2, c33=0.4, upper=0.7))
    assert kind == "success" and "liegt darin" in text and "höchstens 0,001" in text and "gemessen 0,0001" in text
    kind, text = ev.verdict_explanation(_analysis((0.003, 0.0, 0.0), b32=0.2, c33=0.4, upper=0.7))
    assert kind == "info" and "trotzdem" in text and "0,0030" in text


def test_predicted_gain_formulas():
    assert ev.predicted_gain(0.25, 0.7) == (1 - 2 * 0.25) / 6
    assert ev.predicted_gain(0.6, 0.7) == 0.0
    assert abs(ev.predicted_gain(0.94, 0.7) - 0.02) < 1e-12
    assert [ev.reason(x, 0.7) for x in (0.49, 0.5, 0.7, 0.71)] == ["bluff", "inside", "inside", "value"]


def _stats(**changes):
    base = dict(n_pure=8, pure_max=0.00007, n_mixed=504, median=0.009, largest=0.142, largest_combo=(8, 3, 6), share_over_tiny=0.76,
                share_over_clear=0.45, n_over_clear=227, n_over_clear_seat1=227)
    base.update(changes)
    return ev.Stats(**base)


def test_verdict_overview_names_every_number():
    kind, text = ev.verdict_overview(_stats())
    assert kind == "warning"
    for needle in ("(8 Fälle)", "0,00007", "(504 Fälle)", "**0,009**", "45 % über 0,01", "24 % bis 0,001", "**0,142**", "8 / 3 / 6", "In allen 227", "Sitz 1"):
        assert needle in text, needle


def test_verdict_overview_without_seat_one_and_without_large_gains():
    assert "In 200 von 227" in ev.verdict_overview(_stats(n_over_clear_seat1=200))[1]
    kind, text = ev.verdict_overview(_stats(share_over_clear=0.0, n_over_clear=0, n_over_clear_seat1=0))
    assert kind == "success" and "Sitz 1" not in text


def test_verdict_groups_names_the_ranges():
    rows = [_stats(median=0.008, share_over_clear=0.40, largest=0.094), _stats(median=0.015, share_over_clear=0.54, largest=0.146)]
    kind, text = ev.verdict_groups(rows)
    assert kind == "info" and "Über 2 Gruppen" in text
    assert "0,008 und 0,015" in text and "40 % und 54 %" in text and "0,094 und 0,146" in text


def test_verdict_two_names_counts_and_largest():
    t = ev.TwoStats(8, 56, 0.00026, 0.00027, (0.0,) * 64, 0.0001)
    kind, text = ev.verdict_two(t)
    assert kind == "success" and "alle 64 Kombinationen" in text and "0,0003 Chips" in text


def test_de_formats_with_comma_and_hides_negative_zero():
    assert ev.de(0.1424, 3) == "0,142" and ev.de(-0.02, 3) == "-0,020" and ev.de(-0.00001, 3) == "0,000"
    assert ev.percent(np.float64(0.454)) == "45 %"
