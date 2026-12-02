from types import SimpleNamespace

import pytest

from aiidalab_qe.app.configuration.model import ConfigurationStepModel
from aiidalab_qe_pp.app.model import PpConfigurationSettingsModel
from aiidalab_qe_pp.app.setting import PpConfigurationSettingPanel


@pytest.fixture
def structure_lookup(monkeypatch):
    structures = {
        "silicon": SimpleNamespace(pk=17, pbc=(True, True, True)),
        "other": SimpleNamespace(pk=29, pbc=(True, True, True)),
        "empty": SimpleNamespace(pk=37, pbc=(True, True, True)),
    }
    monkeypatch.setattr(
        PpConfigurationSettingsModel,
        "input_structure",
        property(lambda model: structures.get(model.structure_uuid)),
    )
    # Exercise the real dropdown without requiring a remote computer.
    monkeypatch.setattr(
        PpConfigurationSettingsModel,
        "get_available_pwcalcs",
        lambda self, structure, kind: {
            (17, "bands"): [("Si bands", 41)],
            (17, "nscf"): [("Si NSCF", 43)],
            (29, "bands"): [("Other bands", 53)],
            (29, "nscf"): [("Other NSCF", 59)],
        }.get((structure.pk, kind), []),
    )
    monkeypatch.setattr(
        PpConfigurationSettingsModel, "update_pwcalc_data", lambda *_: None
    )


def test_preselected_structure_on_first_render(structure_lookup):
    host = ConfigurationStepModel()
    host.structure_uuid = "silicon"
    model = PpConfigurationSettingsModel()
    host.add_model("pp", model)
    panel = PpConfigurationSettingPanel(model)
    panel.render()

    assert "Structure selected PK: 17" in panel.structure_selected.value
    assert panel.pwcalc_avail.value == 41

    host.structure_uuid = "other"
    assert "Structure selected PK: 29" in panel.structure_selected.value
    assert list(panel.pwcalc_avail.options) == [["Other bands", 53]]
    assert panel.pwcalc_avail.value == 53
    panel.pwcalc_type.value = "nscf"
    assert list(panel.pwcalc_avail.options) == [["Other NSCF", 59]]
    assert panel.pwcalc_avail.value == 59

    host.structure_uuid = "silicon"
    assert "Structure selected PK: 17" in panel.structure_selected.value
    assert list(panel.pwcalc_avail.options) == [["Si NSCF", 43]]
    assert panel.pwcalc_avail.value == 43

    host.structure_uuid = "empty"
    assert "Structure selected PK: 37" in panel.structure_selected.value
    assert "No nscf calculations" in model.no_avail_cals
    assert model.pwcalc_avail is None
    assert model.pwcalc_avail_options == []
    host.structure_uuid = None
    assert "Input structure is not set" in panel.structure_selected.value
    assert not model.no_avail_cals

    host.structure_uuid = "silicon"
    assert panel.pwcalc_avail.value == 43
    panel.close()


def test_structure_selected_after_first_render(structure_lookup):
    model = PpConfigurationSettingsModel()
    panel = PpConfigurationSettingPanel(model)
    panel.render()
    assert "Input structure is not set" in panel.structure_selected.value
    assert not model.no_avail_cals
    assert model.pwcalc_avail is None

    model.structure_uuid = "silicon"
    assert "Structure selected PK: 17" in panel.structure_selected.value
    assert panel.pwcalc_avail.value == 41
    panel.close()
