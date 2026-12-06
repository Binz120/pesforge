import React, { useEffect, useState } from "react";
import { X, Search } from "lucide-react";
import { api } from "../api";
import type { PlayerDetail, PlayerListItem } from "../types";
import { StatRadar } from "./StatRadar";

interface CompareModalProps {
  open: boolean;
  initialIndex: number | null;
  onClose: () => void;
}

export const CompareModal: React.FC<CompareModalProps> = ({ open, initialIndex, onClose }) => {
  const [idxA, setIdxA] = useState<number | null>(initialIndex);
  const [idxB, setIdxB] = useState<number | null>(null);
  const [queryA, setQueryA] = useState("");
  const [queryB, setQueryB] = useState("");
  const [hitsA, setHitsA] = useState<PlayerListItem[]>([]);
  const [hitsB, setHitsB] = useState<PlayerListItem[]>([]);
  const [pair, setPair] = useState<{ a: PlayerDetail; b: PlayerDetail } | null>(null);

  useEffect(() => {
    if (!open) return;
    setIdxA(initialIndex);
    api
      .queryPlayers({
        search: "",
        pos_group: "ALL",
        edited_only: false,
        hide_blank: true,
        sort_by: "ovr",
        sort_desc: true,
        offset: 0,
        limit: 8,
      })
      .then((res) => {
        const pick = res.items.find((x) => x.index !== initialIndex) || res.items[0];
        if (pick) setIdxB(pick.index);
      })
      .catch(() => {});
  }, [open, initialIndex]);

  useEffect(() => {
    if (!open || idxA === null || idxB === null) return;
    api.comparePlayers(idxA, idxB).then(setPair).catch(() => {});
  }, [open, idxA, idxB]);

  useEffect(() => {
    if (!open || !queryA.trim()) {
      setHitsA([]);
      return;
    }
    const h = setTimeout(() => {
      api
        .queryPlayers({
          search: queryA,
          pos_group: "ALL",
          edited_only: false,
          hide_blank: true,
          sort_by: "ovr",
          sort_desc: true,
          offset: 0,
          limit: 6,
        })
        .then((r) => setHitsA(r.items))
        .catch(() => {});
    }, 80);
    return () => clearTimeout(h);
  }, [open, queryA]);

  useEffect(() => {
    if (!open || !queryB.trim()) {
      setHitsB([]);
      return;
    }
    const h = setTimeout(() => {
      api
        .queryPlayers({
          search: queryB,
          pos_group: "ALL",
          edited_only: false,
          hide_blank: true,
          sort_by: "ovr",
          sort_desc: true,
          offset: 0,
          limit: 6,
        })
        .then((r) => setHitsB(r.items))
        .catch(() => {});
    }, 80);
    return () => clearTimeout(h);
  }, [open, queryB]);

  if (!open) return null;

  const flatA = new Map<string, number>();
  const flatB = new Map<string, number>();
  const allLabels: string[] = [];
  if (pair) {
    for (const grp of pair.a.ability_groups) {
      for (const f of grp.fields) {
        flatA.set(f.label, f.value);
        allLabels.push(f.label);
      }
    }
    for (const grp of pair.b.ability_groups) {
      for (const f of grp.fields) {
        flatB.set(f.label, f.value);
      }
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-xs p-4">
      <div
        className="w-full max-w-4xl max-h-[88vh] flex flex-col rounded-2xl border shadow-2xl overflow-hidden"
        style={{ backgroundColor: "var(--pf-panel)", borderColor: "var(--pf-line_strong)" }}
      >
        <div
          className="flex items-center justify-between border-b px-5 py-3.5 shrink-0"
          style={{ borderColor: "var(--pf-line)" }}
        >
          <h2 className="text-sm font-bold" style={{ color: "var(--pf-fg)" }}>
            Compare Players
          </h2>
          <button
            onClick={onClose}
            className="rounded-lg border p-1 cursor-pointer hover:brightness-125"
            style={{ borderColor: "var(--pf-line)", color: "var(--pf-dim)" }}
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Search Pickers */}
        <div
          className="grid grid-cols-1 md:grid-cols-2 gap-3 p-4 border-b shrink-0"
          style={{ borderColor: "var(--pf-line)" }}
        >
          {[
            { label: "Player A", query: queryA, setQuery: setQueryA, hits: hitsA, pick: setIdxA, color: "var(--pf-accent)" },
            { label: "Player B", query: queryB, setQuery: setQueryB, hits: hitsB, pick: setIdxB, color: "var(--pf-magenta)" },
          ].map((side) => (
            <div key={side.label} className="relative">
              <div
                className="flex items-center gap-2 rounded-lg border px-2.5 py-1.5"
                style={{ backgroundColor: "var(--pf-bg)", borderColor: side.color }}
              >
                <Search className="h-3.5 w-3.5 shrink-0" style={{ color: side.color }} />
                <input
                  type="text"
                  value={side.query}
                  onChange={(e) => side.setQuery(e.target.value)}
                  placeholder={`Switch ${side.label}…`}
                  className="w-full bg-transparent text-xs outline-none"
                  style={{ color: "var(--pf-fg)" }}
                />
              </div>
              {side.hits.length > 0 && (
                <div
                  className="absolute left-0 right-0 top-9 z-40 rounded-xl border shadow-xl p-1"
                  style={{ backgroundColor: "var(--pf-panel2)", borderColor: "var(--pf-line_strong)" }}
                >
                  {side.hits.map((h) => (
                    <button
                      key={h.index}
                      onClick={() => {
                        side.pick(h.index);
                        side.setQuery("");
                      }}
                      className="w-full flex items-center justify-between rounded-md px-2 py-1 text-xs hover:bg-[var(--pf-hover)] cursor-pointer"
                      style={{ color: "var(--pf-fg)" }}
                    >
                      <span className="truncate">{h.name}</span>
                      <span className="tabular-nums text-[11px]" style={{ color: "var(--pf-dim)" }}>
                        {h.pos} · {h.ovr}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Body */}
        {pair && (
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            <div className="flex flex-col md:flex-row items-center justify-between gap-6">
              <div className="text-center md:text-left">
                <div className="text-xs font-bold uppercase" style={{ color: "var(--pf-accent)" }}>
                  Player A · OVR {pair.a.ovr}
                </div>
                <div className="text-lg font-extrabold" style={{ color: "var(--pf-fg)" }}>
                  {pair.a.name}
                </div>
                <div className="text-xs" style={{ color: "var(--pf-dim)" }}>
                  {pair.a.position_name} · {pair.a.club || "Free Agent"} · {pair.a.age} yrs
                </div>
              </div>

              <StatRadar
                points={pair.a.radar}
                comparePoints={pair.b.radar}
                primaryLabel={pair.a.name}
                compareLabel={pair.b.name}
                size={210}
              />

              <div className="text-center md:text-right">
                <div className="text-xs font-bold uppercase" style={{ color: "var(--pf-magenta)" }}>
                  Player B · OVR {pair.b.ovr}
                </div>
                <div className="text-lg font-extrabold" style={{ color: "var(--pf-fg)" }}>
                  {pair.b.name}
                </div>
                <div className="text-xs" style={{ color: "var(--pf-dim)" }}>
                  {pair.b.position_name} · {pair.b.club || "Free Agent"} · {pair.b.age} yrs
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-2 border-t pt-4" style={{ borderColor: "var(--pf-line)" }}>
              {allLabels.map((lbl) => {
                const va = flatA.get(lbl) ?? 0;
                const vb = flatB.get(lbl) ?? 0;
                const diff = va - vb;
                return (
                  <div
                    key={lbl}
                    className="flex items-center justify-between rounded-lg border px-3 py-1.5 text-xs"
                    style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line_soft)" }}
                  >
                    <span className="truncate flex-1" style={{ color: "var(--pf-dim)" }}>
                      {lbl}
                    </span>
                    <div className="flex items-center gap-3 tabular-nums font-bold">
                      <span style={{ color: va >= vb ? "var(--pf-accent_text)" : "var(--pf-fg)" }}>
                        {va}
                      </span>
                      <span
                        className="w-10 text-center text-[11px]"
                        style={{
                          color:
                            diff > 0
                              ? "var(--pf-green)"
                              : diff < 0
                                ? "var(--pf-magenta)"
                                : "var(--pf-hint)",
                        }}
                      >
                        {diff > 0 ? `+${diff}` : diff === 0 ? "=" : diff}
                      </span>
                      <span style={{ color: vb >= va ? "var(--pf-magenta)" : "var(--pf-fg)" }}>
                        {vb}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
