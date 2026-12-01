import argparse
import datetime
import logging
import shutil
import os
import sys
from musica import Examples
from musica.mechanism_configuration import parse, Version
from musica.mechanism_configuration.reactions.user_defined import UserDefined
from musica.mechanism_configuration.reactions.ternary_chemical_activation_jpl19 import TernaryChemicalActivationJPL19
import musica.examples
import importlib.resources as ir
import musica


def versions():
    return f"musica {musica.__version__} (MICM {musica.micm.__version__}, TUV-x {musica.tuvx.__version__}, CARMA {musica.carma.__version__})"


def format_examples_help(examples):
    return "\n".join(f"{e.short_name}: {e.description}" for e in examples)


def parse_arguments():
    parser = argparse.ArgumentParser(description="musica CLI", formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument(
        "-e",
        "--example",
        type=str,
        choices=[e.short_name for e in Examples],
        help=f"Name of the example to copy out.\nAvailable examples:\n{format_examples_help(Examples)}",
    )
    parser.add_argument("-o", "--output", type=str, help=("Path to save the output to."))
    parser.add_argument(
        "-v", "--verbose", action="count", default=0, help="Increase logging verbosity. Use -v for info, -vv for debug."
    )
    parser.add_argument(
        "--version",
        action="version",
        version=versions(),
    )
    parser.add_argument("--convert", type=str, help="Path to a musica v0 configuration to convert to v1 format.")
    return parser, parser.parse_args()


def setup_logging(verbosity):
    log_level = logging.DEBUG if verbosity >= 2 else logging.INFO if verbosity == 1 else logging.CRITICAL
    datefmt = "%Y-%m-%d %H:%M:%S"
    format_string = "%(asctime)s - %(levelname)s - %(module)s.%(funcName)s - %(message)s"
    formatter = logging.Formatter(format_string, datefmt=datefmt)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)
    logging.basicConfig(level=log_level, handlers=[console_handler])


def copy_example(logger, example_arg, output_path):
    example = next((e for e in Examples if e.short_name == example_arg), None)
    if not example:
        raise ValueError(f"Example '{example_arg}' not found.")

    logger.info(f"Copying example: {example} to {output_path}")

    with ir.path(musica.examples, example.path) as example_path:
        logger.info(f"Copying example from {example_path} to {output_path}")
        shutil.copy(example_path, output_path)


def convert_configuration(logger, configuration, output_path):
    logger.info(f"Converting configuration: {configuration} to {output_path}")
    if not os.path.exists(configuration):
        raise ValueError(f"Configuration file '{configuration}' does not exist.")

    mechanism = parse(configuration)
    mechanism.reactions = [_user_defined_to_jpl19(r) for r in mechanism.reactions]
    # The parser stamps the source version (0.0.0 for a v0 config); this command emits a
    # v1 document, so re-label it as v1.4 (the newest v1; it allows all reaction types).
    mechanism.version = Version(1, 4, 0)
    mechanism.export(output_path)


JPL19_KEY = "__TERNARY_CHEMICAL_ACTIVATION_JPL19"
MOLECULES_CM3_PER_MOL_M3 = 6.02214076e23 * 1.0e-6


def _user_defined_to_jpl19(reaction):
    """Replaces a v0 USER_DEFINED reaction that has JPL-19 parameters with a v1 JPL-19 reaction.

    v0 has no JPL-19 type, so a v0 configuration gives the parameters (in molecule cm-3 units)
    in the "__TERNARY_CHEMICAL_ACTIVATION_JPL19" object of a USER_DEFINED reaction.
    """
    if not isinstance(reaction, UserDefined):
        return reaction
    properties = dict(reaction.other_properties)
    parameters = properties.pop(JPL19_KEY, None)
    if parameters is None:
        return reaction
    jpl19 = TernaryChemicalActivationJPL19(name=reaction.name, other_properties=properties,
                                           **{k: float(v) for k, v in parameters.items()})
    jpl19._cpp.reactants = reaction._cpp.reactants
    jpl19._cpp.products = reaction._cpp.products
    jpl19._cpp.gas_phase = reaction._cpp.gas_phase
    # k0 includes [M]; kinf and kint have the order of the reaction without [M]
    order = sum(r.coefficient for r in jpl19._cpp.reactants)
    jpl19.k0_A *= MOLECULES_CM3_PER_MOL_M3 ** order
    jpl19.kinf_A *= MOLECULES_CM3_PER_MOL_M3 ** (order - 1)
    jpl19.kint_A *= MOLECULES_CM3_PER_MOL_M3 ** (order - 1)
    return jpl19


def main():
    start = datetime.datetime.now()

    parser, args = parse_arguments()
    setup_logging(args.verbose)

    logger = logging.getLogger(__name__)

    logger.debug(f"{__file__}")
    logger.info(f"Start time: {start}")

    logger.debug(f"Working directory = {os.getcwd()}")

    # Figure out what action we are doing. We are either converting or copying an example.
    convert = args.convert
    example_arg = args.example
    output = args.output

    # sys.argv includes a list of elements starting with the program
    if len(sys.argv) < 2:
        parser.print_help()
        sys.exit(0)

    if convert and example_arg:
        raise ValueError("Cannot specify both --convert and --example. Choose one.")

    if not output:
        logger.debug("No output path specified, using current directory.")
        output = "."

    if convert:
        convert_configuration(logger, convert, output)
    else:
        copy_example(logger, example_arg, output)

    end = datetime.datetime.now()
    logger.info(f"End time: {end}")
    logger.info(f"Elapsed time: {end - start} seconds")


if __name__ == "__main__":
    main()
