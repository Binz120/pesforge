"""Unified headless CLI entry point (`pesforge-cli`)."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in ("2015", "pes2015"):
        from . import pes2015
        return pes2015.main(args[1:])
    if args and args[0] in ("2021", "pes2021", "spfl"):
        from . import pes2021
        return pes2021.main(args[1:])
    if args and args[0] in ("-h", "--help", "help"):
        print("usage: pesforge-cli [2021|2015] <flags>\n"
              "  2021 (default): --find, --show, --set, --export, --import, --squad, --transfer, --shirt, --coaches, --stadium\n"
              "  2015:           --tables, --find, --show, --set, --teams, --set-team, --coaches, --squads, --set-squad, --backups, --restore")
        return 0
    from . import pes2021
    return pes2021.main(args)


if __name__ == "__main__":
    raise SystemExit(main())
