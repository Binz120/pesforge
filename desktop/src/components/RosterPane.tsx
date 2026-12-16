import React, { useRef } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import { Search, X, ArrowUpDown, ArrowUp, ArrowDown, CheckSquare, Square } from "lucide-react";
import type { PlayerListItem } from "../types";

interface RosterPaneProps {
  items: PlayerListItem[];
  total: number;
  filtered: number;
  checkedCount: number;
  selectedIndex: number | null;
  search: string;
  posGroup: string;
  editedOnly: boolean;
  sortBy: string;
  sortDesc: boolean;
  searchInputRef: React.RefObject<HTMLInputElement | null>;
  onSearchChange: (val: string) => void;
  onPosGroupChange: (grp: string) => void;
  onEditedOnlyChange: (val: boolean) => void;
  onSortChange: (col: string) => void;
  onSelectPlayer: (index: number) => void;
  onToggleCheck: (index: number, checked: boolean) => void;
  onCheckAllFiltered: (checked: boolean) => void;
}

const POS_COLOR: Record<string, string> = {
  GK: "var(--pf-pos_gk)",
  DEF: "var(--pf-pos_def)",
  MID: "var(--pf-pos_mid)",
  FWD: "var(--pf-pos_fwd)",
};

const TIER_COLOR: Record<number, string> = {
  0: "var(--pf-tier0)",
  1: "var(--pf-tier1)",
  2: "var(--pf-tier2)",
  3: "var(--pf-tier3)",
};

