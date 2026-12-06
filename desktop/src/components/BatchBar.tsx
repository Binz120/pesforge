import React, { useEffect, useState } from "react";
import { Layers, X } from "lucide-react";
import type { BulkFieldInfo } from "../types";

interface BatchBarProps {
  checkedCount: number;
  fields: BulkFieldInfo[];
  onApply: (field: string, op: string, amount: number) => void;
  onClear: () => void;
}

export const BatchBar: React.FC<BatchBarProps> = ({
  checkedCount,
  fields,
  onApply,
  onClear,
}) => {
  const [selectedField, setSelectedField] = useState(fields[0]?.label || "Speed");
  const [op, setOp] = useState<"set" | "add" | "sub">("add");
  const [amount, setAmount] = useState(1);

  useEffect(() => {
    if (fields.length && !fields.some((f) => f.label === selectedField)) {
      setSelectedField(fields[0].label);
    }
  }, [fields, selectedField]);

  if (checkedCount <= 0) return null;

  const info = fields.find((f) => f.label === selectedField) || { min: 0, max: 99 };

  return (
    <div
      className="flex items-center justify-between gap-3 border-t px-4 py-2 shrink-0 flex-wrap"
      style={{
        backgroundColor: "var(--pf-panel2)",
        borderColor: "var(--pf-accent)",
      }}
    >
      <div className="flex items-center gap-2.5 flex-wrap">
        <span
          className="flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-bold tabular-nums"
          style={{
            backgroundColor: "color-mix(in srgb, var(--pf-accent) 22%, transparent)",
            color: "var(--pf-accent_text)",
          }}
        >
          <Layers className="h-3.5 w-3.5" />
          {checkedCount} selected
        </span>

        <select
          value={selectedField}
          onChange={(e) => setSelectedField(e.target.value)}
          className="rounded-lg border px-2.5 py-1 text-xs outline-none"
          style={{
            backgroundColor: "var(--pf-bg)",
            borderColor: "var(--pf-line_strong)",
            color: "var(--pf-fg)",
          }}
          aria-label="Bulk edit field"
        >
          {fields.map((f) => (
            <option key={f.label} value={f.label}>
              {f.label} ({f.min}–{f.max})
            </option>
          ))}
        </select>

        <select
          value={op}
          onChange={(e) => setOp(e.target.value as "set" | "add" | "sub")}
          className="rounded-lg border px-2.5 py-1 text-xs outline-none"
          style={{
            backgroundColor: "var(--pf-bg)",
            borderColor: "var(--pf-line_strong)",
            color: "var(--pf-fg)",
          }}
          aria-label="Bulk operation"
        >
          <option value="set">Set to</option>
          <option value="add">Add (+)</option>
          <option value="sub">Subtract (−)</option>
        </select>

        <input
          type="number"
          min={op === "set" ? info.min : -99}
          max={op === "set" ? info.max : 99}
          value={amount}
          onChange={(e) => setAmount(Number(e.target.value) || 0)}
          className="w-20 rounded-lg border px-2.5 py-1 text-xs tabular-nums text-right outline-none"
          style={{
            backgroundColor: "var(--pf-bg)",
            borderColor: "var(--pf-line_strong)",
            color: "var(--pf-fg)",
          }}
          aria-label="Bulk amount"
        />

        <button
          onClick={() => onApply(selectedField, op, amount)}
          className="rounded-lg px-3.5 py-1 text-xs font-bold cursor-pointer hover:brightness-110"
          style={{
            backgroundColor: "var(--pf-accent)",
            color: "var(--pf-ink)",
          }}
        >
          Apply to {checkedCount}
        </button>
      </div>

      <button
        onClick={onClear}
        className="flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs cursor-pointer hover:brightness-125"
        style={{
          backgroundColor: "var(--pf-bg)",
          borderColor: "var(--pf-line_strong)",
          color: "var(--pf-dim)",
        }}
      >
        <X className="h-3.5 w-3.5" />
        Clear selection
      </button>
    </div>
  );
};
