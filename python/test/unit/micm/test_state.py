"""Tests for the State class."""

from __future__ import annotations
import gc
import pytest  # type: ignore # pylint: disable=import-error
import numpy as np  # type: ignore # pylint: disable=import-error
from musica.constants import GAS_CONSTANT
from musica.micm import MICM, SolverState, SolverType, State
import musica.mechanism_configuration as mc
from musica.mechanism_configuration import Mechanism


def create_test_mechanism() -> Mechanism:
    """Helper function to create a test mechanism."""
    # Chemical species
    A = mc.Species(name="A", molecular_weight_kg_mol=32.1, other_properties={"__absolute tolerance": "1.0e-30"})
    B = mc.Species(name="B")
    C = mc.Species(name="C")
    M = mc.Species(name="M", is_third_body=True)

    # Chemical phases
    gas = mc.Phase(name="gas", species=[mc.PhaseSpecies(name=A.name, diffusion_coefficient_m2_s=1.0), B, C, M])

    # Reactions
    my_arrhenius = mc.Arrhenius(
        name="my arrhenius",
        A=32.1,
        B=-2.3,
        C=102.3,
        D=63.4,
        E=-1.3,
        gas_phase=gas,
        reactants=[B],
        products=[C],
        other_properties={"__irrelevant": "2"},
    )

    my_other_arrhenius = mc.Arrhenius(
        name="my other arrhenius",
        A=29.3,
        B=-1.5,
        Ea=101.2,
        D=82.6,
        E=-0.98,
        gas_phase=gas,
        reactants=[A],
        products=[(B, 1.2)],
    )

    my_troe = mc.Troe(
        name="my troe",
        gas_phase=gas,
        k0_A=1.2e-12,
        k0_B=167,
        k0_C=3,
        kinf_A=136,
        kinf_B=5,
        kinf_C=24,
        Fc=0.9,
        N=0.8,
        reactants=[B, A],
        products=[C],
        other_properties={"__irrelevant": "2"},
    )

    my_ternary = mc.TernaryChemicalActivation(
        name="my ternary chemical activation",
        gas_phase=gas,
        k0_A=32.1,
        k0_B=-2.3,
        k0_C=102.3,
        kinf_A=63.4,
        kinf_B=-1.3,
        kinf_C=908.5,
        Fc=1.3,
        N=32.1,
        reactants=[B, A],
        products=[C],
        other_properties={"__irrelevant": "2"},
    )

    my_branched = mc.Branched(
        name="my branched",
        gas_phase=gas,
        reactants=[A],
        alkoxy_products=[B],
        nitrate_products=[C],
        X=1.2e-4,
        Y=167,
        a0=0.15,
        n=9,
        other_properties={"__irrelevant": "2"},
    )

    my_tunneling = mc.Tunneling(
        name="my tunneling",
        gas_phase=gas,
        reactants=[B],
        products=[C],
        A=123.45,
        B=1200.0,
        C=1.0e8,
        other_properties={"__irrelevant": "2"},
    )

    my_surface = mc.Surface(
        name="my surface",
        gas_phase=gas,
        gas_phase_species=A,
        reaction_probability=2.0e-2,
        gas_phase_products=[B, C],
        other_properties={"__irrelevant": "2"},
    )

    photo_b = mc.Photolysis(
        name="photo B",
        gas_phase=gas,
        reactants=[B],
        products=[C],
        scaling_factor=12.3,
        other_properties={"__irrelevant": "2"},
    )

    my_emission = mc.Emission(
        name="my emission",
        gas_phase=gas,
        products=[B],
        scaling_factor=12.3,
        other_properties={"__irrelevant": "2"},
    )

    my_first_order_loss = mc.FirstOrderLoss(
        name="my first order loss",
        gas_phase=gas,
        reactants=[C],
        scaling_factor=12.3,
        other_properties={"__irrelevant": "2"},
    )

    user_defined = mc.UserDefined(
        name="my user defined",
        gas_phase=gas,
        reactants=[A, B],
        products=[(C, 1.3)],
        scaling_factor=12.3,
        other_properties={"__irrelevant": "2"},
    )

    # Mechanism
    return mc.Mechanism(
        name="Full Configuration",
        species=[A, B, C, M],
        phases=[gas],
        reactions=[
            my_arrhenius,
            my_other_arrhenius,
            my_troe,
            my_ternary,
            my_branched,
            my_tunneling,
            my_surface,
            photo_b,
            my_emission,
            my_first_order_loss,
            user_defined,
        ],
        version=mc.Version(1, 0, 0),
    )


