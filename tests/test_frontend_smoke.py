from frontend.styles import DARK_WORKSTATION_CSS


def test_dark_workstation_css_contains_core_panels_and_semantic_colors() -> None:
    assert ".reason-panel" in DARK_WORKSTATION_CSS
    assert "--green" in DARK_WORKSTATION_CSS
    assert "--red" in DARK_WORKSTATION_CSS
    assert "--amber" in DARK_WORKSTATION_CSS
