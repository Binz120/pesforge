"""Newline-delimited JSON-RPC 2.0 stdio server for PESForge."""

from __future__ import annotations

import json
import sys
import traceback

from .session import Session


def dispatch(session: Session, method: str, params: dict):
    handlers = {
        "ping": lambda: {"ok": True, "version": "2.0.0"},
        "get_config_and_theme": lambda: session.get_config_and_theme(**params),
        "set_config": lambda: session.set_config(**params),
        "get_state": lambda: session.get_state(),
        "discover_installs": lambda: session.discover_installs(),
        "probe_pick": lambda: session.probe_pick(**params),
        "load_database": lambda: session.load_database(**params),
        "unload_database": lambda: session.unload_database(**params),
        "query_players": lambda: session.query_players(**params),
        "set_checked": lambda: session.set_checked(**params),
        "clear_checked": lambda: session.clear_checked(),
        "check_filtered": lambda: session.check_filtered(**params),
        "get_player": lambda: session.get_player(**params),
        "edit_field": lambda: session.edit_field(**params),
        "revert_field": lambda: session.revert_field(**params),
        "revert_player": lambda: session.revert_player(**params),
        "undo": lambda: session.undo(**params),
        "redo": lambda: session.redo(**params),
        "bulk_apply": lambda: session.bulk_apply(**params),
        "compare_players": lambda: session.compare_players(**params),
        "save": lambda: session.save(),
        "revert_all": lambda: session.revert_all(**params),
        "list_backups": lambda: session.list_backups(),
        "read_change_report": lambda: session.read_change_report(**params),
        "restore_backup": lambda: session.restore_backup(**params),
    }
    fn = handlers.get(method)
    if fn is None:
        raise KeyError(f"Unknown RPC method: {method}")
    return fn()


def main() -> int:
    session = Session()
    # Ensure stdout uses UTF-8 line buffering for NDJSON IPC
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req_id = None
        try:
            req = json.loads(line)
            req_id = req.get("id")
            method = req.get("method", "")
            params = req.get("params") or {}
            result = dispatch(session, method, params)
            resp = {"jsonrpc": "2.0", "id": req_id, "result": result}
        except KeyError as exc:
            resp = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": str(exc)}}
        except Exception as exc:
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32000,
                    "message": str(exc),
                    "data": traceback.format_exc(limit=4),
                },
            }
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
