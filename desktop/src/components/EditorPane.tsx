import React, { useEffect, useMemo, useRef, useState } from "react";
import { RotateCcw, Search, Check, ChevronDown, PanelRightClose, PanelRightOpen } from "lucide-react";
import type { AbilityField, BioField, ChoiceItem, PlayerDetail } from "../types";
import { PitchMap } from "./PitchMap";
import { StatRadar } from "./StatRadar";

interface EditorPaneProps {
  player: PlayerDetail | null;
  onEditField: (key: string, value: unknown, coalesce?: boolean) => void;
  onRevertField: (key: string) => void;
  onRevertPlayer: () => void;
}

const TIER_FG: Record<number, string> = {
  0: "var(--pf-tier0)",
  1: "var(--pf-tier1)",
  2: "var(--pf-tier2)",
  3: "var(--pf-tier3)",
};

const TIER_BG: Record<number, string> = {
  0: "var(--pf-tier0_bg)",
  1: "var(--pf-tier1_bg)",
  2: "var(--pf-tier2_bg)",
  3: "var(--pf-tier3_bg)",
};

const AbilityRow: React.FC<{
  field: AbilityField;
  onChange: (val: number) => void;
  onRevert: () => void;
}> = ({ field, onChange, onRevert }) => {
  const [draft, setDraft] = useState(String(field.value));
  const [focused, setFocused] = useState(false);

  useEffect(() => {
    if (!focused) setDraft(String(field.value));
  }, [field.value, focused]);

  const commit = (raw: string) => {
    const parsed = parseInt(raw, 10);
    if (Number.isNaN(parsed)) {
      setDraft(String(field.value));
      return;
    }
    const clamped = Math.max(field.min, Math.min(field.max, parsed));
    setDraft(String(clamped));
    if (clamped !== field.value) onChange(clamped);
  };

  const step = (delta: number) => {
    const next = Math.max(field.min, Math.min(field.max, field.value + delta));
    setDraft(String(next));
    if (next !== field.value) onChange(next);
  };

  const pct = Math.max(
    0,
    Math.min(100, ((field.value - field.min) / Math.max(1, field.max - field.min)) * 100)
  );

  return (
    <div
      className="group relative flex items-center gap-2 border-b py-1 px-1.5 transition-colors hover:bg-[var(--pf-hover)]"
      style={{ borderColor: "var(--pf-line_soft)" }}
      title={
        field.edited && field.original !== null
          ? `${field.label} · was ${field.original} (${field.min}–${field.max})`
          : `${field.label} (${field.min}–${field.max})`
      }
    >
      {/* Label */}
      <span
        className="w-[140px] shrink-0 text-xs truncate"
        style={{ color: field.edited ? "var(--pf-fg)" : "var(--pf-dim)" }}
      >
        {field.label}
      </span>

      {/* Proportional Background Fill Bar */}
      <div
        className="relative flex-1 h-4 rounded-xs overflow-hidden"
        style={{ backgroundColor: "var(--pf-panel)" }}
      >
        <div
          className="h-full transition-all duration-150"
          style={{
            width: `${Math.max(4, pct)}%`,
            backgroundColor: field.edited
              ? "color-mix(in srgb, var(--pf-accent) 26%, var(--pf-bar))"
              : "var(--pf-bar)",
          }}
        />
      </div>

      {/* Dirty dot + hover revert */}
      <div className="w-4 flex items-center justify-center shrink-0">
        {field.edited && (
          <>
            <span
              className="h-1.5 w-1.5 rounded-full group-hover:hidden"
              style={{ backgroundColor: "var(--pf-accent)" }}
            />
            <button
              onClick={onRevert}
              className="hidden group-hover:flex items-center justify-center rounded hover:brightness-125 cursor-pointer"
              style={{ color: "var(--pf-accent_text)" }}
              title={`Revert to ${field.original}`}
              aria-label={`Revert ${field.label}`}
            >
              <RotateCcw className="h-3 w-3" />
            </button>
          </>
        )}
      </div>

      {/* Crisp Monospace Number Box */}
      <input
        type="number"
        min={field.min}
        max={field.max}
        value={draft}
        onFocus={(e) => {
          setFocused(true);
          e.currentTarget.select();
        }}
        onBlur={() => {
          setFocused(false);
          commit(draft);
        }}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "ArrowUp") {
            e.preventDefault();
            step(e.shiftKey ? 5 : 1);
          } else if (e.key === "ArrowDown") {
            e.preventDefault();
            step(e.shiftKey ? -5 : -1);
          } else if (e.key === "Enter") {
            commit(draft);
            e.currentTarget.blur();
          }
        }}
        onWheel={(e) => {
          if (document.activeElement !== e.currentTarget) return;
          e.preventDefault();
          const big = e.shiftKey ? 5 : 1;
          step(e.deltaY < 0 ? big : -big);
        }}
        className="w-10 rounded-xs border px-1 py-0.5 text-center text-xs font-mono font-bold tabular-nums outline-none transition-colors focus:border-[var(--pf-focus)]"
        style={{
          backgroundColor: field.edited ? "var(--pf-dirty)" : "var(--pf-panel)",
          borderColor: field.edited ? "var(--pf-accent)" : "var(--pf-line_strong)",
          color: TIER_FG[field.tier] || "var(--pf-fg)",
        }}
        aria-label={field.label}
      />
    </div>
  );
};

