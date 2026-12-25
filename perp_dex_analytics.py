"""Read-only perpetual DEX analytics."""

import argparse

from perp_dex_toolkit import __version__, simulator
from perp_dex_toolkit._common import positive


def main(argv=None):
    parser = argparse.ArgumentParser(prog="perp-dex-analytics", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    sim = commands.add_parser("simulate", help=simulator.__doc__, description=simulator.__doc__)
    sim.add_argument("--deposit", type=positive, required=True, help="USD from 50 to 100000")
    sim.add_argument("--leverage", type=positive, default=10, help="positive multiple (default 10)")
    sim.add_argument("--days", type=int, default=30, help="positive whole UTC days (default 30)")
    sim.add_argument("--format", choices=("table", "json", "markdown", "csv"), default="table")
    sim.add_argument("--offline", action="store_true", help="use $22/M for US500 without HTTP")
    args = parser.parse_args(argv)
    try:
        result = simulator.simulate(args.deposit, args.leverage, args.days, offline=args.offline)
    except ValueError as exc:
        sim.error(str(exc))
    simulator.print_result(result, args.format)


if __name__ == "__main__":
    main()
