# Copyright (C) 2023-2026 University Corporation for Atmospheric Research
# SPDX-License-Identifier: Apache-2.0

from typing import Any, Dict, List, Optional, Sequence, Union

import numpy as np

from ..constants import GAS_CONSTANT
from .. import backend
from .utils import is_scalar_number, species_ordering, user_defined_rate_parameters_ordering

_backend = backend.get_backend()

create_state = _backend._micm._create_state

CellValues = Union[float, int, Sequence[Union[float, int]], np.ndarray]


class State:
    """
    State class for the MICM solver. It contains the initial conditions and species concentrations.
    """

    def __init__(self, solver: Any, number_of_grid_cells: int, vector_size: int = 0):
        if number_of_grid_cells < 1:
            raise ValueError("number_of_grid_cells must be greater than 0.")
        super().__init__()
        self.__state = create_state(solver, number_of_grid_cells)
        self.__species_ordering = species_ordering(self.__state)
        self.__user_defined_rate_parameters_ordering = user_defined_rate_parameters_ordering(self.__state)
        self.__number_of_grid_cells = number_of_grid_cells
        self.__vector_size = vector_size

    def _matrix_view(self, buffer: Any, n_cols: int) -> np.ndarray:
        """Return a zero-copy 3D view of shape (n_groups, n_cols, vector_size) over a flat C++ buffer."""
        vec_size = self.__vector_size
        n_groups = (self.__number_of_grid_cells + vec_size - 1) // vec_size
        return np.asarray(buffer).reshape(n_groups, n_cols, vec_size)

    def _coerce_cell_values(self, value: Any, error_message: str) -> np.ndarray:
        """Validate and coerce a scalar or 1D sequence to a float64 array of length number_of_grid_cells."""
        if is_scalar_number(value):
            arr = np.array([value], dtype=np.float64)
        else:
            arr = np.asarray(value, dtype=np.float64)
        if arr.ndim != 1 or arr.shape[0] != self.__number_of_grid_cells:
            raise ValueError(error_message)
        return arr

    def _write_column(self, view: np.ndarray, col_idx: int, values: np.ndarray) -> None:
        """Write one column into a (n_groups, n_cols, vector_size) view without touching tail padding."""
        vec_size = self.__vector_size
        n_full, rem = divmod(self.__number_of_grid_cells, vec_size)
        if n_full:
            view[:n_full, col_idx, :] = values[: n_full * vec_size].reshape(n_full, vec_size)
        if rem:
            view[n_full, col_idx, :rem] = values[n_full * vec_size :]

    def _read_columns(self, buffer: Any, ordering: Dict[str, int]) -> Dict[str, List[float]]:
        """Read all columns from a flat C++ buffer into a name-to-list mapping."""
        n_cols = len(ordering)
        if n_cols == 0:
            return {}
        view = self._matrix_view(buffer, n_cols)
        n_cells = self.__number_of_grid_cells
        return {name: view[:, col_idx, :].ravel()[:n_cells].tolist() for name, col_idx in ordering.items()}

    def get_internal_state(self) -> Any:
        """
        Get the internal state object. This is used for passing the state to the solver.

        Returns
        -------
        _State
            Internal state object.
        """
        return self.__state

    def set_concentrations(self, concentrations: Dict[str, CellValues]):
        """
        Set the concentrations of the species in the state. Any species not in the
        dictionary will be set to zero. The concentrations can be a single value when solving
        for a single grid cell, or a list of values when solving for multiple grid cells.

        Parameters
        ----------
        concentrations : Dict[str, CellValues]
            Dictionary of species names and their concentrations.
        """
        if not concentrations:
            return
        n_species = len(self.__species_ordering)
        validated: List[tuple[int, np.ndarray]] = []
        for name, value in concentrations.items():
            if name not in self.__species_ordering:
                raise ValueError(f"Species {name} not found in the mechanism.")
            arr = self._coerce_cell_values(
                value, f"Concentration list for {name} must have length {self.__number_of_grid_cells}."
            )
            validated.append((self.__species_ordering[name], arr))
        view = self._matrix_view(self.__state.concentrations, n_species)
        for i_species, arr in validated:
            self._write_column(view, i_species, arr)

    def set_user_defined_rate_parameters(self, user_defined_rate_parameters: Dict[str, CellValues]):
        """
        Set the user-defined rate parameters in the state. Any parameter not in the
        dictionary will be set to zero. The parameters can be a single value when solving
        for a single grid cell, or a list of values when solving for multiple grid cells.

        Parameters
        ----------
        user_defined_rate_parameters : Dict[str, CellValues]
            Dictionary of user-defined rate parameter names and their values.
        """
        if not user_defined_rate_parameters:
            return
        n_params = len(self.__user_defined_rate_parameters_ordering)
        validated: List[tuple[int, np.ndarray]] = []
        for name, value in user_defined_rate_parameters.items():
            if name not in self.__user_defined_rate_parameters_ordering:
                raise ValueError(f"User-defined rate parameter {name} not found in the mechanism.")
            arr = self._coerce_cell_values(
                value,
                f"User-defined rate parameter list for {name} must have length {self.__number_of_grid_cells}.",
            )
            validated.append((self.__user_defined_rate_parameters_ordering[name], arr))
        view = self._matrix_view(self.__state.user_defined_rate_parameters, n_params)
        for i_param, arr in validated:
            self._write_column(view, i_param, arr)

    def set_conditions(
        self,
        temperatures: Optional[CellValues] = None,
        pressures: Optional[CellValues] = None,
        air_densities: Optional[CellValues] = None,
    ):
        """
        Set the conditions for the state. The individual conditions can be a single value
        when solving for a single grid cell, or a list of values when solving for multiple grid cells.
        If air density is not provided, it will be calculated from the Ideal Gas Law using the provided
        temperature and pressure. If temperature or pressure are not provided, their values will remain
        unchanged.

        Parameters
        ----------
        temperatures : Optional[CellValues]
            Temperature in Kelvin.
        pressures : Optional[CellValues]
            Pressure in Pascals.
        air_densities : Optional[CellValues]
            Air density in mol m-3. If not provided, it will be calculated from the Ideal Gas Law.
        """

        def coerce_optional(param: Optional[CellValues], name: str) -> Optional[np.ndarray]:
            if param is None:
                return None
            return self._coerce_cell_values(param, f"{name} must be a list of length {self.__number_of_grid_cells}.")

        temp_arr = coerce_optional(temperatures, "temperatures")
        pres_arr = coerce_optional(pressures, "pressures")
        dens_arr = coerce_optional(air_densities, "air_densities")

        conditions = np.asarray(self.__state.conditions)
        if temp_arr is not None:
            conditions["temperature"][:] = temp_arr
        if pres_arr is not None:
            conditions["pressure"][:] = pres_arr
        if dens_arr is not None:
            conditions["air_density"][:] = dens_arr
        else:
            conditions["air_density"][:] = conditions["pressure"] / (GAS_CONSTANT * conditions["temperature"])

    def get_concentrations(self) -> Dict[str, List[float]]:
        """
        Get the concentrations of the species in the state.

        Returns
        -------
        Dict[str, List[float]]
            Dictionary of species names and their concentrations.
        """
        return self._read_columns(self.__state.concentrations, self.__species_ordering)

    def get_user_defined_rate_parameters(self) -> Dict[str, List[float]]:
        """
        Get the user-defined rate parameters in the state.

        Returns
        -------
        Dict[str, List[float]]
            Dictionary of user-defined rate parameter names and their values.
        """
        return self._read_columns(
            self.__state.user_defined_rate_parameters, self.__user_defined_rate_parameters_ordering
        )

    def get_conditions(self) -> Dict[str, List[float]]:
        """
        Get the conditions for the state.

        Returns
        -------
        Dict[str, List[float]]
            Dictionary of conditions names and their values.
        """
        conditions = np.asarray(self.__state.conditions)
        return {
            "temperature": conditions["temperature"].tolist(),
            "pressure": conditions["pressure"].tolist(),
            "air_density": conditions["air_density"].tolist(),
        }

    def get_species_ordering(self) -> Dict[str, int]:
        """
        Get the species ordering for the state.

        Returns
        -------
        Dict[str, int]
            Dictionary of species names and their indices.
        """
        return self.__species_ordering

    def get_user_defined_rate_parameters_ordering(self) -> Dict[str, int]:
        """
        Get the user-defined rate parameters ordering for the state.

        Returns
        -------
        Dict[str, int]
            Dictionary of user-defined rate parameter names and their indices.
        """
        return self.__user_defined_rate_parameters_ordering
