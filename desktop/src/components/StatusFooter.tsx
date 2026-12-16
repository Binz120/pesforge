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

      {/* Slim IDE Status Bar */}
      <footer
        className="flex h-7 items-center justify-between gap-3 border-t px-3 text-[11px]"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line)",
        }}
      >
        <div className="flex items-center gap-2 shrink-0">
          {state.loaded && state.dirty_count > 0 && (
            <button
              onClick={onRevertAll}
              disabled={saving}
              className="flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-medium disabled:opacity-40 cursor-pointer hover:bg-[var(--pf-hover)]"
              style={{ color: "var(--pf-accent_text)" }}
              title="Revert all unsaved edits"
            >
              <RotateCcw className="h-3 w-3" />
              Revert All ({state.dirty_count})
            </button>
          )}
        </div>

        <div className="flex-1 truncate font-mono text-[11px]" style={{ color: "var(--pf-dim)" }} title={statusMessage}>
          {statusMessage}
        </div>

        <button
          onClick={onSave}
          disabled={!state.loaded || state.dirty_count === 0 || saving}
          className="flex items-center gap-1.5 rounded px-2 py-0.5 text-[11px] font-semibold transition-colors disabled:opacity-35 cursor-pointer disabled:cursor-default hover:bg-[var(--pf-hover)] shrink-0"
          style={{
            color: state.dirty_count > 0 ? "var(--pf-accent_text)" : "var(--pf-dim)",
          }}
        >
          {saving ? <Loader2 className="h-3 w-3 animate-spin" /> : <Save className="h-3 w-3" />}
          Save (Ctrl+S)
        </button>
      </footer>
    </div>
  );
};
