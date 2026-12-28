"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Aussagen der Hilfetexte."""

import pzd_constants as C
import pzd_evaluation as ev
import pzd_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for preset in C.PRESETS.values():
        assert all(C.RUN_MIN <= preset[k] <= C.RUN_MAX for k in ("r1", "r2", "r3"))


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS.values()))
    assert ev.Settings(first["r1"], first["r2"], first["r3"]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_preset_names_name_their_runs():
    for name, preset in C.PRESETS.items():
        assert f"({preset['r1']} / {preset['r2']} / {preset['r3']})" in name


def test_every_preset_shows_the_verdict_its_name_promises():
    kinds = [ev.verdict_mix(ev.analyse(ev.Settings(p["r1"], p["r2"], p["r3"])))[0] for p in C.PRESETS.values()]
    assert kinds == ["info", "success", "warning"]


def test_preset_help_numbers():
    typical, pure, largest = C.PRESET_HELP.values()
    assert "0,004" in typical and "0,009" in typical and "0,0001" in pure and "0,142" in largest
