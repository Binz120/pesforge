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
    estimateSize: () => 50,
    overscan: 12,
  });

  const SortIcon = ({ col }: { col: string }) => {
    if (sortBy !== col) return <ArrowUpDown className="h-3 w-3 opacity-35" />;
    return sortDesc ? (
      <ArrowDown className="h-3 w-3" style={{ color: "var(--pf-accent)" }} />
    ) : (
      <ArrowUp className="h-3 w-3" style={{ color: "var(--pf-accent)" }} />
    );
  };

  return (
    <aside
      className="flex flex-col rounded-xl border overflow-hidden h-full"
      style={{
        backgroundColor: "var(--pf-panel)",
        borderColor: "var(--pf-line)",
      }}
    >
      {/* Scoped Search & Filters */}
      <div className="p-2.5 border-b space-y-2" style={{ borderColor: "var(--pf-line)" }}>
        <div
          className="flex items-center gap-2 rounded-lg border px-2.5 py-1.5"
          style={{
            backgroundColor: "var(--pf-bg)",
            borderColor: "var(--pf-line_strong)",
          }}
        >
          <Search className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--pf-dim)" }} />
          <input
            ref={searchInputRef}
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search name, club, shirt, ID… (Ctrl+F)"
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

        {/* Filter Chips */}
        <div className="flex items-center justify-between gap-1.5 flex-wrap">
          <div className="flex items-center gap-1">
            {["ALL", "GK", "DEF", "MID", "FWD"].map((grp) => {
              const active = posGroup === grp;
              return (
                <button
                  key={grp}
                  onClick={() => onPosGroupChange(grp)}
                  className="rounded-md px-2 py-0.5 text-[11px] font-semibold transition-colors cursor-pointer"
                  style={{
                    backgroundColor: active ? "var(--pf-accent)" : "var(--pf-panel2)",
                    color: active ? "var(--pf-ink)" : "var(--pf-dim)",
                  }}
                >
                  {grp === "ALL" ? "All" : grp}
                </button>
              );
            })}
          </div>
          <button
            onClick={() => onEditedOnlyChange(!editedOnly)}
            className="rounded-md border px-2 py-0.5 text-[11px] font-semibold transition-colors cursor-pointer"
            style={{
              backgroundColor: editedOnly
                ? "color-mix(in srgb, var(--pf-accent) 20%, var(--pf-panel2))"
                : "transparent",
              borderColor: editedOnly ? "var(--pf-accent)" : "var(--pf-line)",
              color: editedOnly ? "var(--pf-accent_text)" : "var(--pf-dim)",
            }}
          >
            Edited
          </button>
        </div>
      </div>

      {/* Column Headers */}
      <div
        className="flex items-center px-2.5 py-1.5 border-b text-[10px] font-bold uppercase tracking-wider shrink-0"
        style={{
          backgroundColor: "var(--pf-panel2)",
          borderColor: "var(--pf-line)",
          color: "var(--pf-dim)",
        }}
      >
        <button
          onClick={() => onCheckAllFiltered(checkedCount === 0)}
          className="w-6 flex items-center justify-center cursor-pointer hover:brightness-125 shrink-0"
          title={checkedCount > 0 ? "Clear ticked players" : "Tick all filtered players"}
          aria-label="Toggle select filtered"
        >
          {checkedCount > 0 ? (
            <CheckSquare className="h-3.5 w-3.5" style={{ color: "var(--pf-accent)" }} />
          ) : (
            <Square className="h-3.5 w-3.5 opacity-60" />
          )}
        </button>

        <button
          onClick={() => onSortChange("id")}
          className="w-14 flex items-center justify-end gap-1 pr-2 cursor-pointer hover:text-[var(--pf-fg)] shrink-0"
        >
          ID <SortIcon col="id" />
        </button>

        <button
          onClick={() => onSortChange("name")}
          className="flex-1 flex items-center gap-1 text-left cursor-pointer hover:text-[var(--pf-fg)] min-w-0"
        >
          Player & Club <SortIcon col="name" />
        </button>

        <button
          onClick={() => onSortChange("pos")}
          className="w-11 flex items-center justify-center gap-0.5 cursor-pointer hover:text-[var(--pf-fg)] shrink-0"
        >
          Pos <SortIcon col="pos" />
        </button>

        <button
          onClick={() => onSortChange("ovr")}
          className="w-11 flex items-center justify-end gap-0.5 cursor-pointer hover:text-[var(--pf-fg)] shrink-0"
        >
          OVR <SortIcon col="ovr" />
        </button>
      </div>

      {/* Virtualized List */}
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
                    borderLeft: isSelected ? "3px solid var(--pf-accent)" : "3px solid transparent",
                    borderBottom: "1px solid var(--pf-line_soft)",
                  }}
                  className="flex items-center px-2 cursor-pointer transition-colors hover:bg-[var(--pf-hover)]"
                >
                  {/* Custom checkbox */}
                  <div
                    className="w-6 flex items-center justify-center shrink-0"
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleCheck(row.index, !row.checked);
                    }}
                  >
                    <div
                      className="h-3.5 w-3.5 rounded flex items-center justify-center border transition-colors"
                      style={{
                        backgroundColor: row.checked ? "var(--pf-accent)" : "var(--pf-panel2)",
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
                    className="w-14 pr-2 text-right text-[11px] tabular-nums shrink-0"
                    style={{ color: "var(--pf-dim)" }}
                  >
                    {row.pid}
                  </div>

                  {/* Name & Club */}
                  <div className="flex-1 min-w-0 pr-2">
                    <div className="flex items-center gap-1.5 min-w-0">
                      <span
                        className="text-xs font-semibold truncate"
                        style={{ color: row.name ? "var(--pf-fg)" : "var(--pf-hint)" }}
                      >
                        {row.name || "(Unnamed slot)"}
                      </span>
                      {row.edited && (
                        <span
                          className="h-2 w-2 rounded-full shrink-0"
                          style={{ backgroundColor: "var(--pf-accent)" }}
                          title="Has unsaved edits"
                        />
                      )}
                    </div>
                    <div className="text-[11px] truncate" style={{ color: "var(--pf-hint)" }}>
                      {row.club ? `${row.club}${row.squad_number ? ` · #${row.squad_number}` : ""}` : "Free Agent"}
                    </div>
                  </div>

                  {/* Position Pill */}
                  <div className="w-11 flex justify-center shrink-0">
                    <span
                      className="rounded px-1.5 py-0.5 text-[10px] font-bold tracking-wide"
                      style={{
                        backgroundColor: `color-mix(in srgb, ${POS_COLOR[row.pos_group] || "var(--pf-dim)"} 16%, transparent)`,
                        color: POS_COLOR[row.pos_group] || "var(--pf-dim)",
                      }}
                    >
                      {row.pos}
                    </span>
                  </div>

                  {/* OVR */}
                  <div
                    className="w-11 text-right text-xs font-bold tabular-nums shrink-0 pr-1"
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

      {/* Roster Footer */}
      <div
        className="flex items-center justify-between px-3 py-1.5 border-t text-[11px] tabular-nums shrink-0"
        style={{
          backgroundColor: "var(--pf-panel2)",
          borderColor: "var(--pf-line)",
          color: "var(--pf-dim)",
        }}
      >
        <span>
          {filtered === total
            ? `${total.toLocaleString()} players`
            : `${filtered.toLocaleString()} of ${total.toLocaleString()}`}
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
