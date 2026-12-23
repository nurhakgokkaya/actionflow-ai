import { FileText, LayoutGrid, Plus, Trash2, UploadCloud } from "lucide-react";

import { copy } from "../lib/i18n";
import type { Language, Meeting, SampleTranscriptInfo } from "../types";

interface SidebarProps {
  lang: Language;
  isOpen: boolean;
  meetings: Meeting[];
  activeMeetingId: string | null;
  viewMode: "extract" | "meeting" | "all_tasks";
  samples: SampleTranscriptInfo[];
  busy: boolean;
  onNewExtraction: () => void;
  onShowAllTasks: () => void;
  onSelectMeeting: (id: string) => void;
  onDeleteMeeting: (id: string) => void;
  onImportSample: (sampleId: string) => void;
  onUploadFile: (file: File) => void;
}

export function Sidebar({
  lang,
  isOpen,
  meetings,
  activeMeetingId,
  viewMode,
  samples,
  busy,
  onNewExtraction,
  onShowAllTasks,
  onSelectMeeting,
  onDeleteMeeting,
  onImportSample,
  onUploadFile,
}: SidebarProps) {
  const t = copy[lang];

  return (
    <aside className={`sidebar ${isOpen ? "open" : ""}`} aria-label={t.meetings}>
      <section className="sidebar-stack">
        <button
          id="btn-new-extraction"
          type="button"
          className="btn btn-primary"
          onClick={onNewExtraction}
        >
          <Plus size={15} />
          {t.newMeeting}
        </button>

        <button
          type="button"
          className="btn"
          style={
            viewMode === "all_tasks"
              ? { borderColor: "var(--accent)", background: "var(--accent-soft)", color: "var(--accent-ink)" }
              : undefined
          }
          onClick={onShowAllTasks}
        >
          <LayoutGrid size={14} />
          {t.allTasksView}
        </button>

        <label className="upload-label">
          <input
            type="file"
            accept=".txt,.md,text/plain,text/markdown"
            disabled={busy}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) onUploadFile(file);
              e.target.value = "";
            }}
          />
          <UploadCloud size={15} />
          {t.uploadTranscript}
        </label>
      </section>

      {meetings.length > 0 && (
        <section>
          <span className="section-label">
            {t.meetings} ({meetings.length})
          </span>
          <div className="sidebar-stack">
            {meetings.map((m) => (
              <div
                key={m.id}
                className={`meeting-item ${viewMode === "meeting" && activeMeetingId === m.id ? "active" : ""}`}
              >
                <button
                  type="button"
                  className="meeting-item-btn"
                  onClick={() => onSelectMeeting(m.id)}
                >
                  <div className="meeting-name">{m.title}</div>
                  <div className="meeting-meta">
                    {m.task_count} {t.tasksSuffix}
                  </div>
                </button>
                <button
                  type="button"
                  className="del-btn"
                  title={t.deleteMeeting}
                  aria-label={`${t.deleteMeeting}: ${m.title}`}
                  onClick={() => onDeleteMeeting(m.id)}
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      <section>
        <span className="section-label">{t.samples}</span>
        <div className="sidebar-stack">
          {samples.map((s) => (
            <button
              key={s.id}
              type="button"
              className="sample-btn"
              disabled={busy}
              onClick={() => onImportSample(s.id)}
            >
              <FileText size={15} color="#C2410C" style={{ marginTop: 2, flexShrink: 0 }} />
              <div>
                <div className="meeting-name" style={{ whiteSpace: "normal", lineHeight: 1.3 }}>
                  {s.title}
                </div>
                <div className="meeting-meta">{s.language.toUpperCase()}</div>
              </div>
            </button>
          ))}
        </div>
      </section>
    </aside>
  );
}
