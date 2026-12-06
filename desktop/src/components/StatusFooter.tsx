import React, { useState } from "react";
import { AlertTriangle, Save, RotateCcw, Loader2, X } from "lucide-react";
import type { AppState } from "../types";

interface StatusFooterProps {
  state: AppState;
  statusMessage: string;
  saving: boolean;
  onSave: () => void;
  onRevertAll: () => void;
}

export const StatusFooter: React.FC<StatusFooterProps> = ({
  state,
  statusMessage,
  saving,
  onSave,
  onRevertAll,
}) => {
  const [bannerDismissed, setBannerDismissed] = useState(false);

  return (
    <div className="shrink-0">
      {/* Dedicated EDIT00000000 Override Warning Banner */}
      {state.loaded && state.edit_saves.length > 0 && !bannerDismissed && (
        <div
          className="flex items-center justify-between gap-3 border-t px-4 py-1.5 text-xs"
          style={{
            backgroundColor: "color-mix(in srgb, var(--pf-warn) 14%, var(--pf-panel))",
            borderColor: "color-mix(in srgb, var(--pf-warn) 45%, var(--pf-line))",
            color: "var(--pf-fg)",
          }}
        >
          <div className="flex items-center gap-2 min-w-0">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--pf-warn)" }} />
            <span className="truncate">
              <strong>In-game EDIT00000000 detected:</strong> the game layers Edit-mode saves over
              the CPK on boot ({state.edit_saves[0]}). Move it aside to see CPK edits in-game.
            </span>
          </div>
          <button
            onClick={() => setBannerDismissed(true)}
            className="rounded p-0.5 hover:brightness-125 cursor-pointer shrink-0"
            style={{ color: "var(--pf-dim)" }}
            aria-label="Dismiss warning"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Main Footer Bar */}
      <footer
        className="flex h-11 items-center justify-between gap-3 border-t px-4"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line)",
        }}
      >
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={onRevertAll}
            disabled={!state.loaded || state.dirty_count === 0 || saving}
            className="flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium disabled:opacity-40 cursor-pointer disabled:cursor-default hover:brightness-110"
            style={{
              backgroundColor: "var(--pf-panel2)",
              borderColor: "var(--pf-line_strong)",
              color: "var(--pf-fg)",
            }}
          >
            <RotateCcw className="h-3 w-3" />
            Revert All
          </button>

          {state.dirty_count > 0 && (
            <span
              className="rounded-full border px-2.5 py-0.5 text-[11px] font-bold tabular-nums"
              style={{
                backgroundColor: "var(--pf-dirty)",
                borderColor: "var(--pf-accent)",
                color: "var(--pf-accent_text)",
              }}
            >
              {state.dirty_count} edit{state.dirty_count === 1 ? "" : "s"} ({state.dirty_players} player
              {state.dirty_players === 1 ? "" : "s"})
            </span>
          )}
        </div>

        <div className="flex-1 truncate text-xs" style={{ color: "var(--pf-dim)" }} title={statusMessage}>
          {statusMessage}
        </div>

        <button
          onClick={onSave}
          disabled={!state.loaded || state.dirty_count === 0 || saving}
          className="flex items-center gap-2 rounded-lg px-4 py-1.5 text-xs font-bold transition-all disabled:opacity-40 cursor-pointer disabled:cursor-default hover:brightness-110 shrink-0"
          style={{
            backgroundColor: state.dirty_count > 0 ? "var(--pf-accent)" : "var(--pf-panel2)",
            color: state.dirty_count > 0 ? "var(--pf-ink)" : "var(--pf-dim)",
          }}
        >
          {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
          Save to Game (Ctrl+S)
        </button>
      </footer>
    </div>
  );
};
