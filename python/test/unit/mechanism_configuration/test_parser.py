import pytest
import musica.mechanism_configuration as mc
from musica.mechanism_configuration import parse
from musica.utils import find_config_path
from test_util_full_mechanism import get_fully_defined_mechanism, validate_full_v1_mechanism


def test_ternary_chemical_activation_jpl19():
    A = mc.Species(name="A")
    B = mc.Species(name="B")
    gas = mc.Phase(name="gas", species=[A, B])
    jpl19 = mc.TernaryChemicalActivationJPL19(
        name="jpl19",
        gas_phase=gas,
        k0_A=2.0,
        kint_B=-1.5,
        kint_D=300.0,
        Fc=0.5,
        reactants=[A],
        products=[B],
    )
    mechanism = mc.Mechanism(name="jpl19", species=[A, B], phases=[gas], reactions=[jpl19])
    assert len(mechanism.reactions.ternary_chemical_activation_jpl19) == 1
    r = mechanism.reactions.ternary_chemical_activation_jpl19[0]
    assert r.k0_A == 2.0
    assert r.kint_B == -1.5
    assert r.kint_D == 300.0
    assert r.Fc == 0.5
    assert r.serialize()["type"] == "TERNARY_CHEMICAL_ACTIVATION_JPL19"


def test_photolysis_allows_zero_or_one_reactant():
    A = mc.Species(name="A")
    B = mc.Species(name="B")
    # A reactant-less photolysis (e.g. an emission encoded as photolysis) is allowed.
    emission = mc.Photolysis(name="emis", products=[B])
    assert emission.reactants == []
    assert emission.serialize()["reactants"] == []
    # A single reactant works as before.
    photo = mc.Photolysis(name="p", reactants=[A], products=[B])
    assert len(photo.reactants) == 1
    assert photo.reactants[0].name == "A"
    # More than one reactant is rejected.
    with pytest.raises(ValueError):
        mc.Photolysis(name="bad", reactants=[A, B], products=[B])


def test_parsed_full_v1_configuration():
    extensions = [".yaml", ".json"]
    for extension in extensions:
        path = find_config_path("v1", "full_configuration", f"full_configuration{extension}")
        mechanism = parse(path)
        validate_full_v1_mechanism(mechanism)


def test_parser_reports_bad_files():
    extensions = [".yaml", ".json"]
    for extension in extensions:
        path = f"python/test/examples/_missing_configuration{extension}"
        with pytest.raises(Exception):
            parse(path)


def test_hard_coded_full_v1_configuration():
    MECHANISM_FULLY_DEFINED = get_fully_defined_mechanism()
    validate_full_v1_mechanism(MECHANISM_FULLY_DEFINED)


def test_hard_coded_default_constructed_types():
    arrhenius = mc.Arrhenius()
    assert arrhenius.type == mc.ReactionType.Arrhenius
    emission = mc.Emission()
    assert emission.type == mc.ReactionType.Emission
    first_order_loss = mc.FirstOrderLoss()
    assert first_order_loss.type == mc.ReactionType.FirstOrderLoss
    photolysis = mc.Photolysis()
    assert photolysis.type == mc.ReactionType.Photolysis
    surface = mc.Surface()
    assert surface.type == mc.ReactionType.Surface
    troe = mc.Troe()
    assert troe.type == mc.ReactionType.Troe
    ternary_chemical_activation = mc.TernaryChemicalActivation()
    assert ternary_chemical_activation.type == mc.ReactionType.TernaryChemicalActivation
    ternary_jpl19 = mc.TernaryChemicalActivationJPL19()
    assert ternary_jpl19.type == mc.ReactionType.TernaryChemicalActivationJPL19
    tunneling = mc.Tunneling()
    assert tunneling.type == mc.ReactionType.Tunneling
    branched = mc.Branched()
    assert branched.type == mc.ReactionType.Branched
    user_defined = mc.UserDefined()
    assert user_defined.type == mc.ReactionType.UserDefined


def test_convert_v0_to_v1():
    base = "v0"
    configs = ["analytical", "carbon_bond_5", "chapman", "robertson", "TS1", "surface"]
    for config in configs:
        path = find_config_path(base, config, "config.json")
        mechanism = parse(path)
        assert mechanism is not None


def test_convert_command_stamps_v1_version(tmp_path):
    # `musica-cli --convert` emits a v1.4 document; the parser stamps the source version
    # (0.0.0 for a v0 config), so the command must re-label it or the output routes back
    # to the v0 parser on load.
    import json
    import logging
    from musica.main import convert_configuration

    path = find_config_path("v0", "surface", "config.json")
    out = tmp_path / "converted.json"
    convert_configuration(logging.getLogger(__name__), path, str(out))

    with open(out) as f:
        data = json.load(f)
    assert data["version"] == "1.4.0"


if __name__ == "__main__":
    pytest.main([__file__])
