! Copyright (C) 2023-2026 University Corporation for Atmospheric Research
! SPDX-License-Identifier: Apache-2.0
!
! Links musica::musica-fortran from an installed prefix and calls into it.
!
! When built with MUSICA_TEST_MICM, this parses a mechanism and runs one solve,
! so that a missing or mis-ordered link dependency (yaml-cpp,
! mechanism_configuration, ...) fails here rather than in a downstream
! model.
!
! When built with MUSICA_TEST_TUVX, this reads a TUV-x configuration and
! calculates photolysis rate constants. Then an install without the TUV-x
! Fortran modules, or without -ltuvx / -lnetcdff on the link line, fails here.
!
! Usage: test_fortran [MICM config.json] [TUV-x config.json]
!   Each path is given only when its test is built in, in this order.
program test_fortran

  use iso_fortran_env, only: real64, error_unit
  use musica_util, only: error_t, string_t
  use musica, only: get_musica_version
#ifdef MUSICA_TEST_MICM
  use musica_micm, only: micm_t, solver_stats_t, get_micm_version, &
                         RosenbrockStandardOrder
  use musica_state, only: state_t
#endif
#ifdef MUSICA_TEST_TUVX
  use musica_util, only: mappings_t, dk => musica_dk
  use musica_tuvx, only: tuvx_t, grid_map_t, profile_map_t, radiator_map_t, &
                         get_tuvx_version
#endif

  implicit none

  type(string_t) :: version
  integer        :: next_argument

#ifdef MUSICA_TEST_MICM
  real(real64), parameter :: GAS_CONSTANT = 8.31446261815324_real64
  character(len=1024)     :: config_path
  type(string_t)          :: solver_state
  type(micm_t),  pointer  :: micm
  type(state_t), pointer  :: state
  type(solver_stats_t)    :: stats
  type(error_t)           :: error
  integer                 :: O2_index, O3_index, jO2_index, jO3a_index, jO3b_index
  real(real64)            :: o3_before, o3_after
#endif

#ifdef MUSICA_TEST_TUVX
  character(len=1024)           :: tuvx_config_path
  type(grid_map_t),     pointer :: grids
  type(profile_map_t),  pointer :: profiles
  type(radiator_map_t), pointer :: radiators
  type(tuvx_t),         pointer :: tuvx
  type(mappings_t),     pointer :: photolysis_ordering, heating_ordering
  type(error_t)                 :: tuvx_error
  real(dk), allocatable         :: photolysis_rate_constants(:,:), heating_rates(:,:)
  ! The configuration has 4 height sections, so the output has 5 vertical edges
  integer, parameter            :: NUMBER_OF_EDGES = 5
  ! A solar zenith angle of 30 degrees, in radians
  real(dk), parameter           :: SOLAR_ZENITH_ANGLE = 0.5235987755982988_dk
#endif

  next_argument = 1

  version = get_musica_version()
  print *, "MUSICA version: ", version%get_char_array()
  if (len_trim(version%get_char_array()) == 0) call fail("empty MUSICA version")