export const RosterPane: React.FC<RosterPaneProps> = ({
  items,
  total,
  filtered,
  checkedCount,
  selectedIndex,
  search,
  posGroup,
  editedOnly,
  sortBy,
  sortDesc,
  searchInputRef,
  onSearchChange,
  onPosGroupChange,
  onEditedOnlyChange,
  onSortChange,
  onSelectPlayer,
  onToggleCheck,
  onCheckAllFiltered,
}) => {
  const scrollRef = useRef<HTMLDivElement>(null);

  const rowVirtualizer = useVirtualizer({
    count: items.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => 34,
    overscan: 16,
  });

  const SortIcon = ({ col }: { col: string }) => {
    if (sortBy !== col) return <ArrowUpDown className="h-2.5 w-2.5 opacity-35" />;
    return sortDesc ? (
      <ArrowDown className="h-2.5 w-2.5" style={{ color: "var(--pf-accent)" }} />
    ) : (
      <ArrowUp className="h-2.5 w-2.5" style={{ color: "var(--pf-accent)" }} />
    );
  };

  return (
    <aside
      className="flex flex-col border-r overflow-hidden h-full"
      style={{
        backgroundColor: "var(--pf-bg)",
        borderColor: "var(--pf-line)",
      }}
    >
      {/* Compact Inline Filter Row */}
      <div
        className="flex items-center gap-1.5 px-2.5 py-2 border-b shrink-0"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line)",
        }}
      >
        <div
          className="flex-1 flex items-center gap-1.5 rounded border px-2 py-1 min-w-0"
          style={{
            backgroundColor: "var(--pf-bg)",
            borderColor: "var(--pf-line_strong)",
          }}
        >
          <Search className="h-3 w-3 shrink-0" style={{ color: "var(--pf-dim)" }} />
          <input
            ref={searchInputRef}
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search… (Ctrl+F)"
            className="w-full bg-transparent text-xs outline-none placeholder:text-[var(--pf-hint)]"
            style={{ color: "var(--pf-fg)" }}
          />
          {search && (
            <button
              onClick={() => onSearchChange("")}
              className="rounded p-0.5 hover:brightness-125 cursor-pointer"
              style={{ color: "var(--pf-dim)" }}
              aria-label="Clear search"
            >
              <X className="h-3 w-3" />
            </button>
          )}
        </div>

        <select
          value={posGroup}
          onChange={(e) => onPosGroupChange(e.target.value)}
          className="rounded border px-2 py-1 text-[11px] font-medium outline-none cursor-pointer shrink-0"
          style={{
            backgroundColor: "var(--pf-panel2)",
            borderColor: posGroup !== "ALL" ? "var(--pf-accent)" : "var(--pf-line_strong)",
            color: posGroup !== "ALL" ? "var(--pf-accent_text)" : "var(--pf-fg)",
          }}
          aria-label="Filter position"
        >
          <option value="ALL">Pos: All</option>
          <option value="GK">GK</option>
          <option value="DEF">DEF</option>
          <option value="MID">MID</option>
          <option value="FWD">FWD</option>
        </select>

        <button
          onClick={() => onEditedOnlyChange(!editedOnly)}
          className="rounded border px-2 py-1 text-[11px] font-medium transition-colors cursor-pointer shrink-0"
          style={{
            backgroundColor: editedOnly ? "var(--pf-dirty)" : "var(--pf-panel2)",
            borderColor: editedOnly ? "var(--pf-accent)" : "var(--pf-line_strong)",
            color: editedOnly ? "var(--pf-accent_text)" : "var(--pf-dim)",
          }}
          title="Show only players with unsaved edits"
        >
          Edited
        </button>
      </div>

      {/* Dense Table Header */}
      <div
        className="flex items-center px-2 py-1.5 border-b text-[10px] font-bold uppercase tracking-wider shrink-0"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line)",
          color: "var(--pf-hint)",
        }}
      >
        <button
          onClick={() => onCheckAllFiltered(checkedCount === 0)}
          className="w-6 flex items-center justify-center cursor-pointer hover:brightness-125 shrink-0"
          title={checkedCount > 0 ? "Clear ticked players" : "Tick all filtered players"}
          aria-label="Toggle select filtered"
        >
          {checkedCount > 0 ? (
            <CheckSquare className="h-3 w-3" style={{ color: "var(--pf-accent)" }} />
          ) : (
            <Square className="h-3 w-3 opacity-60" />
          )}
        </button>

        <button
          onClick={() => onSortChange("id")}
          className="w-16 flex items-center gap-1 pl-1 cursor-pointer hover:text-[var(--pf-fg)] shrink-0"
        >
          ID <SortIcon col="id" />
        </button>

        <button
          onClick={() => onSortChange("name")}
          className="flex-1 flex items-center gap-1 text-left cursor-pointer hover:text-[var(--pf-fg)] min-w-0"
        >
          NAME <SortIcon col="name" />
        </button>

        <button
          onClick={() => onSortChange("pos")}
          className="w-11 flex items-center justify-center gap-0.5 cursor-pointer hover:text-[var(--pf-fg)] shrink-0"
        >
          POS <SortIcon col="pos" />
        </button>

        <button
          onClick={() => onSortChange("ovr")}
          className="w-11 flex items-center justify-end gap-0.5 pr-1 cursor-pointer hover:text-[var(--pf-fg)] shrink-0"
        >
          OVR <SortIcon col="ovr" />
        </button>
      </div>

      {/* Virtualized Single-Line Table */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto relative">
        {items.length === 0 ? (
          <div className="p-6 text-center text-xs" style={{ color: "var(--pf-hint)" }}>
            No players match this filter.
          </div>
        ) : (
          <div
            style={{
              height: `${rowVirtualizer.getTotalSize()}px`,
              width: "100%",
              position: "relative",
            }}
          >
            {rowVirtualizer.getVirtualItems().map((vRow) => {
              const row = items[vRow.index];
              const isSelected = row.index === selectedIndex;
              return (
                <div
                  key={row.index}
                  onClick={() => onSelectPlayer(row.index)}
                  style={{
                    position: "absolute",
                    top: 0,
                    left: 0,
                    width: "100%",
                    height: `${vRow.size}px`,
                    transform: `translateY(${vRow.start}px)`,
                    backgroundColor: isSelected ? "var(--pf-sel)" : "transparent",
                    borderLeft: isSelected ? "2px solid var(--pf-accent)" : "2px solid transparent",
                    borderBottom: "1px solid var(--pf-line_soft)",
                  }}
                  className="flex items-center px-2 cursor-pointer transition-colors hover:bg-[var(--pf-hover)]"
                  title={`${row.name || "(Unnamed)"} · ${row.club || "Free Agent"}`}
                >
                  {/* Checkbox */}
                  <div
                    className="w-6 flex items-center justify-center shrink-0"
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleCheck(row.index, !row.checked);
                    }}
                  >
                    <div
                      className="h-3 w-3 rounded-xs flex items-center justify-center border transition-colors"
                      style={{
                        backgroundColor: row.checked ? "var(--pf-accent)" : "transparent",
                        borderColor: row.checked ? "var(--pf-accent)" : "var(--pf-line_strong)",
                      }}
                    >
                      {row.checked && (
                        <svg viewBox="0 0 12 12" className="h-2.5 w-2.5" fill="none">
                          <path
                            d="M2.5 6.5L5 9L9.5 3.5"
                            stroke="var(--pf-ink)"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      )}
                    </div>
                  </div>

                  {/* ID */}
                  <div
                    className="w-16 pl-1 text-[11px] font-mono tabular-nums shrink-0"
                    style={{ color: "var(--pf-dim)" }}
                  >
                    {row.pid}
                  </div>

                  {/* Name + Dirty Dot */}
                  <div className="flex-1 flex items-center gap-1.5 min-w-0 pr-2">
                    <span
                      className="text-xs font-medium truncate"
                      style={{ color: row.name ? "var(--pf-fg)" : "var(--pf-hint)" }}
                    >
                      {row.name || "(Unnamed slot)"}
                    </span>
                    {row.edited && (
                      <span
                        className="h-1.5 w-1.5 rounded-full shrink-0"
                        style={{ backgroundColor: "var(--pf-accent)" }}
                        title="Has unsaved edits"
                      />
                    )}
                  </div>

                  {/* Position */}
                  <div
                    className="w-11 text-center text-[11px] font-mono font-semibold shrink-0"
                    style={{ color: POS_COLOR[row.pos_group] || "var(--pf-dim)" }}
                  >
                    {row.pos}
                  </div>

                  {/* OVR */}
                  <div
                    className="w-11 text-right text-xs font-mono font-bold tabular-nums shrink-0 pr-1"
                    style={{ color: TIER_COLOR[row.ovr_tier] || "var(--pf-fg)" }}
                  >
                    {row.ovr}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Compact Roster Footer */}
      <div
        className="flex items-center justify-between px-3 py-1 border-t text-[11px] font-mono tabular-nums shrink-0"
        style={{
          backgroundColor: "var(--pf-panel)",
          borderColor: "var(--pf-line)",
          color: "var(--pf-dim)",
        }}
      >
        <span>
          {filtered === total
            ? `${total.toLocaleString()} players`
            : `${filtered.toLocaleString()} / ${total.toLocaleString()}`}
        </span>
        {checkedCount > 0 && (
          <span className="font-semibold" style={{ color: "var(--pf-accent_text)" }}>
            {checkedCount} ticked
          </span>
        )}
      </div>
    </aside>
  );
};