def get_test_solver(mech: Mechanism) -> MICM:
    """Helper function to create a test solver."""
    return MICM(mechanism=mech)


def test_state_initialization():
    """Test State initialization with various grid cell configurations."""
    # Use the test mechanism
    mech = create_test_mechanism()

    # Create MICM instance
    solver = get_test_solver(mech)

    # Test with valid input
    state = solver.create_state(number_of_grid_cells=1)
    assert isinstance(state, State)

    # Test with multiple grid cells
    state_multi = solver.create_state(number_of_grid_cells=3)
    assert isinstance(state_multi, State)

    # Test with 6 grid cells
    state_six = solver.create_state(number_of_grid_cells=6)
    assert isinstance(state_six, State)

    # Test with invalid input
    with pytest.raises(ValueError, match="number_of_grid_cells must be greater than 0"):
        solver.create_state(number_of_grid_cells=0)


def test_set_get_concentrations():
    """Test setting and getting concentrations."""
    # Use the test mechanism
    mech = create_test_mechanism()
    solver = get_test_solver(mech)

    # Test single grid cell
    state = solver.create_state(number_of_grid_cells=1)
    concentrations = {"A": 1.0, "B": 2.0, "C": 3.0}
    state.set_concentrations(concentrations)
    result = state.get_concentrations()
    assert result["A"][0] == 1.0
    assert result["B"][0] == 2.0
    assert result["C"][0] == 3.0

    # Test multiple grid cells
    state_multi = solver.create_state(number_of_grid_cells=2)
    concentrations_multi = {"A": [1.0, 2.0], "B": [3.0, 4.0], "C": [5.0, 6.0]}
    state_multi.set_concentrations(concentrations_multi)
    result_multi = state_multi.get_concentrations()
    assert result_multi["A"] == [1.0, 2.0]
    assert result_multi["B"] == [3.0, 4.0]
    assert result_multi["C"] == [5.0, 6.0]

    # Test 6 grid cells
    state_six = solver.create_state(number_of_grid_cells=6)
    concentrations_six = {
        "A": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
        "B": [7.0, 8.0, 9.0, 10.0, 11.0, 12.0],
        "C": [13.0, 14.0, 15.0, 16.0, 17.0, 18.0],
    }
    state_six.set_concentrations(concentrations_six)
    result_six = state_six.get_concentrations()
    assert result_six["A"] == [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    assert result_six["B"] == [7.0, 8.0, 9.0, 10.0, 11.0, 12.0]
    assert result_six["C"] == [13.0, 14.0, 15.0, 16.0, 17.0, 18.0]

    # Test invalid species
    with pytest.raises(ValueError, match="Species D not found in the mechanism"):
        state.set_concentrations({"D": 1.0})

    # Test invalid length
    with pytest.raises(ValueError, match="must have length"):
        state_multi.set_concentrations({"A": [1.0]})

    # Test invalid length for 6 grid cells
    with pytest.raises(ValueError, match="must have length"):
        state_six.set_concentrations({"A": [1.0, 2.0, 3.0]})

    # Test cannot set third-body species
    with pytest.raises(ValueError, match="Species M not found in the mechanism"):
        state.set_concentrations({"M": 1.0})


def test_set_get_conditions():
    """Test setting and getting environmental conditions."""
    # Use the test mechanism
    mech = create_test_mechanism()
    solver = get_test_solver(mech)

    # Test single grid cell
    state = solver.create_state(number_of_grid_cells=1)
    state.set_conditions(temperatures=300.0, pressures=101325.0)
    conditions = state.get_conditions()
    assert conditions["temperature"][0] == 300.0
    assert conditions["pressure"][0] == 101325.0
    assert np.isclose(conditions["air_density"][0], 40.9, rtol=0.1)  # Approximate value from ideal gas law

    # Test multiple grid cells
    state_multi = solver.create_state(number_of_grid_cells=2)
    state_multi.set_conditions(temperatures=[300.0, 310.0], pressures=[101325.0, 101325.0], air_densities=[40.9, 39.5])
    conditions_multi = state_multi.get_conditions()
    assert conditions_multi["temperature"] == [300.0, 310.0]
    assert conditions_multi["pressure"] == [101325.0, 101325.0]
    assert conditions_multi["air_density"] == [40.9, 39.5]

    # Test 6 grid cells
    state_six = solver.create_state(number_of_grid_cells=6)
    state_six.set_conditions(
        temperatures=[300.0, 305.0, 310.0, 315.0, 320.0, 325.0],
        pressures=[101325.0, 101000.0, 100675.0, 100350.0, 100025.0, 99700.0],
        air_densities=[40.9, 40.2, 39.5, 38.8, 38.1, 37.4],
    )
    conditions_six = state_six.get_conditions()
    assert conditions_six["temperature"] == [300.0, 305.0, 310.0, 315.0, 320.0, 325.0]
    assert conditions_six["pressure"] == [101325.0, 101000.0, 100675.0, 100350.0, 100025.0, 99700.0]
    assert conditions_six["air_density"] == [40.9, 40.2, 39.5, 38.8, 38.1, 37.4]

    # Test invalid input length
    with pytest.raises(ValueError, match="must be a list of length"):
        state_multi.set_conditions(temperatures=[300.0])

    # Test invalid input length for 6 grid cells
    with pytest.raises(ValueError, match="must be a list of length"):
        state_six.set_conditions(temperatures=[300.0, 305.0, 310.0])


def test_set_get_user_defined_rate_parameters():
    """Test setting and getting user-defined rate parameters."""
    # Use the test mechanism which includes a user-defined reaction
    mech = create_test_mechanism()
    solver = get_test_solver(mech)

    # Test single grid cell
    state = solver.create_state(number_of_grid_cells=1)
    params = {"EMIS.my emission": 1.0}
    state.set_user_defined_rate_parameters(params)
    result = state.get_user_defined_rate_parameters()
    assert result["EMIS.my emission"][0] == 1.0

    params = {
        "SURF.my surface.effective radius [m]": 0.5,
        "SURF.my surface.particle number concentration [# m-3]": 1000.0,
    }
    state.set_user_defined_rate_parameters(params)
    result = state.get_user_defined_rate_parameters()
    assert result["SURF.my surface.effective radius [m]"][0] == 0.5
    assert result["SURF.my surface.particle number concentration [# m-3]"][0] == 1000.0

    # Test multiple grid cells
    state_multi = solver.create_state(number_of_grid_cells=2)
    params_multi = {"PHOTO.photo B": [1.0, 2.0]}
    state_multi.set_user_defined_rate_parameters(params_multi)
    result_multi = state_multi.get_user_defined_rate_parameters()
    assert result_multi["PHOTO.photo B"] == [1.0, 2.0]

    # Test 6 grid cells
    state_six = solver.create_state(number_of_grid_cells=6)
    params_six = {
        "PHOTO.photo B": [1.0, 1.5, 2.0, 2.5, 3.0, 3.5],
        "EMIS.my emission": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
        "LOSS.my first order loss": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0],
    }
    state_six.set_user_defined_rate_parameters(params_six)
    result_six = state_six.get_user_defined_rate_parameters()
    assert result_six["PHOTO.photo B"] == [1.0, 1.5, 2.0, 2.5, 3.0, 3.5]
    assert result_six["EMIS.my emission"] == [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    assert result_six["LOSS.my first order loss"] == [10.0, 20.0, 30.0, 40.0, 50.0, 60.0]

    # Test surface parameters with 6 grid cells
    surface_params_six = {
        "SURF.my surface.effective radius [m]": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
        "SURF.my surface.particle number concentration [# m-3]": [100.0, 200.0, 300.0, 400.0, 500.0, 600.0],
    }
    state_six.set_user_defined_rate_parameters(surface_params_six)
    result_surface_six = state_six.get_user_defined_rate_parameters()
    assert result_surface_six["SURF.my surface.effective radius [m]"] == [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    assert result_surface_six["SURF.my surface.particle number concentration [# m-3]"] == [
        100.0,
        200.0,
        300.0,
        400.0,
        500.0,
        600.0,
    ]

    # Test invalid parameter
    with pytest.raises(ValueError, match="User-defined rate parameter invalid_param not found"):
        state.set_user_defined_rate_parameters({"invalid_param": 1.0})

    # Test invalid length for 6 grid cells
    with pytest.raises(ValueError, match="must have length"):
        state_six.set_user_defined_rate_parameters({"PHOTO.photo B": [1.0, 2.0, 3.0]})

    solver = get_test_solver(mech)

    state = solver.create_state(number_of_grid_cells=1)

    # Test species ordering
    species_ordering = state.get_species_ordering()
    assert isinstance(species_ordering, dict)
    assert len(species_ordering) == 3  # A, B, C (M is third-body and not included)

    # Dictionary style access
    assert species_ordering["A"] >= 0
    assert species_ordering["B"] >= 0
    assert species_ordering["C"] >= 0

    # Using get() method with default value
    assert species_ordering.get("A", -1) >= 0  # returns value if key exists
    assert species_ordering.get("Z", -1) == -1  # returns -1 since Z doesn't exist

    # Test key membership
    assert "A" in species_ordering
    assert "B" in species_ordering
    assert "C" in species_ordering
    assert "M" not in species_ordering  # third-body not included

    # Test parameter ordering
    param_ordering = state.get_user_defined_rate_parameters_ordering()
    assert isinstance(param_ordering, dict)
    assert len(param_ordering) == 6

    # Convert dict keys to list using list() function
    param_names = list(param_ordering.keys())
    assert len(param_names) == 6
    assert isinstance(param_names[0], str)

    # Alternative way using list comprehension
    param_names_alt = [key for key in param_ordering]
    assert param_names_alt == param_names

    # Sort the keys if needed - useful for consistent ordering in tests
    sorted_param_names = sorted(param_ordering.keys())
    assert len(sorted_param_names) == 6
    assert all(isinstance(name, str) for name in sorted_param_names)

    # Verify all expected keys are present
    expected_params = [
        "PHOTO.photo B",
        "EMIS.my emission",
        "LOSS.my first order loss",
        "SURF.my surface.effective radius [m]",
        "SURF.my surface.particle number concentration [# m-3]",
        "USER.my user defined",
    ]
    assert sorted(expected_params) == sorted(param_names)


def test_six_grid_cells_comprehensive():
    """Comprehensive test for 6 grid cells covering all functionality."""
    # Use the test mechanism
    mech = create_test_mechanism()
    solver = get_test_solver(mech)

    # Create state with 6 grid cells
    state = solver.create_state(number_of_grid_cells=6)
    assert isinstance(state, State)

    # Test concentrations with realistic atmospheric values
    concentrations = {
        "A": [1.2e12, 1.5e12, 1.8e12, 2.1e12, 2.4e12, 2.7e12],  # molecules/cm^3
        "B": [3.2e11, 3.5e11, 3.8e11, 4.1e11, 4.4e11, 4.7e11],
        "C": [5.1e10, 5.4e10, 5.7e10, 6.0e10, 6.3e10, 6.6e10],
    }
    state.set_concentrations(concentrations)
    result_conc = state.get_concentrations()

    for species in ["A", "B", "C"]:
        assert len(result_conc[species]) == 6
        for i in range(6):
            assert result_conc[species][i] == concentrations[species][i]

    # Test environmental conditions with altitude gradient
    temperatures = [288.15, 285.15, 282.15, 279.15, 276.15, 273.15]  # K, decreasing with altitude
    pressures = [101325.0, 95000.0, 89000.0, 83000.0, 77000.0, 71000.0]  # Pa, decreasing with altitude
    air_densities = [42.1, 39.8, 37.5, 35.2, 32.9, 30.6]  # mol/m^3

    state.set_conditions(temperatures=temperatures, pressures=pressures, air_densities=air_densities)
    conditions = state.get_conditions()

    assert conditions["temperature"] == temperatures
    assert conditions["pressure"] == pressures
    assert conditions["air_density"] == air_densities

    # Test all user-defined rate parameters with 6 grid cells
    all_params = {
        "PHOTO.photo B": [1.0e-5, 1.2e-5, 1.4e-5, 1.6e-5, 1.8e-5, 2.0e-5],
        "EMIS.my emission": [1.0e-8, 1.5e-8, 2.0e-8, 2.5e-8, 3.0e-8, 3.5e-8],
        "LOSS.my first order loss": [1.0e-6, 1.1e-6, 1.2e-6, 1.3e-6, 1.4e-6, 1.5e-6],
        "SURF.my surface.effective radius [m]": [1.0e-7, 1.2e-7, 1.4e-7, 1.6e-7, 1.8e-7, 2.0e-7],
        "SURF.my surface.particle number concentration [# m-3]": [1.0e6, 1.2e6, 1.4e6, 1.6e6, 1.8e6, 2.0e6],
        "USER.my user defined": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    }

    state.set_user_defined_rate_parameters(all_params)
    result_params = state.get_user_defined_rate_parameters()

    for param_name, expected_values in all_params.items():
        assert param_name in result_params
        assert len(result_params[param_name]) == 6
        for i in range(6):
            assert result_params[param_name][i] == expected_values[i]

    # Test species and parameter ordering still work with 6 grid cells
    species_ordering = state.get_species_ordering()
    assert len(species_ordering) == 3  # A, B, C
    assert all(species in species_ordering for species in ["A", "B", "C"])
    assert "M" not in species_ordering  # third-body species not included

    param_ordering = state.get_user_defined_rate_parameters_ordering()
    assert len(param_ordering) == 6
    expected_param_names = [
        "PHOTO.photo B",
        "EMIS.my emission",
        "LOSS.my first order loss",
        "SURF.my surface.effective radius [m]",
        "SURF.my surface.particle number concentration [# m-3]",
        "USER.my user defined",
    ]
    assert sorted(param_ordering.keys()) == sorted(expected_param_names)


@pytest.mark.parametrize(
    "solver_type",
    [SolverType.rosenbrock_standard_order, SolverType.rosenbrock],
)
@pytest.mark.parametrize("n_cells", [1, 2, 4, 6, 7])
def test_numpy_asarray_writes_visible_in_cpp(solver_type, n_cells):
    """Writes through np.asarray(...) on internal state buffers must mutate C++ storage directly."""
    mech = create_test_mechanism()
    solver = MICM(mechanism=mech, solver_type=solver_type)
    state = solver.create_state(number_of_grid_cells=n_cells)
    internal = state.get_internal_state()

    conc_view = np.asarray(internal.concentrations)
    rate_view = np.asarray(internal.user_defined_rate_parameters)
    cond_view = np.asarray(internal.conditions)

    assert conc_view.dtype == np.float64
    assert rate_view.dtype == np.float64
    assert cond_view.shape == (n_cells,)
    assert cond_view.dtype.names == ("temperature", "pressure", "air_density")
    assert np.shares_memory(conc_view, np.asarray(internal.concentrations))
    assert np.shares_memory(rate_view, np.asarray(internal.user_defined_rate_parameters))
    assert np.shares_memory(cond_view, np.asarray(internal.conditions))

    # Write directly through np.asarray(...) into the first entry of each buffer
    conc_view[0] = 99.0
    rate_view[0] = 42.5
    cond_view["temperature"][0] = 312.5
    cond_view["pressure"][0] = 98765.0
    cond_view["air_density"][0] = 38.0

    # Confirm the C++ object sees the exact values via both low-level access and State getters
    assert internal.concentrations[0] == 99.0
    assert internal.user_defined_rate_parameters[0] == 42.5
    assert internal.conditions[0].temperature == 312.5
    assert internal.conditions[0].pressure == 98765.0
    assert internal.conditions[0].air_density == 38.0

    first_species = next(name for name, idx in state.get_species_ordering().items() if idx == 0)
    first_param = next(name for name, idx in state.get_user_defined_rate_parameters_ordering().items() if idx == 0)
    assert state.get_concentrations()[first_species][0] == 99.0
    assert state.get_user_defined_rate_parameters()[first_param][0] == 42.5
    conds = state.get_conditions()
    assert conds["temperature"][0] == 312.5
    assert conds["pressure"][0] == 98765.0
    assert conds["air_density"][0] == 38.0


@pytest.mark.parametrize(
    "solver_type",
    [SolverType.rosenbrock_standard_order, SolverType.rosenbrock],
)
def test_numpy_asarray_mutation_affects_cpp_solve(solver_type):
    """Values written through np.asarray(...) must drive the C++ MICM solver identically to set_*."""
    A = mc.Species(name="A")
    B = mc.Species(name="B")
    C = mc.Species(name="C")
    gas = mc.Phase(name="gas", species=[A, B, C])
    decay = mc.UserDefined(name="decay", gas_phase=gas, reactants=[A], products=[B])
    thermal = mc.Arrhenius(name="thermal", A=1.0, C=-300.0, gas_phase=gas, reactants=[B], products=[C])
    mech = mc.Mechanism(
        name="asarray_solve_mech",
        species=[A, B, C],
        phases=[gas],
        reactions=[decay, thermal],
        version=mc.Version(1, 0, 0),
    )

    solver = MICM(mechanism=mech, solver_type=solver_type)
    state = solver.create_state(number_of_grid_cells=1)
    internal = state.get_internal_state()

    species_order = state.get_species_ordering()
    param_order = state.get_user_defined_rate_parameters_ordering()
    vec_size = len(internal.concentrations) // len(species_order)

    # Populate state strictly through np.asarray(...) views (no State.set_* calls)
    conc_view = np.asarray(internal.concentrations).reshape(1, len(species_order), vec_size)
    conc_view[0, species_order["A"], 0] = 2.0
    conc_view[0, species_order["B"], 0] = 0.0
    conc_view[0, species_order["C"], 0] = 0.0

    rate_view = np.asarray(internal.user_defined_rate_parameters).reshape(1, len(param_order), vec_size)
    rate_view[0, param_order["USER.decay"], 0] = 0.5

    cond_view = np.asarray(internal.conditions)
    cond_view["temperature"][0] = 320.0
    cond_view["pressure"][0] = 101325.0
    cond_view["air_density"][0] = 101325.0 / (GAS_CONSTANT * 320.0)

    # Populate an independent reference state via the public State API
    ref_state = solver.create_state(number_of_grid_cells=1)
    ref_state.set_concentrations({"A": 2.0, "B": 0.0, "C": 0.0})
    ref_state.set_user_defined_rate_parameters({"USER.decay": 0.5})
    ref_state.set_conditions(temperatures=320.0, pressures=101325.0)

    result = solver.solve(state, time_step=1.0)
    ref_result = solver.solve(ref_state, time_step=1.0)
    assert result.state == SolverState.Converged
    assert ref_result.state == SolverState.Converged

    out = state.get_concentrations()
    ref_out = ref_state.get_concentrations()
    assert out == ref_out
    assert np.isclose(out["A"][0], 2.0 * np.exp(-0.5), rtol=1e-3)
    assert out["C"][0] > 0.0


@pytest.mark.parametrize(
    "solver_type",
    [SolverType.rosenbrock_standard_order, SolverType.rosenbrock],
)
@pytest.mark.parametrize("n_cells", [1, 2, 4, 6, 7])
def test_vectorized_roundtrip_and_padding_preservation(solver_type, n_cells):
    """Vectorized set/get handles both matrix layouts, NumPy/strided inputs, and preserves tail padding."""
    mech = create_test_mechanism()
    solver = MICM(mechanism=mech, solver_type=solver_type)
    state = solver.create_state(number_of_grid_cells=n_cells)
    internal = state.get_internal_state()

    n_species = len(state.get_species_ordering())
    n_params = len(state.get_user_defined_rate_parameters_ordering())
    conc_buf = np.asarray(internal.concentrations)
    rate_buf = np.asarray(internal.user_defined_rate_parameters)

    # Detect vector_size from buffer length; for vector-ordered solvers with partial tail group,
    # fill tail padding slots with a sentinel and verify set_* does not clobber them.
    vec_size = 1 if solver_type == SolverType.rosenbrock_standard_order else 4
    n_groups = (n_cells + vec_size - 1) // vec_size
    assert conc_buf.size == n_groups * n_species * vec_size
    assert rate_buf.size == n_groups * n_params * vec_size

    rem = n_cells % vec_size
    sentinel = -777.25
    if rem:
        conc_3d = conc_buf.reshape(n_groups, n_species, vec_size)
        rate_3d = rate_buf.reshape(n_groups, n_params, vec_size)
        conc_3d[-1, :, rem:] = sentinel
        rate_3d[-1, :, rem:] = sentinel

    # Use a mix of lists, tuples, integer arrays, and non-contiguous strided views
    a_vals = np.arange(n_cells * 2, dtype=np.float64)[::2] + 1.5
    b_vals = tuple(int(i + 10) for i in range(n_cells))
    c_vals = np.arange(n_cells, dtype=np.int64) * 3
    state.set_concentrations({"A": a_vals, "B": b_vals, "C": c_vals})

    conc_out = state.get_concentrations()
    assert isinstance(conc_out["A"], list)
    assert conc_out["A"] == a_vals.tolist()
    assert conc_out["B"] == [float(x) for x in b_vals]
    assert conc_out["C"] == [float(x) for x in c_vals]

    photo_vals = np.linspace(0.1, 0.9, n_cells)
    emis_vals = tuple(float(i + 1) * 0.25 for i in range(n_cells))
    state.set_user_defined_rate_parameters({"PHOTO.photo B": photo_vals, "EMIS.my emission": emis_vals})

    rate_out = state.get_user_defined_rate_parameters()
    assert isinstance(rate_out["PHOTO.photo B"], list)
    assert np.allclose(rate_out["PHOTO.photo B"], photo_vals)
    assert rate_out["EMIS.my emission"] == list(emis_vals)

    if rem:
        assert np.all(conc_buf.reshape(n_groups, n_species, vec_size)[-1, :, rem:] == sentinel)
        assert np.all(rate_buf.reshape(n_groups, n_params, vec_size)[-1, :, rem:] == sentinel)


def test_partial_conditions_update_and_validation():
    """Updating temperature or pressure alone preserves the other field and recomputes air density."""
    mech = create_test_mechanism()
    solver = MICM(mechanism=mech, solver_type=SolverType.rosenbrock)
    state = solver.create_state(number_of_grid_cells=3)

    temps = np.array([280.0, 290.0, 300.0])
    pressures = np.array([100000.0, 95000.0, 90000.0])
    state.set_conditions(temperatures=temps, pressures=pressures)
    out = state.get_conditions()
    assert out["temperature"] == temps.tolist()
    assert out["pressure"] == pressures.tolist()
    assert np.allclose(out["air_density"], pressures / (GAS_CONSTANT * temps))

    # Update only temperature -> pressure stays unchanged, air_density recomputed
    new_temps = [305.0, 310.0, 315.0]
    state.set_conditions(temperatures=new_temps)
    out = state.get_conditions()
    assert out["temperature"] == new_temps
    assert out["pressure"] == pressures.tolist()
    assert np.allclose(out["air_density"], pressures / (GAS_CONSTANT * np.array(new_temps)))

    # Update only air_density -> temperature and pressure stay unchanged
    custom_dens = [41.0, 42.0, 43.0]
    state.set_conditions(air_densities=custom_dens)
    out = state.get_conditions()
    assert out["temperature"] == new_temps
    assert out["pressure"] == pressures.tolist()
    assert out["air_density"] == custom_dens

    # Validation checks: scalar for multi-cell, 2D array, and booleans must fail cleanly
    with pytest.raises(ValueError, match="temperatures must be a list of length 3"):
        state.set_conditions(temperatures=300.0)
    with pytest.raises(ValueError, match="Concentration list for A must have length 3"):
        state.set_concentrations({"A": np.ones((3, 1))})
    with pytest.raises(ValueError, match="Concentration list for A must have length 3"):
        state.set_concentrations({"A": 1.0})

    state_one = solver.create_state(number_of_grid_cells=1)
    with pytest.raises(ValueError, match="Concentration list for A must have length 1"):
        state_one.set_concentrations({"A": True})

    # Empty dict is a safe no-op
    state.set_concentrations({})
    state.set_user_defined_rate_parameters({})

    # Backward-compatible ConditionsView sequence operations still work
    cond_view = state.get_internal_state().conditions
    assert len(cond_view) == 3
    assert [c.temperature for c in cond_view] == new_temps
    assert cond_view[1].air_density == 42.0


def test_zero_user_defined_rate_parameters_and_view_lifetime():
    """Mechanisms with no user-defined rate parameters work, and numpy views keep C++ storage alive."""
    A = mc.Species(name="A")
    B = mc.Species(name="B")
    gas = mc.Phase(name="gas", species=[A, B])
    rxn = mc.Arrhenius(name="A to B", A=1.0e-5, gas_phase=gas, reactants=[A], products=[B])
    mech = mc.Mechanism(name="no_udrp", species=[A, B], phases=[gas], reactions=[rxn], version=mc.Version(1, 0, 0))

    solver = MICM(mechanism=mech, solver_type=SolverType.rosenbrock)
    state = solver.create_state(number_of_grid_cells=5)
    assert state.get_user_defined_rate_parameters() == {}
    state.set_user_defined_rate_parameters({})

    state.set_concentrations({"A": [1.0, 2.0, 3.0, 4.0, 5.0]})
    state.set_conditions(temperatures=[300.0] * 5, pressures=[101325.0] * 5)

    # Hold only the numpy views and drop references to State; views must keep C++ storage alive
    conc_view = np.asarray(state.get_internal_state().concentrations)
    cond_view = np.asarray(state.get_internal_state().conditions)
    a_idx = state.get_species_ordering()["A"]
    del state
    gc.collect()

    assert conc_view.reshape(2, 2, 4)[0, a_idx, 0] == 1.0
    assert conc_view.reshape(2, 2, 4)[1, a_idx, 0] == 5.0
    assert cond_view["temperature"][4] == 300.0


if __name__ == "__main__":
    pytest.main([__file__])
