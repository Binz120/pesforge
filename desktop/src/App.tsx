import React, { useCallback, useEffect, useRef, useState } from "react";
import { listen } from "@tauri-apps/api/event";
import { api } from "./api";
import type {
  AppState,
  BulkFieldInfo,
  ConfigAndTheme,
  PlayerDetail,
  PlayerListItem,
} from "./types";
import { Header } from "./components/Header";
import { ActivityRail } from "./components/ActivityRail";
import { WelcomeHub } from "./components/WelcomeHub";
import { RosterPane } from "./components/RosterPane";
import { EditorPane } from "./components/EditorPane";
import { BatchBar } from "./components/BatchBar";
import { StatusFooter } from "./components/StatusFooter";
import { CommandPalette } from "./components/CommandPalette";
import { CompareModal } from "./components/CompareModal";
import { BackupsModal } from "./components/BackupsModal";

const EMPTY_STATE: AppState = {
  loaded: false,
  vintage: "",
  vintage_label: "",
  short_label: "",
  source: "",
  source_name: "",
  game_dir: "",
  total_players: 0,
  dirty_count: 0,
  dirty_players: 0,
  checked_count: 0,
  can_undo: false,
  can_redo: false,
  undo_desc: "",
  redo_desc: "",
  edit_saves: [],
  not_read_note: "",
};

function getDesktopMode(): "dark" | "light" {
  if (typeof window !== "undefined" && window.matchMedia) {
    return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }
  return "dark";
}

function applyTokens(tokens: Record<string, string>, mode?: "dark" | "light") {
  const root = document.documentElement;
  if (mode) {
    root.style.colorScheme = mode;
  }
  for (const [key, val] of Object.entries(tokens)) {
    root.style.setProperty(`--pf-${key}`, val);
  }
}