#ifdef MUSICA_TEST_MICM
  if (command_argument_count() < next_argument) call fail("missing MICM config.json argument")
  call get_command_argument(next_argument, config_path)
  next_argument = next_argument + 1

  version = get_micm_version()
  if (len_trim(version%get_char_array()) == 0) call fail("empty MICM version")
  print *, "MICM version: ", trim(version%get_char_array())

  ! Parsing the mechanism exercises the yaml/mechanism_configuration libraries
  micm => micm_t(trim(config_path), RosenbrockStandardOrder, error)
  if (.not. error%is_success()) call fail("failed to parse mechanism " // trim(config_path))

  state => micm%get_state(1, error)
  if (.not. error%is_success()) call fail("failed to create state")

  O2_index = state%species_ordering%index("O2", error)
  if (.not. error%is_success()) call fail("species O2 not found in parsed mechanism")
  O3_index = state%species_ordering%index("O3", error)
  if (.not. error%is_success()) call fail("species O3 not found in parsed mechanism")
  jO2_index = state%rate_parameters_ordering%index("PHOTO.jo2_b", error)
  if (.not. error%is_success()) call fail("rate parameter PHOTO.jo2_b not found")
  jO3a_index = state%rate_parameters_ordering%index("PHOTO.jo3_a", error)
  if (.not. error%is_success()) call fail("rate parameter PHOTO.jo3_a not found")
  jO3b_index = state%rate_parameters_ordering%index("PHOTO.jo3_b", error)
  if (.not. error%is_success()) call fail("rate parameter PHOTO.jo3_b not found")

  state%conditions(1)%temperature = 272.5_real64
  state%conditions(1)%pressure    = 101253.4_real64
  state%conditions(1)%air_density = state%conditions(1)%pressure &
                                    / (GAS_CONSTANT * state%conditions(1)%temperature)

  state%concentrations(1 + (O2_index - 1) * state%species_strides%variable) = 0.75_real64
  state%concentrations(1 + (O3_index - 1) * state%species_strides%variable) = 8.1e-6_real64
  state%rate_parameters(1 + (jO2_index  - 1) * state%rate_parameters_strides%variable) = 2.7e-19_real64
  state%rate_parameters(1 + (jO3a_index - 1) * state%rate_parameters_strides%variable) = 1.13e-9_real64
  state%rate_parameters(1 + (jO3b_index - 1) * state%rate_parameters_strides%variable) = 5.8e-8_real64

  o3_before = state%concentrations(1 + (O3_index - 1) * state%species_strides%variable)

  call micm%solve(200.0_real64, state, solver_state, stats, error)
  if (.not. error%is_success()) call fail("solve failed")
  if (solver_state%get_char_array() /= "Converged") &
    call fail("solver did not converge: " // solver_state%get_char_array())

  o3_after = state%concentrations(1 + (O3_index - 1) * state%species_strides%variable)
  if (o3_after == o3_before) call fail("O3 did not change after solve")
  if (o3_after /= o3_after .or. o3_after < 0.0_real64) call fail("O3 is NaN or negative")

  print *, "O3 before/after: ", o3_before, o3_after
#endif

#ifdef MUSICA_TEST_TUVX
  if (command_argument_count() < next_argument) call fail("missing TUV-x config.json argument")
  call get_command_argument(next_argument, tuvx_config_path)
  next_argument = next_argument + 1

  version = get_tuvx_version()
  if (len_trim(version%get_char_array()) == 0) call fail("empty TUV-x version")
  print *, "TUV-x version: ", trim(version%get_char_array())

  ! The configuration defines every grid and profile, so the host maps are empty
  grids => grid_map_t(tuvx_error)
  if (.not. tuvx_error%is_success()) call fail("failed to create a TUV-x grid map")
  profiles => profile_map_t(tuvx_error)
  if (.not. tuvx_error%is_success()) call fail("failed to create a TUV-x profile map")
  radiators => radiator_map_t(tuvx_error)
  if (.not. tuvx_error%is_success()) call fail("failed to create a TUV-x radiator map")

  tuvx => tuvx_t(trim(tuvx_config_path), grids, profiles, radiators, tuvx_error)
  if (.not. tuvx_error%is_success()) &
    call fail("failed to create TUV-x from " // trim(tuvx_config_path))

  photolysis_ordering => tuvx%get_photolysis_rate_constants_ordering(tuvx_error)
  if (.not. tuvx_error%is_success()) call fail("failed to get the photolysis ordering")
  if (photolysis_ordering%size() /= 1) call fail("expected 1 photolysis reaction")
  heating_ordering => tuvx%get_heating_rates_ordering(tuvx_error)
  if (.not. tuvx_error%is_success()) call fail("failed to get the heating ordering")

  ! TUV-x writes through a pointer to element (1,1), so no dimension can be zero
  allocate(photolysis_rate_constants(NUMBER_OF_EDGES, photolysis_ordering%size()))
  allocate(heating_rates(NUMBER_OF_EDGES, max(1, heating_ordering%size())))
  photolysis_rate_constants = -1.0_dk
  heating_rates = 0.0_dk

  call tuvx%run(SOLAR_ZENITH_ANGLE, 1.0_dk, photolysis_rate_constants, heating_rates, &
                tuvx_error)
  if (.not. tuvx_error%is_success()) call fail("TUV-x run failed")

  if (any(photolysis_rate_constants /= photolysis_rate_constants)) &
    call fail("a photolysis rate constant is NaN")
  if (any(photolysis_rate_constants <= 0.0_dk)) &
    call fail("a photolysis rate constant is not positive")
  print *, "jtest by vertical edge: ", photolysis_rate_constants(:, 1)

  deallocate(photolysis_rate_constants, heating_rates)
  deallocate(photolysis_ordering, heating_ordering)
  deallocate(tuvx, grids, profiles, radiators)
#endif

  print *, "PASS"

contains

  subroutine fail(message)
    character(len=*), intent(in) :: message
    write(error_unit, *) "FAIL: ", message
    error stop 1
  end subroutine fail

end program test_fortran
