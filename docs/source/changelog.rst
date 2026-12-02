Changelog
=========

Version 0.19.0
--------------

- ``musica-cli --convert`` now converts a ``v0`` export from Chemistry Cafe to ``v1`` with no
  manual edits. The converted reactions keep their names. A ``v0`` ``USER_DEFINED`` reaction
  with a ``__TERNARY_CHEMICAL_ACTIVATION_JPL19`` key becomes a
  ``TERNARY_CHEMICAL_ACTIVATION_JPL19`` reaction. The converted configuration has version
  ``1.4.0``. (`#1150 <https://github.com/NCAR/musica/pull/1150>`_)
- The pkg-config file no longer links ``fmt``.
  (`#1147 <https://github.com/NCAR/musica/pull/1147>`_)
- The Binder environment uses Python 3.12, so the Binder build works again.
  (`#1145 <https://github.com/NCAR/musica/pull/1145>`_)

Version 0.18.0
--------------

Version 0.18.0 was a Python-only release. It has no GitHub release.

Breaking Changes
^^^^^^^^^^^^^^^^

- The JavaScript parse functions now return an object with the ``mechanism`` and the ``errors``.
  The mechanism has all the items that the parser can build, also when the configuration has
  errors. (`#1137 <https://github.com/NCAR/musica/pull/1137>`_)
- The API no longer uses the ``micm::System`` class.
  (`#1135 <https://github.com/NCAR/musica/pull/1135>`_)
- The configuration data is now in the separate ``musica-data`` Python package.
  (`#1105 <https://github.com/NCAR/musica/pull/1105>`_)
- A CARMA vertical transport calculation now requires 2 or more vertical levels.
  (`#1134 <https://github.com/NCAR/musica/pull/1134>`_)

Mechanism Configuration
^^^^^^^^^^^^^^^^^^^^^^^

- A mechanism can have ``other properties``.
  (`#1090 <https://github.com/NCAR/musica/pull/1090>`_)
- The parser returns other properties with their types and their nested structure in C++,
  Python, and JavaScript. (`#1093 <https://github.com/NCAR/musica/pull/1093>`_)
- ``Mechanism.validate()`` is available in Python, JavaScript, and Julia. Each error has a JSON
  Pointer path to the object that causes it.
  (`#1115 <https://github.com/NCAR/musica/pull/1115>`_,
  `#1125 <https://github.com/NCAR/musica/pull/1125>`_,
  `#1140 <https://github.com/NCAR/musica/pull/1140>`_)
- ``Phase.add()`` adds a species to a phase with its phase properties, for example the density
  and the diffusion coefficient. (`#1119 <https://github.com/NCAR/musica/pull/1119>`_)
- MICM now gets the absolute tolerance of each species from the configuration. Before, MICM used
  1e-3 for all species. (`#1136 <https://github.com/NCAR/musica/pull/1136>`_)
- The TROE reactions, PAN, and M in ``t1s2.json`` are correct.
  (`#1139 <https://github.com/NCAR/musica/pull/1139>`_)

Emissions
^^^^^^^^^

- The emissions code is in the ``emissions/`` directory, and a pimpl hides the MIEM engine.
  (`#1127 <https://github.com/NCAR/musica/pull/1127>`_,
  `#1128 <https://github.com/NCAR/musica/pull/1128>`_)
- The emissions API gives a flux for each vertical level.
  (`#1129 <https://github.com/NCAR/musica/pull/1129>`_)
- The emissions API accepts an environment struct, for the biogenic emissions.
  (`#1130 <https://github.com/NCAR/musica/pull/1130>`_)

CARMA
^^^^^

- The Python API has more descriptive group names, correct unit conversions, and a new
  function that returns diagnostics. (`#1113 <https://github.com/NCAR/musica/pull/1113>`_)

Python Packages
^^^^^^^^^^^^^^^

- Wheels are available for Python 3.11 to 3.15.
  (`#1102 <https://github.com/NCAR/musica/pull/1102>`_)
- The wheels are smaller. They do not contain duplicate libraries, and the Windows wheels use
  reference LAPACK in place of OpenBLAS.
  (`#1095 <https://github.com/NCAR/musica/pull/1095>`_,
  `#1096 <https://github.com/NCAR/musica/pull/1096>`_,
  `#1097 <https://github.com/NCAR/musica/pull/1097>`_,
  `#1098 <https://github.com/NCAR/musica/pull/1098>`_)
- ``ephem`` replaces ``pvlib`` for the solar zenith angle.
  (`#1108 <https://github.com/NCAR/musica/pull/1108>`_)

Build and Development
^^^^^^^^^^^^^^^^^^^^^

- MUSICA no longer uses ``fmt``, and it is easier to build on Derecho.
  (`#1121 <https://github.com/NCAR/musica/pull/1121>`_)
- ``ruff`` replaces ``autopep8``, and the CI runs the tests and the lint checks only for the
  languages that a pull request changes.
  (`#1122 <https://github.com/NCAR/musica/pull/1122>`_,
  `#1126 <https://github.com/NCAR/musica/pull/1126>`_)
- The source code and the documentation use only ASCII characters.
  (`#1117 <https://github.com/NCAR/musica/pull/1117>`_)
- The documentation no longer has links only for CESM, or the MUSICAv0 citation.
  (`#1132 <https://github.com/NCAR/musica/pull/1132>`_)

Earlier Versions
----------------

For the changes in earlier versions, see the
`GitHub releases <https://github.com/NCAR/musica/releases>`_.