export const App: React.FC = () => {
  const [state, setState] = useState<AppState>(EMPTY_STATE);
  const [themeState, setThemeState] = useState<ConfigAndTheme | null>(null);
  const [desktopMode, setDesktopMode] = useState<"dark" | "light">(getDesktopMode);

  const [items, setItems] = useState<PlayerListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [filtered, setFiltered] = useState(0);
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const [player, setPlayer] = useState<PlayerDetail | null>(null);
  const [bulkFields, setBulkFields] = useState<BulkFieldInfo[]>([]);

  // Query filters
  const [search, setSearch] = useState("");
  const [posGroup, setPosGroup] = useState("ALL");
  const [editedOnly, setEditedOnly] = useState(false);
  const [sortBy, setSortBy] = useState("id");
  const [sortDesc, setSortDesc] = useState(false);

  // Overlays & status
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);
  const [compareOpen, setCompareOpen] = useState(false);
  const [backupsOpen, setBackupsOpen] = useState(false);
  const [confirmCloseOpen, setConfirmCloseOpen] = useState(false);
  const [confirmUnloadOpen, setConfirmUnloadOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState(
    "No database loaded — drop a CPK, option file, or game folder to begin"
  );

  const searchInputRef = useRef<HTMLInputElement | null>(null);
  const stateRef = useRef(state);
  stateRef.current = state;
  const selectedRef = useRef(selectedIndex);
  selectedRef.current = selectedIndex;

  // Listen to desktop color-scheme changes
  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: light)");
    const onChange = () => setDesktopMode(mq.matches ? "light" : "dark");
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  // Load config & apply tokens
  useEffect(() => {
    api
      .getConfigAndTheme(desktopMode)
      .then((res) => {
        setThemeState(res);
        applyTokens(res.tokens, res.effective_mode);
      })
      .catch(() => {});
  }, [desktopMode]);

  const hideBlank = themeState?.config.hide_blank_slots ?? true;

  const refreshRoster = useCallback(async () => {
    if (!stateRef.current.loaded) return;
    const res = await api.queryPlayers({
      search,
      pos_group: posGroup,
      edited_only: editedOnly,
      hide_blank: hideBlank,
      sort_by: sortBy,
      sort_desc: sortDesc,
      offset: 0,
      limit: 50000,
    });
    setItems(res.items);
    setTotal(res.total);
    setFiltered(res.filtered);
  }, [search, posGroup, editedOnly, hideBlank, sortBy, sortDesc]);

  useEffect(() => {
    if (!state.loaded) return;
    const handle = setTimeout(() => {
      refreshRoster().catch(() => {});
    }, 45);
    return () => clearTimeout(handle);
  }, [state.loaded, refreshRoster]);

  const loadDatabase = useCallback(async (path: string) => {
    const res = await api.loadDatabase(path);
    setState(res.state);
    setBulkFields(res.bulk_fields);
    setSearch("");
    setPosGroup("ALL");
    setEditedOnly(false);
    setImportModalOpen(false);
    setStatusMessage(`${res.state.vintage_label} · ${res.state.source_name} · ${res.note}`);
    const first = res.first_index;
    setSelectedIndex(first);
    if (first !== null) {
      const p = await api.getPlayer(first);
      setPlayer(p);
    } else {
      setPlayer(null);
    }
    const q = await api.queryPlayers({
      search: "",
      pos_group: "ALL",
      edited_only: false,
      hide_blank: true,
      sort_by: "id",
      sort_desc: false,
      offset: 0,
      limit: 50000,
    });
    setItems(q.items);
    setTotal(q.total);
    setFiltered(q.filtered);
  }, []);

  // Startup --db / PESFORGE_DB check
  useEffect(() => {
    api
      .startupDb()
      .then((dbPath) => {
        if (dbPath) {
          loadDatabase(dbPath).catch((err) => setStatusMessage(`Failed to open ${dbPath}: ${err}`));
        }
      })
      .catch(() => {});
  }, [loadDatabase]);

  // Window close guard
  useEffect(() => {
    let unlisten: (() => void) | undefined;
    listen("pesforge://close-requested", () => {
      if (stateRef.current.dirty_count > 0) {
        setConfirmCloseOpen(true);
      } else {
        api.forceClose();
      }
    }).then((fn) => {
      unlisten = fn;
    });
    return () => {
      if (unlisten) unlisten();
    };
  }, []);

  const selectPlayer = useCallback(async (index: number) => {
    setSelectedIndex(index);
    try {
      const p = await api.getPlayer(index);
      setPlayer(p);
    } catch (e) {
      setStatusMessage(`Could not load player: ${e}`);
    }
  }, []);

  const handleEditField = useCallback(
    async (key: string, value: unknown, coalesce = false) => {
      if (selectedRef.current === null) return;
      try {
        const res = await api.editField(selectedRef.current, key, value, coalesce);
        setPlayer(res.player);
        setState(res.state);
        if (res.changed) {
          refreshRoster().catch(() => {});
        }
      } catch (e) {
        setStatusMessage(`Edit failed: ${e}`);
      }
    },
    [refreshRoster]
  );

  const handleRevertField = useCallback(
    async (key: string) => {
      if (selectedRef.current === null) return;
      const res = await api.revertField(selectedRef.current, key);
      setPlayer(res.player);
      setState(res.state);
      refreshRoster().catch(() => {});
    },
    [refreshRoster]
  );

  const handleRevertPlayer = useCallback(async () => {
    if (selectedRef.current === null) return;
    const res = await api.revertPlayer(selectedRef.current);
    setPlayer(res.player);
    setState(res.state);
    refreshRoster().catch(() => {});
    setStatusMessage(`Reverted pending edits for ${res.player.name}`);
  }, [refreshRoster]);

  const handleUndo = useCallback(async () => {
    const res = await api.undo(selectedRef.current);
    setState(res.state);
    if (res.ok) {
      if (res.player) {
        setPlayer(res.player);
        setSelectedIndex(res.player.index);
      }
      refreshRoster().catch(() => {});
      setStatusMessage(`Undone: ${res.desc || "edit"}`);
    }
  }, [refreshRoster]);

  const handleRedo = useCallback(async () => {
    const res = await api.redo(selectedRef.current);
    setState(res.state);
    if (res.ok) {
      if (res.player) {
        setPlayer(res.player);
        setSelectedIndex(res.player.index);
      }
      refreshRoster().catch(() => {});
      setStatusMessage(`Redone: ${res.desc || "edit"}`);
    }
  }, [refreshRoster]);

  const handleSave = useCallback(async () => {
    if (!stateRef.current.loaded || stateRef.current.dirty_count === 0) return;
    setSaving(true);
    try {
      const res = await api.save();
      setState(res.state);
      if (!res.ok) {
        setStatusMessage(`Save failed: ${res.failed.join("; ")}`);
      } else {
        await refreshRoster();
        if (selectedRef.current !== null) {
          setPlayer(await api.getPlayer(selectedRef.current));
        }
        const warn = res.game_running ? " (Game is running — restart game to reload) " : "";
        setStatusMessage(
          `Saved ${res.players_saved} player(s) to ${res.written.join(", ")} · verified on disk${warn}`
        );
      }
    } catch (e) {
      setStatusMessage(`Save error: ${e}`);
    } finally {
      setSaving(false);
    }
  }, [refreshRoster]);

  const handleRevertAll = useCallback(async () => {
    const res = await api.revertAll(selectedRef.current);
    setState(res.state);
    setPlayer(res.player);
    if (res.player) setSelectedIndex(res.player.index);
    await refreshRoster();
    setStatusMessage("Reverted all unsaved edits from disk");
  }, [refreshRoster]);

  const handleUnload = useCallback(
    async (force = false) => {
      if (stateRef.current.dirty_count > 0 && !force) {
        setConfirmUnloadOpen(true);
        return;
      }
      const res = await api.unloadDatabase(true);
      setState(res.state);
      setItems([]);
      setPlayer(null);
      setSelectedIndex(null);
      setConfirmUnloadOpen(false);
      setStatusMessage("Database unloaded");
    },
    []
  );

  // Global keyboard shortcuts
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const mod = e.ctrlKey || e.metaKey;
      if (mod && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (stateRef.current.loaded) setCommandOpen((v) => !v);
      } else if (mod && e.key.toLowerCase() === "s") {
        e.preventDefault();
        handleSave();
      } else if (mod && e.key.toLowerCase() === "f") {
        e.preventDefault();
        searchInputRef.current?.focus();
      } else if (mod && e.shiftKey && e.key.toLowerCase() === "z") {
        e.preventDefault();
        handleRedo();
      } else if (mod && e.key.toLowerCase() === "z") {
        if (document.activeElement?.tagName === "INPUT") return;
        e.preventDefault();
        handleUndo();
      } else if (mod && e.key.toLowerCase() === "y") {
        e.preventDefault();
        handleRedo();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handleSave, handleUndo, handleRedo]);

  const handleSortChange = (col: string) => {
    if (sortBy === col) {
      setSortDesc((v) => !v);
    } else {
      setSortBy(col);
      setSortDesc(col === "ovr");
    }
  };

  const handleToggleCheck = async (index: number, checked: boolean) => {
    const res = await api.setChecked([index], checked);
    setState(res.state);
    setItems((prev) => prev.map((it) => (it.index === index ? { ...it, checked } : it)));
  };

  const handleCheckFiltered = async (checked: boolean) => {
    const res = checked
      ? await api.checkFiltered({
          search,
          pos_group: posGroup,
          edited_only: editedOnly,
          hide_blank: hideBlank,
          checked: true,
        })
      : await api.clearChecked();
    setState(res.state);
    await refreshRoster();
  };

  const handleBulkApply = async (field: string, op: string, amount: number) => {
    const res = await api.bulkApply(field, op, amount, selectedIndex);
    setState(res.state);
    if (res.player) setPlayer(res.player);
    await refreshRoster();
    setStatusMessage(
      `Bulk ${op} ${field} (${amount}) applied across ${res.changed_players} player(s)`
    );
  };

  const handleUpdateConfig = async (changes: Record<string, unknown>) => {
    const res = await api.setConfig(changes, desktopMode);
    setThemeState(res);
    applyTokens(res.tokens, res.effective_mode);
  };

  return (
    <div
      className="flex flex-col h-screen w-screen overflow-hidden"
      style={{ backgroundColor: "var(--pf-bg)", color: "var(--pf-fg)" }}
    >
      <Header
        state={state}
        saving={saving}
        onOpenImport={() => setImportModalOpen(true)}
        onUnload={() => handleUnload(false)}
        onUndo={handleUndo}
        onRedo={handleRedo}
        onSave={handleSave}
        onOpenCommandPalette={() => setCommandOpen(true)}
      />

      <div className="flex-1 flex min-h-0 overflow-hidden">
        <ActivityRail
          loaded={state.loaded}
          checkedCount={state.checked_count}
          compareOpen={compareOpen}
          backupsOpen={backupsOpen}
          importOpen={importModalOpen}
          themeState={themeState}
          onOpenImport={() => setImportModalOpen(true)}
          onOpenCompare={() => setCompareOpen(true)}
          onOpenBackups={() => setBackupsOpen(true)}
          onOpenCommandPalette={() => setCommandOpen(true)}
          onUpdateConfig={handleUpdateConfig}
        />

        {!state.loaded ? (
          <div className="flex-1 overflow-y-auto">
            <WelcomeHub onLoaded={loadDatabase} />
          </div>
        ) : (
          <main className="flex-1 flex flex-col lg:flex-row overflow-hidden min-h-0">
            <div className="w-full lg:w-[330px] xl:w-[360px] h-[240px] lg:h-full shrink-0">
              <RosterPane
                items={items}
                total={total}
                filtered={filtered}
                checkedCount={state.checked_count}
                selectedIndex={selectedIndex}
                search={search}
                posGroup={posGroup}
                editedOnly={editedOnly}
                sortBy={sortBy}
                sortDesc={sortDesc}
                searchInputRef={searchInputRef}
                onSearchChange={setSearch}
                onPosGroupChange={setPosGroup}
                onEditedOnlyChange={setEditedOnly}
                onSortChange={handleSortChange}
                onSelectPlayer={selectPlayer}
                onToggleCheck={handleToggleCheck}
                onCheckAllFiltered={handleCheckFiltered}
              />
            </div>

            <EditorPane
              player={player}
              onEditField={handleEditField}
              onRevertField={handleRevertField}
              onRevertPlayer={handleRevertPlayer}
            />
          </main>
        )}
      </div>

      {state.loaded && (
        <BatchBar
          checkedCount={state.checked_count}
          fields={bulkFields}
          onApply={handleBulkApply}
          onClear={() => handleCheckFiltered(false)}
        />
      )}

      <StatusFooter
        state={state}
        statusMessage={statusMessage}
        saving={saving}
        onRevertAll={handleRevertAll}
      />

      {/* Modals */}
      {importModalOpen && (
        <WelcomeHub
          modal
          currentSource={state.source}
          onClose={() => setImportModalOpen(false)}
          onLoaded={loadDatabase}
        />
      )}

      <CommandPalette
        open={commandOpen}
        onClose={() => setCommandOpen(false)}
        onSelectPlayer={selectPlayer}
        onAction={(act) => {
          if (act === "save") handleSave();
          else if (act === "undo") handleUndo();
          else if (act === "redo") handleRedo();
          else if (act === "import") setImportModalOpen(true);
          else if (act === "compare") setCompareOpen(true);
          else if (act === "backups") setBackupsOpen(true);
        }}
      />

      <CompareModal
        open={compareOpen}
        initialIndex={selectedIndex}
        onClose={() => setCompareOpen(false)}
      />

      <BackupsModal
        open={backupsOpen}
        onClose={() => setBackupsOpen(false)}
        onRestored={(reloaded) => {
          if (reloaded && state.source) {
            loadDatabase(state.source).catch(() => {});
          }
        }}
      />

      {/* Unsaved Edits Close Confirmation */}
      {confirmCloseOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-xs p-4">
          <div
            className="w-full max-w-md rounded-2xl border p-5 shadow-2xl space-y-4"
            style={{ backgroundColor: "var(--pf-panel)", borderColor: "var(--pf-line_strong)" }}
          >
            <h3 className="text-base font-bold" style={{ color: "var(--pf-fg)" }}>
              Discard {state.dirty_count} unsaved edit{state.dirty_count === 1 ? "" : "s"}?
            </h3>
            <p className="text-xs" style={{ color: "var(--pf-dim)" }}>
              Your pending edits are only in memory until you click Save to Game.
            </p>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setConfirmCloseOpen(false)}
                className="rounded-lg border px-3.5 py-1.5 text-xs font-medium cursor-pointer"
                style={{
                  backgroundColor: "var(--pf-panel2)",
                  borderColor: "var(--pf-line_strong)",
                  color: "var(--pf-fg)",
                }}
              >
                Keep Editing
              </button>
              <button
                onClick={() => api.forceClose()}
                className="rounded-lg px-3.5 py-1.5 text-xs font-bold cursor-pointer"
                style={{ backgroundColor: "var(--pf-warn)", color: "#fff" }}
              >
                Discard & Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Unsaved Edits Unload Confirmation */}
      {confirmUnloadOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-xs p-4">
          <div
            className="w-full max-w-md rounded-2xl border p-5 shadow-2xl space-y-4"
            style={{ backgroundColor: "var(--pf-panel)", borderColor: "var(--pf-line_strong)" }}
          >
            <h3 className="text-base font-bold" style={{ color: "var(--pf-fg)" }}>
              Discard {state.dirty_count} unsaved edit{state.dirty_count === 1 ? "" : "s"} and unload?
            </h3>
            <p className="text-xs" style={{ color: "var(--pf-dim)" }}>
              Unloading drops pending edits that have not been saved to the database.
            </p>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setConfirmUnloadOpen(false)}
                className="rounded-lg border px-3.5 py-1.5 text-xs font-medium cursor-pointer"
                style={{
                  backgroundColor: "var(--pf-panel2)",
                  borderColor: "var(--pf-line_strong)",
                  color: "var(--pf-fg)",
                }}
              >
                Keep Editing
              </button>
              <button
                onClick={() => handleUnload(true)}
                className="rounded-lg px-3.5 py-1.5 text-xs font-bold cursor-pointer"
                style={{ backgroundColor: "var(--pf-warn)", color: "#fff" }}
              >
                Discard & Unload
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
