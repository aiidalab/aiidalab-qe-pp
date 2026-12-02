import pytest

from aiidalab_qe_pp.app.model import PpConfigurationSettingsModel
from aiidalab_qe_pp.app.setting import PpConfigurationSettingPanel


def test_new_panel_enables_cube_reduction_and_allows_opt_out(monkeypatch):
    model = PpConfigurationSettingsModel()
    monkeypatch.setattr(model, "fetch_data", lambda: None)
    panel = PpConfigurationSettingPanel(model)
    try:
        panel.render()
        assert panel.reduce_cube_files.value is True
        assert model.get_model_state()["reduce_cube_files"] is True
        panel.reduce_cube_files.value = False
        assert model.get_model_state()["reduce_cube_files"] is False
    finally:
        panel.close()


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        ({}, False),
        ({"reduce_cube_files": False}, False),
        ({"reduce_cube_files": True}, True),
    ],
)
def test_restore_original_cube_storage_choice(settings, expected):
    model = PpConfigurationSettingsModel()
    model.set_model_state({"pwcalc_avail": 1, **settings})
    assert model.get_model_state()["reduce_cube_files"] is expected
