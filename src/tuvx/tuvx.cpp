// Copyright (C) 2023-2026 University Corporation for Atmospheric Research
// SPDX-License-Identifier: Apache-2.0
//
// This file contains the implementation of the TUVX class, which creates C connections
// to the TUV-x photolysis calculator, allowing it to be used in a C++ context.
#include <musica/tuvx/tuvx.hpp>
#include <musica/tuvx/tuvx_c_interface.hpp>

#include <algorithm>
#include <array>
#include <cstring>
#include <filesystem>
#include <iostream>
#include <numbers>

namespace musica
{
  TUVX::TUVX()
      : tuvx_(nullptr)
  {
  }

  TUVX::~TUVX()
  {
    int error_code = 0;
    if (tuvx_ != nullptr)
    {
      InternalDeleteTuvx(tuvx_, &error_code);
    }
    tuvx_ = nullptr;
  }

  void TUVX::Create(const char *config_path, GridMap *grids, ProfileMap *profiles, RadiatorMap *radiators, Error *error)
  {
    int parsing_status = 0;  // 0 on success, 1 on failure
    try
    {
      // check that the file exists
      if (!std::filesystem::exists(config_path))
      {
        ToError(MUSICA_ERROR_CATEGORY, 1, "Config file does not exist", MUSICA_SEVERITY_ERROR, error);
        return;
      }

      tuvx_ = InternalCreateTuvx(
          config_path,
          strlen(config_path),
          grids->grid_map_,
          profiles->profile_map_,
          radiators->radiator_map_,
          &(this->number_of_height_midpoints_),
          &(this->number_of_wavelength_midpoints_),
          &parsing_status);
      if (parsing_status == 1)
      {
        ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to create tuvx instance", MUSICA_SEVERITY_CRITICAL, error);
      }
      else
      {
        NoError(error);
      }
    }
    catch (const std::exception &e)
    {
      ToError(e, MUSICA_SEVERITY_ERROR, error);
    }
    catch (...)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to create tuvx instance", MUSICA_SEVERITY_CRITICAL, error);
    }
  }

  void TUVX::CreateFromConfigString(
      const char *config_string,
      GridMap *grids,
      ProfileMap *profiles,
      RadiatorMap *radiators,
      Error *error)
  {
    int error_code = 0;
    if (config_string == nullptr || strlen(config_string) == 0)
    {
      throw std::runtime_error("Configuration string is empty");
    }

    try
    {
      tuvx_ = InternalCreateTuvxFromConfigString(
          config_string,
          strlen(config_string),
          grids->grid_map_,
          profiles->profile_map_,
          radiators->radiator_map_,
          &(this->number_of_height_midpoints_),
          &(this->number_of_wavelength_midpoints_),
          &error_code);
      if (error_code != 0 || tuvx_ == nullptr)
      {
        ToError(
            MUSICA_ERROR_CATEGORY, 1, "Failed to create TUV-x instance from config string", MUSICA_SEVERITY_CRITICAL, error);
      }
      else
      {
        NoError(error);
      }
    }
    catch (const std::exception &e)
    {
      ToError(e, MUSICA_SEVERITY_ERROR, error);
    }
    catch (...)
    {
      ToError(
          MUSICA_ERROR_CATEGORY, 1, "Failed to create TUV-x instance from config string", MUSICA_SEVERITY_CRITICAL, error);
    }
  }

  GridMap *TUVX::GetGridMap(Error *error)
  {
    int error_code = 0;

    GridMap *grid_map = new GridMap(InternalGetGridMap(tuvx_, &error_code));
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to get grid map", MUSICA_SEVERITY_CRITICAL, error);
    }
    else
    {
      NoError(error);
    }
    return grid_map;
  }

  ProfileMap *TUVX::GetProfileMap(Error *error)
  {
    int error_code = 0;
    ProfileMap *profile_map = new ProfileMap(InternalGetProfileMap(tuvx_, &error_code));
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to get profile map", MUSICA_SEVERITY_CRITICAL, error);
    }
    else
    {
      NoError(error);
    }
    return profile_map;
  }

  RadiatorMap *TUVX::GetRadiatorMap(Error *error)
  {
    int error_code = 0;
    RadiatorMap *radiator_map = new RadiatorMap(InternalGetRadiatorMap(tuvx_, &error_code));
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to get radiator map", MUSICA_SEVERITY_CRITICAL, error);
    }
    else
    {
      NoError(error);
    }
    return radiator_map;
  }

  RadiationFieldUpdater *TUVX::GetRadiationFieldUpdater(Error *error)
  {
    int error_code = 0;
    int found = 0;
    void *updater_handle = InternalGetRadiationFieldUpdater(tuvx_, &found, &error_code);
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to get radiation field updater", MUSICA_SEVERITY_CRITICAL, error);
      return nullptr;
    }
    NoError(error);
    // A missing "from host" solver is an expected, recoverable outcome, not an error.
    if (!found)
      return nullptr;
    return new RadiationFieldUpdater(updater_handle);
  }

  void TUVX::GetPhotolysisRateConstantsOrdering(Mappings *mappings, Error *error)
  {
    int error_code = 0;
    InternalGetPhotolysisRateConstantsOrdering(tuvx_, mappings, &error_code);
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to get photolysis rate constants ordering", MUSICA_SEVERITY_ERROR, error);
    }
    else
    {
      NoError(error);
    }
  }

  void TUVX::GetHeatingRatesOrdering(Mappings *mappings, Error *error)
  {
    int error_code = 0;
    InternalGetHeatingRatesOrdering(tuvx_, mappings, &error_code);
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to get heating rates ordering", MUSICA_SEVERITY_ERROR, error);
    }
    else
    {
      NoError(error);
    }
  }

  void TUVX::GetDoseRatesOrdering(Mappings *mappings, Error *error)
  {
    int error_code = 0;
    InternalGetDoseRatesOrdering(tuvx_, mappings, &error_code);
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to get dose rates ordering", MUSICA_SEVERITY_ERROR, error);
    }
    else
    {
      NoError(error);
    }
  }

  void TUVX::Run(
      const double solar_zenith_angle,
      const double earth_sun_distance,
      double *const photolysis_rate_constants,
      double *const heating_rates,
      double *const dose_rates,
      double *const actinic_flux,
      double *const spectral_irradiance,
      Error *const error)
  {
    int error_code = 0;
    const double sza_degrees = solar_zenith_angle * 180.0 / std::numbers::pi;
    try
    {
      InternalRunTuvx(
          tuvx_,
          this->number_of_height_midpoints_,
          this->number_of_wavelength_midpoints_,
          sza_degrees,
          earth_sun_distance,
          photolysis_rate_constants,
          heating_rates,
          dose_rates,
          actinic_flux,
          spectral_irradiance,
          &error_code);
    }
    catch (const std::exception &e)
    {
      ToError(e, MUSICA_SEVERITY_ERROR, error);
      return;
    }
    catch (...)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to run TUV-x", MUSICA_SEVERITY_CRITICAL, error);
      return;
    }
    if (error_code != 0)
    {
      ToError(MUSICA_ERROR_CATEGORY, 1, "Failed to run TUV-x", MUSICA_SEVERITY_CRITICAL, error);
      return;
    }
  }

  int TUVX::GetPhotolysisRateConstantCount()
  {
    int error_code = 0;
    int const count = InternalGetPhotolysisRateConstantCount(tuvx_, &error_code);
    if (error_code != 0)
    {
      throw std::runtime_error("Failed to get photolysis rate constant count");
    }
    return count;
  }

  int TUVX::GetHeatingRateCount()
  {
    int error_code = 0;
    int const count = InternalGetHeatingRateCount(tuvx_, &error_code);
    if (error_code != 0)
    {
      throw std::runtime_error("Failed to get heating rate count");
    }
    return count;
  }

  int TUVX::GetDoseRateCount()
  {
    int error_code = 0;
    int const count = InternalGetDoseRateCount(tuvx_, &error_code);
    if (error_code != 0)
    {
      throw std::runtime_error("Failed to get dose rate count");
    }
    return count;
  }

  int TUVX::GetNumberOfHeightMidpoints()
  {
    int error_code = 0;
    int const count = InternalGetNumberOfHeightMidpoints(tuvx_, &error_code);
    if (error_code != 0)
    {
      throw std::runtime_error("Failed to get number of height midpoints");
    }
    return count;
  }

  int TUVX::GetNumberOfWavelengthMidpoints()
  {
    int error_code = 0;
    int const count = InternalGetNumberOfWavelengthMidpoints(tuvx_, &error_code);
    if (error_code != 0)
    {
      throw std::runtime_error("Failed to get number of wavelength midpoints");
    }
    return count;
  }

  std::string TUVX::GetVersion()
  {
    // Fortran copies the version into this buffer, so C++ owns the memory
    std::array<char, 256> buffer{};
    int version_length = 0;
    InternalGetTuvxVersion(buffer.data(), static_cast<int>(buffer.size()), &version_length);

    const auto length = std::min(static_cast<std::size_t>(std::max(version_length, 0)), buffer.size());
    return std::string(buffer.data(), length);
  }

}  // namespace musica