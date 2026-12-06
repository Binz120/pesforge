import React, { useState, useRef, useEffect } from "react";
import {
  Database,
  Undo2,
  Redo2,
  Settings,
  Command,
  Archive,
  GitCompareArrows,
  FolderOpen,
  X,
  Sun,
  Moon,
  Monitor,
} from "lucide-react";
import type { AppState, ConfigAndTheme } from "../types";
import { BrandLockup } from "./BrandMark";

interface HeaderProps {
  state: AppState;
  themeState: ConfigAndTheme | null;
  onOpenImport: () => void;
  onUnload: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onOpenCommandPalette: () => void;
  onOpenBackups: () => void;
  onOpenCompare: () => void;
  onUpdateConfig: (changes: Record<string, unknown>) => void;
}

export const Header: React.FC<HeaderProps> = ({
  state,
  themeState,
  onOpenImport,
  onUnload,
  onUndo,
  onRedo,
  onOpenCommandPalette,
  onOpenBackups,
  onOpenCompare,
  onUpdateConfig,
}) => {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const popRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!settingsOpen) return;
    const onDocClick = (e: MouseEvent) => {
      if (popRef.current && !popRef.current.contains(e.target as Node)) {
        setSettingsOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, [settingsOpen]);

  const currentMode = (themeState?.config.mode || "").toLowerCase();

  return (
    <header
      className="flex h-12 shrink-0 items-center justify-between border-b px-4 gap-3"
      style={{
        backgroundColor: "var(--pf-panel)",
        borderColor: "var(--pf-line)",
      }}
    >
      {/* Left: Brand + Database Switcher */}
      <div className="flex items-center gap-3 min-w-0">
        <BrandLockup markSize={28} titleSize="sm" />

        <div className="h-4 w-px shrink-0" style={{ backgroundColor: "var(--pf-line)" }} />

        {state.loaded ? (
          <div className="flex items-center gap-1.5 min-w-0">
            <button
              onClick={onOpenImport}
              className="flex items-center gap-2 rounded-lg border px-2.5 py-1 text-xs transition-colors hover:brightness-110 cursor-pointer min-w-0"
              style={{
                backgroundColor: "var(--pf-panel2)",
                borderColor: "var(--pf-line_strong)",
                color: "var(--pf-fg)",
              }}
              title={`Switch database (${state.source})`}
            >
              <Database className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--pf-accent)" }} />
              <span
                className="rounded px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider shrink-0"
                style={{
                  backgroundColor: "color-mix(in srgb, var(--pf-accent) 18%, transparent)",
                  color: "var(--pf-accent_text)",
                }}
              >
                {state.short_label}
              </span>
              <span className="truncate font-medium max-w-[200px]">{state.source_name}</span>
            </button>
            <button
              onClick={onUnload}
              className="flex h-7 w-7 items-center justify-center rounded-lg border transition-colors hover:brightness-125 cursor-pointer"
              style={{
                backgroundColor: "transparent",
                borderColor: "var(--pf-line)",
                color: "var(--pf-dim)",
              }}
              title="Unload database"
              aria-label="Unload database"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        ) : (
          <button
            onClick={onOpenImport}
            className="flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors hover:brightness-110 cursor-pointer"
            style={{
              backgroundColor: "var(--pf-panel2)",
              borderColor: "var(--pf-line_strong)",
              color: "var(--pf-fg)",
            }}
          >
            <FolderOpen className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
            <span>Open Database…</span>
          </button>
        )}
      </div>

      {/* Right: Studio Actions */}
      <div className="flex items-center gap-1.5 shrink-0">
        {state.loaded && (
          <>
            <button
              onClick={onOpenCommandPalette}
              className="flex items-center gap-2 rounded-lg border px-2.5 py-1 text-xs transition-colors hover:brightness-110 cursor-pointer mr-1"
              style={{
                backgroundColor: "var(--pf-bg)",
                borderColor: "var(--pf-line_strong)",
                color: "var(--pf-dim)",
              }}
              title="Command Palette (Ctrl+K)"
            >
              <Command className="h-3 w-3" />
              <span className="hidden sm:inline">Jump / Actions</span>
              <kbd
                className="rounded px-1 text-[10px] font-mono"
                style={{ backgroundColor: "var(--pf-panel2)", color: "var(--pf-hint)" }}
              >
                Ctrl+K
              </kbd>
            </button>

            <div
              className="flex items-center rounded-lg border overflow-hidden"
              style={{ borderColor: "var(--pf-line_strong)", backgroundColor: "var(--pf-panel2)" }}
            >
              <button
                onClick={onUndo}
                disabled={!state.can_undo}
                className="flex h-7 w-7 items-center justify-center transition-colors disabled:opacity-35 hover:brightness-125 cursor-pointer disabled:cursor-default"
                style={{ color: "var(--pf-fg)" }}
                title={state.can_undo ? `Undo: ${state.undo_desc} (Ctrl+Z)` : "Nothing to undo"}
                aria-label="Undo"
              >
                <Undo2 className="h-3.5 w-3.5" />
              </button>
              <div className="h-4 w-px" style={{ backgroundColor: "var(--pf-line)" }} />
              <button
                onClick={onRedo}
                disabled={!state.can_redo}
                className="flex h-7 w-7 items-center justify-center transition-colors disabled:opacity-35 hover:brightness-125 cursor-pointer disabled:cursor-default"
                style={{ color: "var(--pf-fg)" }}
                title={state.can_redo ? `Redo: ${state.redo_desc} (Ctrl+Y)` : "Nothing to redo"}
                aria-label="Redo"
              >
                <Redo2 className="h-3.5 w-3.5" />
              </button>
            </div>

            <button
              onClick={onOpenCompare}
              className="flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors hover:brightness-110 cursor-pointer"
              style={{
                backgroundColor: "var(--pf-panel2)",
                borderColor: "var(--pf-line_strong)",
                color: "var(--pf-fg)",
              }}
              title="Compare two players side-by-side"
            >
              <GitCompareArrows className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
              <span className="hidden md:inline">Compare</span>
            </button>
          </>
        )}

        <button
          onClick={onOpenBackups}
          className="flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors hover:brightness-110 cursor-pointer"
          style={{
            backgroundColor: "var(--pf-panel2)",
            borderColor: "var(--pf-line_strong)",
            color: "var(--pf-fg)",
          }}
          title="View & restore backups"
        >
          <Archive className="h-3.5 w-3.5" style={{ color: "var(--pf-dim)" }} />
          <span className="hidden md:inline">Backups</span>
        </button>

        {/* Settings Popover */}
        <div className="relative" ref={popRef}>
          <button
            onClick={() => setSettingsOpen((v) => !v)}
            className="flex h-7 w-7 items-center justify-center rounded-lg border transition-colors hover:brightness-110 cursor-pointer"
            style={{
              backgroundColor: settingsOpen ? "var(--pf-sel)" : "var(--pf-panel2)",
              borderColor: settingsOpen ? "var(--pf-accent)" : "var(--pf-line_strong)",
              color: "var(--pf-fg)",
            }}
            title="Theme, Palette & Backup settings"
            aria-label="Settings"
          >
            <Settings className="h-3.5 w-3.5" />
          </button>

          {settingsOpen && themeState && (
            <div
              className="absolute right-0 top-9 z-50 w-72 rounded-xl border p-3.5 shadow-2xl"
              style={{
                backgroundColor: "var(--pf-panel2)",
                borderColor: "var(--pf-line_strong)",
              }}
            >
              <div className="text-xs font-bold uppercase tracking-wider mb-3" style={{ color: "var(--pf-accent_text)" }}>
                Appearance & Studio
              </div>

              {/* Theme Mode */}
              <div className="mb-3">
                <label className="block text-[11px] font-medium mb-1.5" style={{ color: "var(--pf-dim)" }}>
                  Color Mode
                </label>
                <div
                  className="grid grid-cols-3 rounded-lg p-0.5 border"
                  style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line)" }}
                >
                  {[
                    { id: "", label: "System", Icon: Monitor },
                    { id: "dark", label: "Dark", Icon: Moon },
                    { id: "light", label: "Light", Icon: Sun },
                  ].map(({ id, label, Icon }) => {
                    const active = currentMode === id;
                    return (
                      <button
                        key={label}
                        onClick={() => onUpdateConfig({ mode: id })}
                        className="flex items-center justify-center gap-1 rounded-md py-1 text-xs font-medium transition-colors cursor-pointer"
                        style={{
                          backgroundColor: active ? "var(--pf-accent)" : "transparent",
                          color: active ? "var(--pf-ink)" : "var(--pf-dim)",
                        }}
                      >
                        <Icon className="h-3 w-3" />
                        {label}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Palette */}
              <div className="mb-3">
                <label className="block text-[11px] font-medium mb-1.5" style={{ color: "var(--pf-dim)" }}>
                  Studio Palette
                </label>
                <div className="grid grid-cols-2 gap-1.5">
                  {themeState.palettes.map((p) => {
                    const active = themeState.palette === p.id;
                    const swatch: Record<string, string> = {
                      amber: "#f0a63f",
                      crimson: "#f2586e",
                      ice: "#52c7f2",
                      pitch: "#5cd995",
                    };
                    return (
                      <button
                        key={p.id}
                        onClick={() => onUpdateConfig({ theme: p.id })}
                        className="flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs font-medium cursor-pointer"
                        style={{
                          backgroundColor: active ? "var(--pf-sel)" : "var(--pf-bg)",
                          borderColor: active ? "var(--pf-accent)" : "var(--pf-line)",
                          color: "var(--pf-fg)",
                        }}
                      >
                        <span
                          className="h-3 w-3 rounded-full shrink-0"
                          style={{ backgroundColor: swatch[p.id] || "#f0a63f" }}
                        />
                        {p.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Backups & Blank slots */}
              <div className="space-y-2.5 border-t pt-2.5" style={{ borderColor: "var(--pf-line)" }}>
                <div className="flex items-center justify-between">
                  <span className="text-xs" style={{ color: "var(--pf-dim)" }}>
                    Keep backups (0 = all)
                  </span>
                  <input
                    type="number"
                    min={0}
                    max={500}
                    value={themeState.config.max_backups}
                    onChange={(e) =>
                      onUpdateConfig({ max_backups: Math.max(0, Number(e.target.value) || 0) })
                    }
                    className="w-16 rounded-md border px-2 py-0.5 text-right text-xs tabular-nums outline-none"
                    style={{
                      backgroundColor: "var(--pf-bg)",
                      borderColor: "var(--pf-line_strong)",
                      color: "var(--pf-fg)",
                    }}
                  />
                </div>
                <label className="flex items-center justify-between cursor-pointer">
                  <span className="text-xs" style={{ color: "var(--pf-dim)" }}>
                    Hide blank player slots
                  </span>
                  <input
                    type="checkbox"
                    checked={Boolean(themeState.config.hide_blank_slots)}
                    onChange={(e) => onUpdateConfig({ hide_blank_slots: e.target.checked })}
                    className="accent-[var(--pf-accent)]"
                  />
                </label>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
