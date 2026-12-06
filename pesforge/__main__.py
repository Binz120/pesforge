"""Entry point for `python3 -m pesforge`."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "--rpc":
        from pesforge.rpc.server import main as rpc_main
        return rpc_main()
    if args and args[0] == "--cli":
        from pesforge.cli.main import main as cli_main
        return cli_main(args[1:])
    if args and args[0] == "--check":
        from pesforge.core.detect import discover_installs
        installs = discover_installs()
        if not installs:
            print("PESForge: no local installs auto-detected")
        for item in installs:
            print(f"{item['label']:<30} {item['path']}")
        return 0
    print("PESForge v2.0 — use --rpc (JSON-RPC daemon), --cli (headless CLI), or --check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
