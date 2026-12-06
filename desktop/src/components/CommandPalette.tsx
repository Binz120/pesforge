import React, { useEffect, useState } from "react";
import { Search, User, Zap, X } from "lucide-react";
import { api } from "../api";
import type { PlayerListItem } from "../types";

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  onSelectPlayer: (index: number) => void;
  onAction: (action: string) => void;
}

const ACTIONS = [
  { id: "save", label: "Save Pending Edits to Game", shortcut: "Ctrl+S" },
  { id: "undo", label: "Undo Last Edit", shortcut: "Ctrl+Z" },
  { id: "redo", label: "Redo Edit", shortcut: "Ctrl+Y" },
  { id: "import", label: "Open / Switch Database…", shortcut: "" },
  { id: "compare", label: "Compare Two Players…", shortcut: "" },
  { id: "backups", label: "Open Backups & Restore…", shortcut: "" },
];

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  open,
  onClose,
  onSelectPlayer,
  onAction,
}) => {
  const [query, setQuery] = useState("");
  const [players, setPlayers] = useState<PlayerListItem[]>([]);

  useEffect(() => {
    if (!open) return;
    setQuery("");
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const handle = setTimeout(() => {
      api
        .queryPlayers({
          search: query,
          pos_group: "ALL",
          edited_only: false,
          hide_blank: true,
          sort_by: "ovr",
          sort_desc: true,
          offset: 0,
          limit: 12,
        })
        .then((res) => setPlayers(res.items))
        .catch(() => {});
    }, 60);
    return () => clearTimeout(handle);
  }, [open, query]);

  if (!open) return null;

  const q = query.trim().toLowerCase();
  const matchedActions = ACTIONS.filter((a) => !q || a.label.toLowerCase().includes(q));

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 backdrop-blur-xs pt-20 p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-2xl border shadow-2xl overflow-hidden"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line_strong)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          className="flex items-center gap-2.5 border-b px-4 py-3"
          style={{ borderColor: "var(--pf-line)" }}
        >
          <Search className="h-4 w-4 shrink-0" style={{ color: "var(--pf-accent)" }} />
          <input
            autoFocus
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") onClose();
              if (e.key === "Enter" && players.length > 0) {
                onSelectPlayer(players[0].index);
                onClose();
              }
            }}
            placeholder="Jump to any player, club, ID, or action…"
            className="w-full bg-transparent text-sm outline-none"
            style={{ color: "var(--pf-fg)" }}
          />
          <button
            onClick={onClose}
            className="rounded p-1 hover:brightness-125 cursor-pointer"
            style={{ color: "var(--pf-dim)" }}
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="max-h-96 overflow-y-auto p-2 space-y-3">
          {players.length > 0 && (
            <div>
              <div className="px-2 py-1 text-[10px] font-bold uppercase tracking-wider" style={{ color: "var(--pf-hint)" }}>
                Players
              </div>
              {players.map((p) => (
                <button
                  key={p.index}
                  onClick={() => {
                    onSelectPlayer(p.index);
                    onClose();
                  }}
                  className="w-full flex items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left hover:bg-[var(--pf-hover)] cursor-pointer"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <User className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--pf-dim)" }} />
                    <div className="min-w-0">
                      <div className="text-xs font-semibold truncate" style={{ color: "var(--pf-fg)" }}>
                        {p.name}
                      </div>
                      <div className="text-[11px] truncate" style={{ color: "var(--pf-hint)" }}>
                        {p.club || "Free Agent"} · ID {p.pid}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0 text-xs font-bold tabular-nums">
                    <span style={{ color: "var(--pf-dim)" }}>{p.pos}</span>
                    <span style={{ color: "var(--pf-accent_text)" }}>{p.ovr}</span>
                  </div>
                </button>
              ))}
            </div>
          )}

          {matchedActions.length > 0 && (
            <div>
              <div className="px-2 py-1 text-[10px] font-bold uppercase tracking-wider" style={{ color: "var(--pf-hint)" }}>
                Actions
              </div>
              {matchedActions.map((act) => (
                <button
                  key={act.id}
                  onClick={() => {
                    onClose();
                    onAction(act.id);
                  }}
                  className="w-full flex items-center justify-between rounded-lg px-2.5 py-2 text-left hover:bg-[var(--pf-hover)] cursor-pointer"
                >
                  <span className="flex items-center gap-2.5 text-xs font-medium" style={{ color: "var(--pf-fg)" }}>
                    <Zap className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
                    {act.label}
                  </span>
                  {act.shortcut && (
                    <kbd
                      className="rounded px-1.5 py-0.5 text-[10px] font-mono"
                      style={{ backgroundColor: "var(--pf-panel2)", color: "var(--pf-dim)" }}
                    >
                      {act.shortcut}
                    </kbd>
                  )}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
