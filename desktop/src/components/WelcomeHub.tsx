import React, { useEffect, useState } from "react";
import { open as openDialog } from "@tauri-apps/plugin-dialog";
import { getCurrentWebviewWindow } from "@tauri-apps/api/webviewWindow";
import {
  FolderOpen,
  FileArchive,
  Sparkles,
  Clock,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Upload,
  X,
} from "lucide-react";
import { api } from "../api";
import type { DiscoverResult, ProbeResult } from "../types";
import { BrandMark } from "./BrandMark";

interface WelcomeHubProps {
  modal?: boolean;
  currentSource?: string;
  onClose?: () => void;
  onLoaded: (path: string) => Promise<void>;
}

export const WelcomeHub: React.FC<WelcomeHubProps> = ({
  modal = false,
  currentSource,
  onClose,
  onLoaded,
}) => {
  const [discover, setDiscover] = useState<DiscoverResult | null>(null);
  const [probe, setProbe] = useState<ProbeResult | null>(null);
  const [probing, setProbing] = useState(false);
  const [loadingPath, setLoadingPath] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .discoverInstalls()
      .then(setDiscover)
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (currentSource) {
      runProbe(currentSource);
    }
  }, [currentSource]);

  useEffect(() => {
    let unlisten: (() => void) | undefined;
    try {
      const win = getCurrentWebviewWindow();
      win
        .onDragDropEvent((event) => {
          if (event.payload.type === "over") {
            setDragActive(true);
          } else if (event.payload.type === "leave") {
            setDragActive(false);
          } else if (event.payload.type === "drop") {
            setDragActive(false);
            const first = event.payload.paths?.[0];
            if (first) runProbe(first);
          }
        })
        .then((fn) => {
          unlisten = fn;
        });
    } catch {
      // Ignore outside Tauri runtime
    }
    return () => {
      if (unlisten) unlisten();
    };
  }, []);

  async function runProbe(path: string) {
    setError(null);
    setProbing(true);
    try {
      const res = await api.probePick(path);
      setProbe(res);
    } catch (e) {
      setError(String(e));
    } finally {
      setProbing(false);
    }
  }

  async function pickFile() {
    const selected = await openDialog({
      title: "Select a PES database CPK or option file",
      defaultPath: discover?.start_folder,
      multiple: false,
      directory: false,
      filters: [
        {
          name: "PES Databases",
          extensions: ["cpk"],
        },
        {
          name: "All Files",
          extensions: ["*"],
        },
      ],
    });
    if (typeof selected === "string" && selected) {
      await runProbe(selected);
    }
  }

  async function pickFolder() {
    const selected = await openDialog({
      title: "Select a PES game install, Data/, or download/ folder",
      defaultPath: discover?.start_folder,
      multiple: false,
      directory: true,
    });
    if (typeof selected === "string" && selected) {
      await runProbe(selected);
    }
  }

  async function handleLoad(path: string) {
    setError(null);
    setLoadingPath(path);
    try {
      await onLoaded(path);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoadingPath(null);
    }
  }

  const content = (
    <div
      className={`w-full ${modal ? "max-w-2xl" : "max-w-4xl"} rounded-md border p-6 shadow-2xl`}
      style={{
        backgroundColor: "var(--pf-panel)",
        borderColor: "var(--pf-line_strong)",
      }}
    >
      <div className="flex items-start justify-between gap-4 mb-5">
        <div className="flex items-start gap-3.5">
          {!modal && <BrandMark size={44} className="mt-0.5 drop-shadow-md" />}
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="font-display text-xl font-bold tracking-tight" style={{ color: "var(--pf-fg)" }}>
                {modal ? (
                  "Open or Switch Database"
                ) : (
                  <>
                    PES<span style={{ color: "var(--pf-accent_text)" }}>FORGE</span>{" "}
                    <span className="font-normal opacity-80">Studio</span>
                  </>
                )}
              </h1>
              <span
                className="rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-widest border"
                style={{
                  backgroundColor: "color-mix(in srgb, var(--pf-accent) 14%, transparent)",
                  borderColor: "color-mix(in srgb, var(--pf-accent) 30%, transparent)",
                  color: "var(--pf-accent_text)",
                }}
              >
                5 PES Eras
              </span>
            </div>
            <p className="mt-1 text-xs" style={{ color: "var(--pf-dim)" }}>
              Reads SP Football Life / PES 2021, PES 2019, PES 2015 CPKs and classic PES 5 / PES 6
              option files directly from their bytes.
            </p>
          </div>
        </div>
        {modal && onClose && (
          <button
            onClick={onClose}
            className="rounded-lg border p-1.5 cursor-pointer hover:brightness-125"
            style={{ borderColor: "var(--pf-line)", color: "var(--pf-dim)" }}
            aria-label="Close"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Drop Zone + Native Pickers */}
      <div
        className="rounded-xl border-2 border-dashed p-5 text-center transition-colors mb-5"
        style={{
          backgroundColor: dragActive
            ? "color-mix(in srgb, var(--pf-accent) 12%, var(--pf-bg))"
            : "var(--pf-bg)",
          borderColor: dragActive ? "var(--pf-accent)" : "var(--pf-line_strong)",
        }}
      >
        <Upload
          className="mx-auto h-7 w-7 mb-2"
          style={{ color: dragActive ? "var(--pf-accent)" : "var(--pf-dim)" }}
        />
        <div className="text-sm font-medium" style={{ color: "var(--pf-fg)" }}>
          Drop a CPK, a PES 5 / PES 6 option file, or a game folder anywhere here
        </div>
        <div className="text-xs mt-1 mb-3.5" style={{ color: "var(--pf-hint)" }}>
          Pointing at an install root automatically resolves Data/ or download/ tables
        </div>
        <div className="flex items-center justify-center gap-2.5">
          <button
            onClick={pickFile}
            className="flex items-center gap-2 rounded-lg border px-3.5 py-1.5 text-xs font-medium cursor-pointer hover:brightness-110"
            style={{
              backgroundColor: "var(--pf-panel2)",
              borderColor: "var(--pf-line_strong)",
              color: "var(--pf-fg)",
            }}
          >
            <FileArchive className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
            Choose File…
          </button>
          <button
            onClick={pickFolder}
            className="flex items-center gap-2 rounded-lg border px-3.5 py-1.5 text-xs font-medium cursor-pointer hover:brightness-110"
            style={{
              backgroundColor: "var(--pf-panel2)",
              borderColor: "var(--pf-line_strong)",
              color: "var(--pf-fg)",
            }}
          >
            <FolderOpen className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
            Choose Game Folder…
          </button>
        </div>
      </div>

      {/* Live Probe Result */}
      {(probing || probe) && (
        <div
          className="rounded-xl border p-3.5 mb-5"
          style={{
            backgroundColor: "var(--pf-panel2)",
            borderColor: probe?.can_load ? "var(--pf-accent)" : "var(--pf-line_strong)",
          }}
        >
          {probing ? (
            <div className="flex items-center gap-2 text-xs" style={{ color: "var(--pf-dim)" }}>
              <Loader2 className="h-4 w-4 animate-spin" style={{ color: "var(--pf-accent)" }} />
              Inspecting container bytes…
            </div>
          ) : (
            probe && (
              <div className="flex items-center justify-between gap-4">
                <div className="space-y-1 min-w-0">
                  <div className="flex items-center gap-2">
                    {probe.can_load ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0" style={{ color: "var(--pf-green)" }} />
                    ) : (
                      <AlertCircle className="h-4 w-4 shrink-0" style={{ color: "var(--pf-warn)" }} />
                    )}
                    <span className="text-xs font-semibold truncate" style={{ color: "var(--pf-fg)" }}>
                      {probe.can_load
                        ? `${probe.vintage_label} — ${probe.target_name}`
                        : "No editable player database found"}
                    </span>
                  </div>
                  <div className="space-y-0.5 pl-6">
                    {probe.details.map((line, i) => (
                      <div key={i} className="text-[11px] font-mono break-all" style={{ color: "var(--pf-dim)" }}>
                        {line}
                      </div>
                    ))}
                  </div>
                </div>
                {probe.can_load && (
                  <button
                    onClick={() => handleLoad(probe.target)}
                    disabled={loadingPath !== null}
                    className="shrink-0 flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-bold cursor-pointer hover:brightness-110 disabled:opacity-60"
                    style={{
                      backgroundColor: "var(--pf-accent)",
                      color: "var(--pf-ink)",
                    }}
                  >
                    {loadingPath === probe.target && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                    Load {probe.target_name}
                  </button>
                )}
              </div>
            )
          )}
        </div>
      )}

      {error && (
        <div
          className="rounded-xl border px-3.5 py-2.5 mb-5 text-xs flex items-center gap-2"
          style={{
            backgroundColor: "color-mix(in srgb, var(--pf-warn) 14%, var(--pf-bg))",
            borderColor: "var(--pf-warn)",
            color: "var(--pf-fg)",
          }}
        >
          <AlertCircle className="h-4 w-4 shrink-0" style={{ color: "var(--pf-warn)" }} />
          <span>{error}</span>
        </div>
      )}

      {/* Auto-Detected & Recent Databases */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider mb-2" style={{ color: "var(--pf-dim)" }}>
            <Sparkles className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
            Detected Installs
          </div>
          {!discover ? (
            <div className="text-xs py-2" style={{ color: "var(--pf-hint)" }}>
              Scanning standard game directories…
            </div>
          ) : discover.installs.length === 0 ? (
            <div
              className="rounded-xl border p-3 text-xs"
              style={{ borderColor: "var(--pf-line)", color: "var(--pf-hint)", backgroundColor: "var(--pf-bg)" }}
            >
              No local PES installs auto-detected. Drop a file or pick your game folder above.
            </div>
          ) : (
            <div className="space-y-1.5">
              {discover.installs.map((inst) => (
                <button
                  key={inst.path}
                  onClick={() => handleLoad(inst.path)}
                  disabled={loadingPath !== null}
                  className="w-full flex items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left transition-colors hover:brightness-110 cursor-pointer"
                  style={{
                    backgroundColor: "var(--pf-bg)",
                    borderColor: "var(--pf-line_strong)",
                  }}
                >
                  <div className="min-w-0">
                    <div className="text-xs font-semibold truncate" style={{ color: "var(--pf-fg)" }}>
                      {inst.short_label} · {inst.filename}
                    </div>
                    <div className="text-[11px] truncate font-mono" style={{ color: "var(--pf-hint)" }}>
                      {inst.path}
                    </div>
                  </div>
                  {loadingPath === inst.path ? (
                    <Loader2 className="h-4 w-4 animate-spin shrink-0" style={{ color: "var(--pf-accent)" }} />
                  ) : (
                    <span className="text-[11px] font-semibold shrink-0" style={{ color: "var(--pf-accent_text)" }}>
                      Open →
                    </span>
                  )}
                </button>
              ))}
            </div>
          )}
        </div>

        <div>
          <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider mb-2" style={{ color: "var(--pf-dim)" }}>
            <Clock className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
            Recent Databases
          </div>
          {!discover || discover.recent.length === 0 ? (
            <div
              className="rounded-xl border p-3 text-xs"
              style={{ borderColor: "var(--pf-line)", color: "var(--pf-hint)", backgroundColor: "var(--pf-bg)" }}
            >
              Databases you open will appear here for one-click access.
            </div>
          ) : (
            <div className="space-y-1.5 max-h-44 overflow-y-auto pr-1">
              {discover.recent.map((rec) => (
                <button
                  key={rec.path}
                  onClick={() => handleLoad(rec.path)}
                  disabled={loadingPath !== null}
                  className="w-full flex items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left transition-colors hover:brightness-110 cursor-pointer"
                  style={{
                    backgroundColor: "var(--pf-bg)",
                    borderColor: "var(--pf-line)",
                  }}
                >
                  <div className="min-w-0">
                    <div className="text-xs font-semibold truncate" style={{ color: "var(--pf-fg)" }}>
                      {rec.name}
                    </div>
                    <div className="text-[11px] truncate font-mono" style={{ color: "var(--pf-hint)" }}>
                      {rec.label} · {rec.path}
                    </div>
                  </div>
                  {loadingPath === rec.path ? (
                    <Loader2 className="h-4 w-4 animate-spin shrink-0" style={{ color: "var(--pf-accent)" }} />
                  ) : (
                    <span className="text-[11px] font-semibold shrink-0" style={{ color: "var(--pf-accent_text)" }}>
                      Load
                    </span>
                  )}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {!modal && (
        <div
          className="mt-5 pt-3 border-t flex flex-wrap items-center justify-between gap-2 text-[11px]"
          style={{ borderColor: "var(--pf-line)", color: "var(--pf-hint)" }}
        >
          <div className="flex flex-wrap items-center gap-3">
            {[
              ["Ctrl+O", "Open"],
              ["Ctrl+F", "Filter Roster"],
              ["Ctrl+K", "Command Palette"],
              ["Ctrl+S", "Save"],
              ["↑ / ↓", "Scrub Stat"],
            ].map(([key, label]) => (
              <span key={key} className="flex items-center gap-1.5">
                <kbd
                  className="rounded border px-1.5 py-0.5 font-mono text-[10px]"
                  style={{
                    backgroundColor: "var(--pf-bg)",
                    borderColor: "var(--pf-line_strong)",
                    color: "var(--pf-dim)",
                  }}
                >
                  {key}
                </kbd>
                <span>{label}</span>
              </span>
            ))}
          </div>
          <span className="font-mono text-[10px]">PES 5 · PES 6 · 2015 · 2019 · 2021 / FL</span>
        </div>
      )}
    </div>
  );

  if (modal) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-xs p-4">
        {content}
      </div>
    );
  }

  return (
    <div className="flex flex-1 items-center justify-center overflow-y-auto p-6">
      {content}
    </div>
  );
};
