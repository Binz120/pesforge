import React, { useEffect, useMemo, useRef, useState } from "react";
import { RotateCcw, Search, Check, ChevronDown } from "lucide-react";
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
      className="group flex items-center gap-2 rounded-lg px-2 py-1 transition-colors hover:bg-[var(--pf-hover)]"
      style={{
        borderLeft: field.edited ? "2px solid var(--pf-accent)" : "2px solid transparent",
      }}
      title={
        field.edited && field.original !== null
          ? `${field.label} · was ${field.original} (${field.min}–${field.max})`
          : `${field.label} (${field.min}–${field.max})`
      }
    >
      <span
        className="flex-1 text-xs truncate"
        style={{ color: field.edited ? "var(--pf-fg)" : "var(--pf-dim)" }}
      >
        {field.label}
      </span>

      {field.edited && (
        <button
          onClick={onRevert}
          className="opacity-0 group-hover:opacity-100 transition-opacity p-0.5 rounded hover:brightness-125 cursor-pointer"
          style={{ color: "var(--pf-accent_text)" }}
          title={`Revert to ${field.original}`}
          aria-label={`Revert ${field.label}`}
        >
          <RotateCcw className="h-3 w-3" />
        </button>
      )}

      {/* Slim tier-colored bar */}
      <div
        className="w-16 h-1.5 rounded-full overflow-hidden shrink-0 hidden sm:block"
        style={{ backgroundColor: "var(--pf-bar)" }}
      >
        <div
          className="h-full rounded-full transition-all duration-150"
          style={{
            width: `${Math.max(4, pct)}%`,
            backgroundColor: TIER_FG[field.tier] || "var(--pf-accent)",
          }}
        />
      </div>

      {/* Numeric box */}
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
        className="w-11 rounded-md border px-1.5 py-0.5 text-center text-xs font-bold tabular-nums outline-none transition-colors focus:border-[var(--pf-focus)]"
        style={{
          backgroundColor: TIER_BG[field.tier] || "var(--pf-bg)",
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
        className="w-full flex items-center justify-between gap-2 rounded-lg border px-2.5 py-1 text-xs text-left cursor-pointer"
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
          className="absolute left-0 right-0 top-8 z-40 rounded-xl border shadow-2xl overflow-hidden"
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
                className="w-full flex items-center justify-between rounded-md px-2 py-1 text-xs text-left hover:bg-[var(--pf-hover)] cursor-pointer"
                style={{
                  color: c.value === value ? "var(--pf-accent_text)" : "var(--pf-fg)",
                  fontWeight: c.value === value ? 700 : 400,
                }}
              >
                <span className="truncate">{c.label}</span>
                <span className="text-[10px] tabular-nums ml-2" style={{ color: "var(--pf-hint)" }}>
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
      className="group flex items-center justify-between gap-2.5 rounded-lg border px-2.5 py-1.5"
      style={{
        backgroundColor: "var(--pf-bg)",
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
          className="rounded-md border px-2 py-0.5 text-xs outline-none max-w-[165px]"
          style={{
            backgroundColor: "var(--pf-panel2)",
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
          className="w-16 rounded-md border px-2 py-0.5 text-right text-xs font-semibold tabular-nums outline-none"
          style={{
            backgroundColor: "var(--pf-panel2)",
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

  if (!player) {
    return (
      <div
        className="flex flex-1 items-center justify-center rounded-xl border text-xs"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line)",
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

  return (
    <div className="flex-1 overflow-y-auto pr-1 space-y-3 h-full">
      {/* HERO PLAYER CARD */}
      <section
        className="rounded-xl border p-4"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line)",
        }}
      >
        <div className="flex flex-wrap items-start justify-between gap-4">
          {/* Left: OVR Shield + Identity + Names */}
          <div className="flex-1 min-w-[280px] space-y-3">
            <div className="flex items-start gap-3.5">
              {/* OVR Shield */}
              <div
                className="flex flex-col items-center justify-center w-16 h-16 rounded-xl border-2 shrink-0 shadow-sm"
                style={{
                  backgroundColor: TIER_BG[player.ovr_tier],
                  borderColor: TIER_FG[player.ovr_tier],
                }}
              >
                <span
                  className="font-display text-2xl font-bold leading-none tabular-nums"
                  style={{ color: TIER_FG[player.ovr_tier] }}
                >
                  {player.ovr}
                </span>
                <span className="text-[9px] font-bold uppercase tracking-widest mt-1" style={{ color: "var(--pf-dim)" }}>
                  OVR
                </span>
              </div>

              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="font-display text-xl font-bold tracking-tight truncate" style={{ color: "var(--pf-fg)" }}>
                    {player.name || "(Unnamed slot)"}
                  </h2>
                  {player.original_ovr !== null && (
                    <span
                      className="rounded-full px-2 py-0.5 text-[10px] font-bold tabular-nums"
                      style={{
                        backgroundColor: "var(--pf-dirty)",
                        color: "var(--pf-accent_text)",
                      }}
                    >
                      was OVR {player.original_ovr}
                    </span>
                  )}
                  {player.dirty_count > 0 && (
                    <button
                      onClick={onRevertPlayer}
                      className="ml-auto flex items-center gap-1 rounded-lg border px-2 py-0.5 text-[11px] font-medium hover:brightness-125 cursor-pointer"
                      style={{
                        backgroundColor: "var(--pf-panel2)",
                        borderColor: "var(--pf-line_strong)",
                        color: "var(--pf-accent_text)",
                      }}
                    >
                      <RotateCcw className="h-3 w-3" />
                      Revert {player.dirty_count}
                    </button>
                  )}
                </div>

                <div className="mt-1 text-xs flex flex-wrap items-center gap-x-2 gap-y-0.5" style={{ color: "var(--pf-dim)" }}>
                  <span className="tabular-nums font-mono">ID {player.pid}</span>
                  <span>·</span>
                  <span>
                    {player.club
                      ? `${player.club}${player.squad_number ? ` (#${player.squad_number})` : ""}`
                      : "Free Agent"}
                  </span>
                  <span>·</span>
                  <span>{player.nationality_name}</span>
                </div>

                {/* Quick Bio Pills + Position Selector */}
                <div className="mt-2.5 flex items-center gap-1.5 flex-wrap">
                  <select
                    value={player.position}
                    onChange={(e) => onEditField("Position", Number(e.target.value))}
                    className="rounded-full border px-2.5 py-0.5 text-xs font-bold outline-none cursor-pointer"
                    style={{
                      backgroundColor: "var(--pf-sel)",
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
                        {pos.label}
                      </option>
                    ))}
                  </select>

                  {[
                    `${player.height} cm`,
                    `${player.weight} kg`,
                    `${player.age} yrs`,
                    `${player.foot} foot`,
                  ].map((chip) => (
                    <span
                      key={chip}
                      className="rounded-full border px-2.5 py-0.5 text-[11px] font-medium tabular-nums"
                      style={{
                        backgroundColor: "var(--pf-panel2)",
                        borderColor: "var(--pf-line)",
                        color: "var(--pf-dim)",
                      }}
                    >
                      {chip}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Name Slots */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 pt-1">
              {player.name_slots.map((slot) => {
                const bytesUsed = utf8Len(slot.value);
                const overLimit = bytesUsed > player.name_limit;
                return (
                  <div key={slot.key} className="space-y-1">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-medium" style={{ color: "var(--pf-dim)" }}>
                        {slot.label}
                      </span>
                      <span
                        className="tabular-nums font-mono text-[10px]"
                        style={{ color: overLimit ? "var(--pf-warn)" : "var(--pf-hint)" }}
                      >
                        {bytesUsed}/{player.name_limit}B
                      </span>
                    </div>
                    <div className="relative flex items-center">
                      <input
                        type="text"
                        value={slot.value}
                        onChange={(e) => onEditField(slot.key, e.target.value, true)}
                        className="w-full rounded-lg border px-2.5 py-1 text-xs outline-none transition-colors"
                        style={{
                          backgroundColor: "var(--pf-bg)",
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
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right: Visual Pitch Map & PES 6-Axis Radar */}
          <div className="flex items-center gap-3 shrink-0 mx-auto sm:mx-0">
            <PitchMap registered={player.position_name} playable={player.playable_positions} />
            <StatRadar points={player.radar} ghostPoints={player.original_radar} size={166} />
          </div>
        </div>
      </section>

      {/* SECTION NAVIGATION TABS (keeps scrolled workspace tidy on smaller screens too) */}
      <div className="flex items-center gap-1.5 border-b pb-2" style={{ borderColor: "var(--pf-line)" }}>
        {[
          { id: "abilities", label: "Abilities & Ratings" },
          { id: "bio", label: "Bio & Profile" },
          { id: "skills", label: `Skills & Styles (${totalActiveSkills})` },
        ].map((tab) => {
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className="rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors cursor-pointer"
              style={{
                backgroundColor: active ? "var(--pf-accent)" : "var(--pf-panel)",
                color: active ? "var(--pf-ink)" : "var(--pf-dim)",
                border: active ? "1px solid transparent" : "1px solid var(--pf-line)",
              }}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* ABILITIES (4 grouped cards) */}
      {activeTab === "abilities" && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-3 pb-2">
          {player.ability_groups.map((grp) => (
            <div
              key={grp.name}
              className="rounded-xl border p-3"
              style={{
                backgroundColor: "var(--pf-panel)",
                borderColor: "var(--pf-line)",
              }}
            >
              <div className="flex items-center justify-between border-b pb-2 mb-2" style={{ borderColor: "var(--pf-line_soft)" }}>
                <span
                  className="font-display text-[11px] font-bold uppercase tracking-wider"
                  style={{ color: "var(--pf-accent_text)" }}
                >
                  {grp.name}
                </span>
                <span
                  className="rounded-md px-2 py-0.5 text-[11px] font-bold tabular-nums"
                  style={{
                    backgroundColor: TIER_BG[grp.avg_tier],
                    color: TIER_FG[grp.avg_tier],
                  }}
                >
                  AVG {grp.avg}
                </span>
              </div>
              <div className="space-y-0.5">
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
      )}

      {/* BIO & PROFILE */}
      {activeTab === "bio" && (
        <section
          className="rounded-xl border p-4 pb-5"
          style={{
            backgroundColor: "var(--pf-panel)",
            borderColor: "var(--pf-line)",
          }}
        >
          <div className="text-[11px] font-bold uppercase tracking-wider mb-3" style={{ color: "var(--pf-accent_text)" }}>
            Physical, Form & Playing Profile
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-2.5">
            {player.bio.map((b) => (
              <BioRow
                key={b.key}
                field={b}
                onChange={(val) => onEditField(b.key, val)}
                onRevert={() => onRevertField(b.key)}
              />
            ))}
          </div>
        </section>
      )}

      {/* SKILLS & COM STYLES */}
      {activeTab === "skills" && (
        <section
          className="rounded-xl border p-4 space-y-4"
          style={{
            backgroundColor: "var(--pf-panel)",
            borderColor: "var(--pf-line)",
          }}
        >
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wider" style={{ color: "var(--pf-accent_text)" }}>
                Skills & Playing Styles
              </span>
              <span
                className="rounded-full px-2 py-0.5 text-[11px] font-bold tabular-nums"
                style={{
                  backgroundColor: "var(--pf-panel2)",
                  color: "var(--pf-fg)",
                }}
              >
                {totalActiveSkills} active
              </span>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setActiveSkillsOnly((v) => !v)}
                className="rounded-lg border px-2.5 py-1 text-xs font-semibold cursor-pointer transition-colors"
                style={{
                  backgroundColor: activeSkillsOnly ? "var(--pf-accent)" : "var(--pf-panel2)",
                  borderColor: activeSkillsOnly ? "var(--pf-accent)" : "var(--pf-line_strong)",
                  color: activeSkillsOnly ? "var(--pf-ink)" : "var(--pf-dim)",
                }}
              >
                Active only
              </button>
              <div
                className="flex items-center gap-1.5 rounded-lg border px-2.5 py-1"
                style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line_strong)" }}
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
                      className="flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-all cursor-pointer"
                      style={{
                        backgroundColor: chip.active ? "var(--pf-accent)" : "var(--pf-panel2)",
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
                    className="flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-all cursor-pointer"
                    style={{
                      backgroundColor: chip.active ? "var(--pf-accent)" : "var(--pf-panel2)",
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
        </section>
      )}
    </div>
  );
};