const SearchableCountrySelect: React.FC<{
  choices: ChoiceItem[];
  value: number;
  edited: boolean;
  onChange: (val: number) => void;
}> = ({ choices, value, edited, onChange }) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDoc = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, [open]);

  const currentLabel = useMemo(
    () => choices.find((c) => c.value === value)?.label || `#${value}`,
    [choices, value]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return choices.slice(0, 120);
    return choices.filter(
      (c) => c.label.toLowerCase().includes(q) || String(c.value) === q
    );
  }, [choices, query]);

  return (
    <div className="relative flex-1 min-w-0" ref={boxRef}>
      <button
        type="button"
        onClick={() => {
          setQuery("");
          setOpen((v) => !v);
        }}
        className="w-full flex items-center justify-between gap-2 rounded border px-2 py-1 text-xs text-left cursor-pointer"
        style={{
          backgroundColor: "var(--pf-bg)",
          borderColor: edited ? "var(--pf-accent)" : "var(--pf-line_strong)",
          color: "var(--pf-fg)",
        }}
      >
        <span className="truncate">{currentLabel}</span>
        <ChevronDown className="h-3.5 w-3.5 shrink-0 opacity-60" />
      </button>

      {open && (
        <div
          className="absolute left-0 right-0 top-8 z-40 rounded-md border shadow-2xl overflow-hidden"
          style={{
            backgroundColor: "var(--pf-panel2)",
            borderColor: "var(--pf-line_strong)",
          }}
        >
          <div className="p-1.5 border-b flex items-center gap-1.5" style={{ borderColor: "var(--pf-line)" }}>
            <Search className="h-3 w-3 shrink-0" style={{ color: "var(--pf-dim)" }} />
            <input
              autoFocus
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter country…"
              className="w-full bg-transparent text-xs outline-none"
              style={{ color: "var(--pf-fg)" }}
            />
          </div>
          <div className="max-h-52 overflow-y-auto p-1">
            {filtered.map((c) => (
              <button
                key={c.value}
                type="button"
                onClick={() => {
                  onChange(c.value);
                  setOpen(false);
                }}
                className="w-full flex items-center justify-between rounded px-2 py-1 text-xs text-left hover:bg-[var(--pf-hover)] cursor-pointer"
                style={{
                  color: c.value === value ? "var(--pf-accent_text)" : "var(--pf-fg)",
                  fontWeight: c.value === value ? 700 : 400,
                }}
              >
                <span className="truncate">{c.label}</span>
                <span className="text-[10px] font-mono tabular-nums ml-2" style={{ color: "var(--pf-hint)" }}>
                  {c.value}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

const BioRow: React.FC<{
  field: BioField;
  onChange: (val: number) => void;
  onRevert: () => void;
}> = ({ field, onChange, onRevert }) => {
  const [draft, setDraft] = useState(String(field.value));
  const [focused, setFocused] = useState(false);

  useEffect(() => {
    if (!focused) setDraft(String(field.value));
  }, [field.value, focused]);

  const commit = (raw: string) => {
    const parsed = parseInt(raw, 10);
    if (Number.isNaN(parsed)) {
      setDraft(String(field.value));
      return;
    }
    const clamped = Math.max(field.min, Math.min(field.max, parsed));
    setDraft(String(clamped));
    if (clamped !== field.value) onChange(clamped);
  };

  return (
    <div
      className="group flex items-center justify-between gap-2 rounded border px-2.5 py-1.5"
      style={{
        backgroundColor: "var(--pf-panel)",
        borderColor: field.edited ? "var(--pf-accent)" : "var(--pf-line)",
      }}
      title={field.edited && field.original !== null ? `was ${field.original}` : field.label}
    >
      <div className="flex items-center gap-1.5 min-w-0">
        <span className="text-xs truncate" style={{ color: "var(--pf-dim)" }}>
          {field.label}
        </span>
        {field.edited && (
          <button
            onClick={onRevert}
            className="opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
            style={{ color: "var(--pf-accent_text)" }}
            title="Revert field"
          >
            <RotateCcw className="h-3 w-3" />
          </button>
        )}
      </div>

      {field.kind === "country" && field.choices ? (
        <SearchableCountrySelect
          choices={field.choices}
          value={field.value}
          edited={field.edited}
          onChange={onChange}
        />
      ) : field.kind === "choice" && field.choices ? (
        <select
          value={field.value}
          onChange={(e) => onChange(Number(e.target.value))}
          className="rounded border px-2 py-0.5 text-xs outline-none max-w-[165px]"
          style={{
            backgroundColor: "var(--pf-bg)",
            borderColor: "var(--pf-line_strong)",
            color: "var(--pf-fg)",
          }}
        >
          {field.choices.map((ch) => (
            <option key={ch.value} value={ch.value}>
              {ch.label}
            </option>
          ))}
        </select>
      ) : (
        <input
          type="number"
          min={field.min}
          max={field.max}
          value={draft}
          onFocus={(e) => {
            setFocused(true);
            e.currentTarget.select();
          }}
          onBlur={() => {
            setFocused(false);
            commit(draft);
          }}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              commit(draft);
              e.currentTarget.blur();
            }
          }}
          className="w-16 rounded border px-2 py-0.5 text-right text-xs font-mono font-semibold tabular-nums outline-none"
          style={{
            backgroundColor: "var(--pf-bg)",
            borderColor: "var(--pf-line_strong)",
            color: "var(--pf-fg)",
          }}
        />
      )}
    </div>
  );
};

export const EditorPane: React.FC<EditorPaneProps> = ({
  player,
  onEditField,
  onRevertField,
  onRevertPlayer,
}) => {
  const [skillQuery, setSkillQuery] = useState("");
  const [activeSkillsOnly, setActiveSkillsOnly] = useState(false);
  const [activeTab, setActiveTab] = useState<"abilities" | "bio" | "skills">("abilities");
  const [dockOpen, setDockOpen] = useState(true);

  if (!player) {
    return (
      <div
        className="flex flex-1 items-center justify-center text-xs"
        style={{
          backgroundColor: "var(--pf-bg)",
          color: "var(--pf-hint)",
        }}
      >
        Select a player from the roster to inspect and edit.
      </div>
    );
  }

  const totalActiveSkills =
    player.skills.filter((s) => s.active).length +
    player.com_styles.filter((s) => s.active).length;

  const filterChip = (label: string, active: boolean) => {
    if (activeSkillsOnly && !active) return false;
    const q = skillQuery.trim().toLowerCase();
    return !q || label.toLowerCase().includes(q);
  };

  const utf8Len = (s: string) => new TextEncoder().encode(s).length;

  // Collect pending edits for the right Analytics Dock
  const pendingEdits: { key: string; label: string; from: string; to: string }[] = [];
  for (const s of player.name_slots) {
    if (s.edited) {
      pendingEdits.push({ key: s.key, label: s.label, from: s.original || '""', to: s.value || '""' });
    }
  }
  if (player.position_edited && player.original_position_name) {
    pendingEdits.push({
      key: "Position",
      label: "Position",
      from: player.original_position_name,
      to: player.position_name,
    });
  }
  for (const grp of player.ability_groups) {
    for (const f of grp.fields) {
      if (f.edited && f.original !== null) {
        pendingEdits.push({
          key: f.label,
          label: f.label,
          from: String(f.original),
          to: String(f.value),
        });
      }
    }
  }
  for (const b of player.bio) {
    if (b.edited && b.original !== null) {
      pendingEdits.push({
        key: b.key,
        label: b.label,
        from: String(b.original),
        to: String(b.value),
      });
    }
  }
  for (const s of [...player.com_styles, ...player.skills]) {
    if (s.edited) {
      pendingEdits.push({
        key: s.key,
        label: s.label,
        from: s.active ? "Off" : "On",
        to: s.active ? "On" : "Off",
      });
    }
  }

  return (
    <div className="flex flex-1 min-w-0 h-full overflow-hidden" style={{ backgroundColor: "var(--pf-bg)" }}>
      {/* CENTER SPLIT INSPECTOR */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        {/* Compact 1-Row Player Header Bar */}
        <div
          className="flex items-center justify-between gap-3 border-b px-4 py-2 shrink-0 flex-wrap"
          style={{
            backgroundColor: "var(--pf-panel)",
            borderColor: "var(--pf-line)",
          }}
        >
          <div className="flex items-center gap-2.5 min-w-0 flex-wrap">
            <h2
              className="font-display text-base font-bold tracking-tight truncate"
              style={{ color: "var(--pf-fg)" }}
            >
              {player.name || "(Unnamed slot)"}
            </h2>

            <span className="text-[11px] font-mono tabular-nums" style={{ color: "var(--pf-hint)" }}>
              #{player.pid}
            </span>

            <select
              value={player.position}
              onChange={(e) => onEditField("Position", Number(e.target.value))}
              className="rounded border px-2 py-0.5 text-[11px] font-mono font-bold outline-none cursor-pointer"
              style={{
                backgroundColor: "var(--pf-panel2)",
                borderColor: player.position_edited ? "var(--pf-accent)" : "var(--pf-line_strong)",
                color: "var(--pf-fg)",
              }}
              aria-label="Registered position"
              title={
                player.original_position_name
                  ? `Position · was ${player.original_position_name}`
                  : "Registered position"
              }
            >
              {!player.position_names.some((p) => p.value === player.position) && (
                <option value={player.position}>{player.position_name}</option>
              )}
              {player.position_names.map((pos) => (
                <option key={pos.value} value={pos.value}>
                  Pos: {pos.label}
                </option>
              ))}
            </select>

            <span
              className="rounded border px-2 py-0.5 text-[11px] font-mono font-bold tabular-nums"
              style={{
                backgroundColor: TIER_BG[player.ovr_tier],
                borderColor: "var(--pf-line_strong)",
                color: TIER_FG[player.ovr_tier],
              }}
            >
              OVR: {player.ovr}
              {player.original_ovr !== null ? ` (was ${player.original_ovr})` : ""}
            </span>

            {player.dirty_count > 0 && (
              <button
                onClick={onRevertPlayer}
                className="flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-medium hover:brightness-125 cursor-pointer"
                style={{
                  backgroundColor: "var(--pf-dirty)",
                  borderColor: "var(--pf-accent)",
                  color: "var(--pf-accent_text)",
                }}
              >
                <RotateCcw className="h-3 w-3" />
                Revert {player.dirty_count}
              </button>
            )}
          </div>

          {/* Right: Tabs + Dock Toggle */}
          <div className="flex items-center gap-1 shrink-0">
            {[
              { id: "abilities", label: "Stats" },
              { id: "bio", label: "Bio" },
              { id: "skills", label: `Skills (${totalActiveSkills})` },
            ].map((tab) => {
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as typeof activeTab)}
                  className="px-2.5 py-1 text-xs font-semibold transition-colors cursor-pointer border-b-2"
                  style={{
                    borderColor: active ? "var(--pf-accent)" : "transparent",
                    color: active ? "var(--pf-fg)" : "var(--pf-dim)",
                  }}
                >
                  {tab.label}
                </button>
              );
            })}

            <button
              onClick={() => setDockOpen((v) => !v)}
              className="ml-2 hidden lg:flex h-6 w-6 items-center justify-center rounded border transition-colors hover:bg-[var(--pf-hover)] cursor-pointer"
              style={{
                borderColor: "var(--pf-line)",
                color: "var(--pf-dim)",
              }}
              title={dockOpen ? "Hide Analytics Dock" : "Show Analytics Dock"}
              aria-label="Toggle Analytics Dock"
            >
              {dockOpen ? <PanelRightClose className="h-3.5 w-3.5" /> : <PanelRightOpen className="h-3.5 w-3.5" />}
            </button>
          </div>
        </div>

        {/* Scrollable Inspector Body */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {activeTab === "abilities" && (
            <>
              {/* Inline Name Slots Strip */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 pb-2 border-b" style={{ borderColor: "var(--pf-line)" }}>
                {player.name_slots.map((slot) => {
                  const bytesUsed = utf8Len(slot.value);
                  const overLimit = bytesUsed > player.name_limit;
                  return (
                    <div key={slot.key} className="flex items-center gap-2">
                      <span className="text-[11px] font-medium shrink-0 w-20 truncate" style={{ color: "var(--pf-dim)" }}>
                        {slot.label}
                      </span>
                      <div className="relative flex-1 flex items-center min-w-0">
                        <input
                          type="text"
                          value={slot.value}
                          onChange={(e) => onEditField(slot.key, e.target.value, true)}
                          className="w-full rounded border px-2 py-0.5 text-xs outline-none transition-colors focus:border-[var(--pf-focus)]"
                          style={{
                            backgroundColor: "var(--pf-panel)",
                            borderColor: overLimit
                              ? "var(--pf-warn)"
                              : slot.edited
                                ? "var(--pf-accent)"
                                : "var(--pf-line_strong)",
                            color: "var(--pf-fg)",
                          }}
                          title={slot.edited ? `was "${slot.original}"` : slot.label}
                        />
                        {slot.edited && (
                          <button
                            onClick={() => onRevertField(slot.key)}
                            className="absolute right-1.5 p-0.5 rounded hover:brightness-125 cursor-pointer"
                            style={{ color: "var(--pf-accent_text)" }}
                            title={`Revert to "${slot.original}"`}
                          >
                            <RotateCcw className="h-3 w-3" />
                          </button>
                        )}
                      </div>
                      <span
                        className="tabular-nums font-mono text-[10px] shrink-0"
                        style={{ color: overLimit ? "var(--pf-warn)" : "var(--pf-hint)" }}
                      >
                        {bytesUsed}/{player.name_limit}
                      </span>
                    </div>
                  );
                })}
              </div>

              {/* Dense 2-Column Stat Matrix */}
              <div className="grid grid-cols-1 xl:grid-cols-2 gap-x-6 gap-y-4">
                {player.ability_groups.map((grp) => (
                  <div key={grp.name}>
                    <div
                      className="flex items-center justify-between border-b pb-1 mb-1"
                      style={{ borderColor: "var(--pf-line)" }}
                    >
                      <span
                        className="text-[10px] font-bold uppercase tracking-widest"
                        style={{ color: "var(--pf-dim)" }}
                      >
                        {grp.name}
                      </span>
                      <span
                        className="text-[10px] font-mono font-bold tabular-nums"
                        style={{ color: TIER_FG[grp.avg_tier] }}
                      >
                        AVG {grp.avg}
                      </span>
                    </div>
                    <div>
                      {grp.fields.map((f) => (
                        <AbilityRow
                          key={f.label}
                          field={f}
                          onChange={(val) => onEditField(f.label, val)}
                          onRevert={() => onRevertField(f.label)}
                        />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}

          {activeTab === "bio" && (
            <div className="space-y-3">
              <div className="text-[11px] font-bold uppercase tracking-wider" style={{ color: "var(--pf-dim)" }}>
                Physical, Form & Playing Profile
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-2">
                {player.bio.map((b) => (
                  <BioRow
                    key={b.key}
                    field={b}
                    onChange={(val) => onEditField(b.key, val)}
                    onRevert={() => onRevertField(b.key)}
                  />
                ))}
              </div>
            </div>
          )}

          {activeTab === "skills" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <div className="flex items-center gap-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider" style={{ color: "var(--pf-dim)" }}>
                    Skills & Playing Styles
                  </span>
                  <span
                    className="rounded border px-2 py-0.5 text-[11px] font-mono font-bold tabular-nums"
                    style={{
                      backgroundColor: "var(--pf-panel)",
                      borderColor: "var(--pf-line)",
                      color: "var(--pf-fg)",
                    }}
                  >
                    {totalActiveSkills} active
                  </span>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setActiveSkillsOnly((v) => !v)}
                    className="rounded border px-2.5 py-1 text-xs font-semibold cursor-pointer transition-colors"
                    style={{
                      backgroundColor: activeSkillsOnly ? "var(--pf-accent)" : "var(--pf-panel)",
                      borderColor: activeSkillsOnly ? "var(--pf-accent)" : "var(--pf-line_strong)",
                      color: activeSkillsOnly ? "var(--pf-ink)" : "var(--pf-dim)",
                    }}
                  >
                    Active only
                  </button>
                  <div
                    className="flex items-center gap-1.5 rounded border px-2.5 py-1"
                    style={{ backgroundColor: "var(--pf-panel)", borderColor: "var(--pf-line_strong)" }}
                  >
                    <Search className="h-3.5 w-3.5" style={{ color: "var(--pf-dim)" }} />
                    <input
                      type="text"
                      value={skillQuery}
                      onChange={(e) => setSkillQuery(e.target.value)}
                      placeholder="Filter skills…"
                      className="w-36 bg-transparent text-xs outline-none"
                      style={{ color: "var(--pf-fg)" }}
                    />
                  </div>
                </div>
              </div>

              {player.com_styles.length > 0 && (
                <div>
                  <div className="text-[11px] font-semibold mb-2" style={{ color: "var(--pf-dim)" }}>
                    COM Playing Styles
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {player.com_styles
                      .filter((s) => filterChip(s.label, s.active))
                      .map((chip) => (
                        <button
                          key={chip.key}
                          onClick={() => onEditField(chip.key, chip.active ? 0 : 1)}
                          className="flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-medium transition-all cursor-pointer"
                          style={{
                            backgroundColor: chip.active ? "var(--pf-accent)" : "var(--pf-panel)",
                            borderColor: chip.edited
                              ? "var(--pf-accent_hi)"
                              : chip.active
                                ? "var(--pf-accent)"
                                : "var(--pf-line_strong)",
                            color: chip.active ? "var(--pf-ink)" : "var(--pf-dim)",
                            fontWeight: chip.active ? 700 : 500,
                          }}
                        >
                          {chip.active && <Check className="h-3 w-3 stroke-[3]" />}
                          {chip.label}
                        </button>
                      ))}
                  </div>
                </div>
              )}

              <div>
                <div className="text-[11px] font-semibold mb-2" style={{ color: "var(--pf-dim)" }}>
                  Player Skills
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {player.skills
                    .filter((s) => filterChip(s.label, s.active))
                    .map((chip) => (
                      <button
                        key={chip.key}
                        onClick={() => onEditField(chip.key, chip.active ? 0 : 1)}
                        className="flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-medium transition-all cursor-pointer"
                        style={{
                          backgroundColor: chip.active ? "var(--pf-accent)" : "var(--pf-panel)",
                          borderColor: chip.edited
                            ? "var(--pf-accent_hi)"
                            : chip.active
                              ? "var(--pf-accent)"
                              : "var(--pf-line_strong)",
                          color: chip.active ? "var(--pf-ink)" : "var(--pf-dim)",
                          fontWeight: chip.active ? 700 : 500,
                        }}
                      >
                        {chip.active && <Check className="h-3 w-3 stroke-[3]" />}
                        {chip.label}
                      </button>
                    ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* RIGHT ANALYTICS DOCK */}
      {dockOpen && (
        <aside
          className="hidden lg:flex w-[272px] shrink-0 flex-col border-l overflow-y-auto"
          style={{
            backgroundColor: "var(--pf-panel)",
            borderColor: "var(--pf-line)",
          }}
        >
          {/* Stat Radar */}
          <div
            className="flex flex-col items-center justify-center p-3 border-b"
            style={{ borderColor: "var(--pf-line)" }}
          >
            <StatRadar points={player.radar} ghostPoints={player.original_radar} size={184} />
          </div>

          {/* Pitch Map & Player Bio Summary */}
          <div
            className="flex flex-col items-center gap-3 p-3 border-b"
            style={{ borderColor: "var(--pf-line)" }}
          >
            <PitchMap registered={player.position_name} playable={player.playable_positions} />

            <div className="w-full grid grid-cols-2 gap-1.5 text-[11px]">
              <div className="rounded border px-2 py-1" style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line)" }}>
                <div className="text-[10px]" style={{ color: "var(--pf-hint)" }}>Club</div>
                <div className="truncate font-medium" style={{ color: "var(--pf-fg)" }}>
                  {player.club || "Free Agent"}
                </div>
              </div>
              <div className="rounded border px-2 py-1" style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line)" }}>
                <div className="text-[10px]" style={{ color: "var(--pf-hint)" }}>Nation</div>
                <div className="truncate font-medium" style={{ color: "var(--pf-fg)" }}>
                  {player.nationality_name}
                </div>
              </div>
              <div className="rounded border px-2 py-1 font-mono tabular-nums" style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line)", color: "var(--pf-dim)" }}>
                {player.height} cm · {player.weight} kg
              </div>
              <div className="rounded border px-2 py-1 font-mono tabular-nums" style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line)", color: "var(--pf-dim)" }}>
                {player.age} yrs · {player.foot}
              </div>
            </div>
          </div>

          {/* Pending Edits Diff List */}
          <div className="flex-1 p-3 space-y-2">
            <div className="flex items-center justify-between">
              <span
                className="text-[10px] font-bold uppercase tracking-widest"
                style={{ color: pendingEdits.length > 0 ? "var(--pf-accent_text)" : "var(--pf-hint)" }}
              >
                Pending Edits ({pendingEdits.length})
              </span>
            </div>

            {pendingEdits.length === 0 ? (
              <div className="text-[11px]" style={{ color: "var(--pf-hint)" }}>
                No pending edits for this player.
              </div>
            ) : (
              <div className="space-y-1">
                {pendingEdits.map((ed) => (
                  <div
                    key={ed.key}
                    className="group flex items-center justify-between gap-2 rounded px-1.5 py-1 text-[11px] hover:bg-[var(--pf-hover)]"
                  >
                    <span className="truncate" style={{ color: "var(--pf-dim)" }}>
                      {ed.label}
                    </span>
                    <div className="flex items-center gap-1.5 shrink-0 font-mono tabular-nums">
                      <span style={{ color: "var(--pf-hint)" }}>{ed.from}</span>
                      <span style={{ color: "var(--pf-hint)" }}>→</span>
                      <span className="font-bold" style={{ color: "var(--pf-accent_text)" }}>
                        {ed.to}
                      </span>
                      <button
                        onClick={() => onRevertField(ed.key)}
                        className="opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
                        style={{ color: "var(--pf-dim)" }}
                        title={`Revert ${ed.label}`}
                      >
                        <RotateCcw className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </aside>
      )}
    </div>
  );
};
