import React from "react";
import { Undo2, Redo2, Save, Loader2, X, FolderOpen, Command } from "lucide-react";
import type { AppState } from "../types";
import { BrandMark } from "./BrandMark";

interface HeaderProps {
  state: AppState;
  saving: boolean;
  onOpenImport: () => void;
  onUnload: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onSave: () => void;
  onOpenCommandPalette: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  state,
  saving,
  onOpenImport,
  onUnload,
  onUndo,
  onRedo,
  onSave,
  onOpenCommandPalette,
}) => {
  return (
    <header
      className="flex h-10 shrink-0 items-center justify-between border-b px-3 gap-3"
      style={{
        backgroundColor: "var(--pf-panel)",
        borderColor: "var(--pf-line)",
      }}
    >
      {/* Left: Brand + Breadcrumb */}
      <div className="flex items-center gap-2 min-w-0">
        <div className="flex items-center gap-2 shrink-0">
          <BrandMark size={22} />
          <span
            className="font-display text-[13px] font-bold tracking-tight"
            style={{ color: "var(--pf-fg)" }}
          >
            PESForge <span style={{ color: "var(--pf-accent_text)" }}>Studio</span>
          </span>
        </div>

        {state.loaded ? (
          <div className="flex items-center gap-1.5 min-w-0 text-xs">
            <span style={{ color: "var(--pf-hint)" }}>/</span>
            <button
              onClick={onOpenImport}
              className="flex items-center gap-1.5 rounded px-1.5 py-0.5 transition-colors hover:bg-[var(--pf-hover)] cursor-pointer min-w-0"
              style={{ color: "var(--pf-dim)" }}
              title={`Switch database (${state.source})`}
            >
              <span className="font-medium shrink-0">{state.short_label}</span>
              <span style={{ color: "var(--pf-hint)" }}>/</span>
              <span className="truncate font-mono text-[11px] max-w-[240px]" style={{ color: "var(--pf-fg)" }}>
                {state.source_name}
              </span>
            </button>
            <button
              onClick={onUnload}
              className="flex h-5 w-5 items-center justify-center rounded transition-colors hover:bg-[var(--pf-hover)] cursor-pointer"
              style={{ color: "var(--pf-hint)" }}
              title="Unload database"
              aria-label="Unload database"
            >
              <X className="h-3 w-3" />
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-1.5 text-xs">
            <span style={{ color: "var(--pf-hint)" }}>/</span>
            <button
              onClick={onOpenImport}
              className="flex items-center gap-1.5 rounded px-1.5 py-0.5 transition-colors hover:bg-[var(--pf-hover)] cursor-pointer"
              style={{ color: "var(--pf-dim)" }}
            >
              <FolderOpen className="h-3 w-3" style={{ color: "var(--pf-accent)" }} />
              <span>Open Database…</span>
            </button>
          </div>
        )}
      </div>

      {/* Right: Unsaved pill + Undo/Redo + Save */}
      <div className="flex items-center gap-2 shrink-0">
        {state.loaded && (
          <>
            {state.dirty_count > 0 && (
              <span
                className="flex items-center gap-1.5 rounded border px-2 py-0.5 text-[11px] font-medium tabular-nums"
                style={{
                  backgroundColor: "var(--pf-dirty)",
                  borderColor: "var(--pf-line_strong)",
                  color: "var(--pf-accent_text)",
                }}
              >
                <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: "var(--pf-accent)" }} />
                {state.dirty_count} unsaved edit{state.dirty_count === 1 ? "" : "s"}
              </span>
            )}

            <button
              onClick={onOpenCommandPalette}
              className="hidden sm:flex items-center gap-1.5 rounded border px-2 py-0.5 text-[11px] transition-colors hover:bg-[var(--pf-hover)] cursor-pointer"
              style={{
                backgroundColor: "var(--pf-bg)",
                borderColor: "var(--pf-line)",
                color: "var(--pf-dim)",
              }}
              title="Command Palette (Ctrl+K)"
            >
              <Command className="h-3 w-3" />
              <kbd className="font-mono text-[10px]" style={{ color: "var(--pf-hint)" }}>
                Ctrl+K
              </kbd>
            </button>

            <div
              className="flex items-center rounded border overflow-hidden"
              style={{ borderColor: "var(--pf-line)", backgroundColor: "var(--pf-bg)" }}
            >
              <button
                onClick={onUndo}
                disabled={!state.can_undo}
                className="flex h-6 w-6 items-center justify-center transition-colors disabled:opacity-35 hover:bg-[var(--pf-hover)] cursor-pointer disabled:cursor-default"
                style={{ color: "var(--pf-fg)" }}
                title={state.can_undo ? `Undo: ${state.undo_desc} (Ctrl+Z)` : "Nothing to undo"}
                aria-label="Undo"
              >
                <Undo2 className="h-3 w-3" />
              </button>
              <div className="h-3.5 w-px" style={{ backgroundColor: "var(--pf-line)" }} />
              <button
                onClick={onRedo}
                disabled={!state.can_redo}
                className="flex h-6 w-6 items-center justify-center transition-colors disabled:opacity-35 hover:bg-[var(--pf-hover)] cursor-pointer disabled:cursor-default"
                style={{ color: "var(--pf-fg)" }}
                title={state.can_redo ? `Redo: ${state.redo_desc} (Ctrl+Y)` : "Nothing to redo"}
                aria-label="Redo"
              >
                <Redo2 className="h-3 w-3" />
              </button>
            </div>

            <button
              onClick={onSave}
              disabled={state.dirty_count === 0 || saving}
              className="flex items-center gap-1.5 rounded px-3 py-1 text-xs font-bold transition-all disabled:opacity-40 cursor-pointer disabled:cursor-default hover:brightness-110"
              style={{
                backgroundColor: state.dirty_count > 0 ? "var(--pf-accent)" : "var(--pf-panel2)",
                color: state.dirty_count > 0 ? "var(--pf-ink)" : "var(--pf-dim)",
              }}
              title="Save changes to game (Ctrl+S)"
            >
              {saving ? <Loader2 className="h-3 w-3 animate-spin" /> : <Save className="h-3 w-3" />}
              <span>Save</span>
            </button>
          </>
        )}
      </div>
    </header>
  );
};
