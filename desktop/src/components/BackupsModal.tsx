import React, { useEffect, useState } from "react";
import { Archive, RotateCcw, FileText, FolderOpen, X, CheckCircle2 } from "lucide-react";
import { api } from "../api";
import type { BackupEntry, ChangeReportEntry } from "../types";

interface BackupsModalProps {
  open: boolean;
  onClose: () => void;
  onRestored: (reloaded: boolean) => void;
}

export const BackupsModal: React.FC<BackupsModalProps> = ({ open, onClose, onRestored }) => {
  const [backupDir, setBackupDir] = useState("");
  const [backups, setBackups] = useState<BackupEntry[]>([]);
  const [reports, setReports] = useState<ChangeReportEntry[]>([]);
  const [reportText, setReportText] = useState<string | null>(null);
  const [reportTitle, setReportTitle] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  const refresh = () => {
    api
      .listBackups()
      .then((res) => {
        setBackupDir(res.backup_dir);
        setBackups(res.backups);
        setReports(res.reports);
      })
      .catch(() => {});
  };

  useEffect(() => {
    if (!open) return;
    setMessage(null);
    setReportText(null);
    refresh();
  }, [open]);

  if (!open) return null;

  async function handleRestore(entry: BackupEntry) {
    try {
      const res = await api.restoreBackup(entry.base);
      setMessage(`Restored ${entry.cpk_name} from ${entry.stamp}.`);
      onRestored(res.reloaded);
    } catch (e) {
      setMessage(`Restore failed: ${e}`);
    }
  }

  async function openReport(rep: ChangeReportEntry) {
    try {
      const res = await api.readChangeReport(rep.path);
      setReportTitle(rep.name);
      setReportText(res.content);
    } catch (e) {
      setMessage(`Could not read report: ${e}`);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-xs p-4">
      <div
        className="w-full max-w-4xl max-h-[85vh] flex flex-col rounded-2xl border shadow-2xl overflow-hidden"
        style={{ backgroundColor: "var(--pf-panel)", borderColor: "var(--pf-line_strong)" }}
      >
        <div
          className="flex items-center justify-between border-b px-5 py-3.5 shrink-0"
          style={{ borderColor: "var(--pf-line)" }}
        >
          <div className="flex items-center gap-2">
            <Archive className="h-4 w-4" style={{ color: "var(--pf-accent)" }} />
            <h2 className="text-sm font-bold" style={{ color: "var(--pf-fg)" }}>
              Backups & Change Reports
            </h2>
          </div>
          <div className="flex items-center gap-2">
            {backupDir && (
              <button
                onClick={() => api.openInFileManager(backupDir)}
                className="flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs hover:brightness-110 cursor-pointer"
                style={{
                  backgroundColor: "var(--pf-panel2)",
                  borderColor: "var(--pf-line_strong)",
                  color: "var(--pf-fg)",
                }}
              >
                <FolderOpen className="h-3.5 w-3.5" />
                Open Folder
              </button>
            )}
            <button
              onClick={onClose}
              className="rounded-lg border p-1 cursor-pointer hover:brightness-125"
              style={{ borderColor: "var(--pf-line)", color: "var(--pf-dim)" }}
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {message && (
          <div
            className="flex items-center gap-2 border-b px-5 py-2 text-xs"
            style={{
              backgroundColor: "color-mix(in srgb, var(--pf-green) 14%, var(--pf-bg))",
              borderColor: "var(--pf-line)",
              color: "var(--pf-fg)",
            }}
          >
            <CheckCircle2 className="h-3.5 w-3.5" style={{ color: "var(--pf-green)" }} />
            <span>{message}</span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 flex-1 overflow-hidden">
          {/* Left: Backups */}
          <div className="border-r p-4 overflow-y-auto space-y-2" style={{ borderColor: "var(--pf-line)" }}>
            <div className="text-[11px] font-bold uppercase tracking-wider mb-2" style={{ color: "var(--pf-dim)" }}>
              Snapshots ({backups.length})
            </div>
            {backups.length === 0 ? (
              <div className="text-xs" style={{ color: "var(--pf-hint)" }}>
                No backups created yet. Every save automatically takes a backup first.
              </div>
            ) : (
              backups.map((b) => (
                <div
                  key={b.base}
                  className="flex items-center justify-between gap-2 rounded-xl border p-2.5"
                  style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line)" }}
                >
                  <div className="min-w-0">
                    <div className="text-xs font-semibold truncate" style={{ color: "var(--pf-fg)" }}>
                      {b.cpk_name} · {b.kind || "backup"}
                    </div>
                    <div className="text-[11px] font-mono truncate" style={{ color: "var(--pf-hint)" }}>
                      {b.stamp} · {b.mode} ({(b.file_size / (1024 * 1024)).toFixed(1)} MB)
                    </div>
                  </div>
                  <button
                    onClick={() => handleRestore(b)}
                    className="flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-semibold shrink-0 hover:brightness-125 cursor-pointer"
                    style={{
                      backgroundColor: "var(--pf-panel2)",
                      borderColor: "var(--pf-line_strong)",
                      color: "var(--pf-accent_text)",
                    }}
                  >
                    <RotateCcw className="h-3 w-3" />
                    Restore
                  </button>
                </div>
              ))
            )}
          </div>

          {/* Right: Change Reports */}
          <div className="p-4 overflow-y-auto flex flex-col gap-2">
            <div className="text-[11px] font-bold uppercase tracking-wider" style={{ color: "var(--pf-dim)" }}>
              Save Change Logs ({reports.length})
            </div>
            {reports.length === 0 ? (
              <div className="text-xs" style={{ color: "var(--pf-hint)" }}>
                No change reports yet.
              </div>
            ) : (
              <div className="space-y-1.5 max-h-40 overflow-y-auto">
                {reports.map((r) => (
                  <button
                    key={r.path}
                    onClick={() => openReport(r)}
                    className="w-full flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-left text-xs hover:bg-[var(--pf-hover)] cursor-pointer"
                    style={{ backgroundColor: "var(--pf-bg)", borderColor: "var(--pf-line)", color: "var(--pf-fg)" }}
                  >
                    <FileText className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--pf-accent)" }} />
                    <span className="truncate font-mono">{r.name}</span>
                  </button>
                ))}
              </div>
            )}

            {reportText !== null && (
              <div
                className="flex-1 rounded-xl border p-3 overflow-auto font-mono text-[11px] whitespace-pre"
                style={{
                  backgroundColor: "var(--pf-bg)",
                  borderColor: "var(--pf-line_strong)",
                  color: "var(--pf-fg)",
                }}
              >
                <div className="font-bold mb-1.5" style={{ color: "var(--pf-accent_text)" }}>
                  {reportTitle}
                </div>
                {reportText}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
