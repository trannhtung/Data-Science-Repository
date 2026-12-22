"""Command line entry point shared by all projects."""

import argparse
import logging
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from ds_core.errors import DsError

type Command = Callable[[Path], object]


def run_cli(prog: str, commands: Mapping[str, Command], argv: Sequence[str] | None = None) -> int:
    """Dispatch ``<command> --config <path>`` and return the exit code.

    Expected errors (``DsError``) become exit code 2 with a readable message.
    Unexpected errors keep their traceback.
    """
    parser = argparse.ArgumentParser(prog=prog)
    parser.add_argument("command", choices=sorted(commands))
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    try:
        commands[args.command](args.config.resolve())
    except DsError as exc:
        logging.getLogger(prog).error("%s", exc)
        return 2
    return 0
