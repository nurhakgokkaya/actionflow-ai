import { useCallback, useEffect, useState } from "react";
import { CheckSquare, Menu, Settings, X } from "lucide-react";

import { ExtractPanel } from "./components/ExtractPanel";
import { KanbanBoard } from "./components/KanbanBoard";
import { MeetingBrief } from "./components/MeetingBrief";
import { SettingsModal } from "./components/SettingsModal";
import { Sidebar } from "./components/Sidebar";
import { api } from "./lib/api";
import { copy } from "./lib/i18n";
import type {
  HealthInfo,
  Language,
  Meeting,
  MeetingDetail,
  Priority,
  SampleTranscriptInfo,
  StatsInfo,
  TaskItem,
  TaskStatus,
} from "./types";

const SESSION_KEY_STORAGE = "actionflow_session_gemini_key";

export default function App() {
  const [lang, setLang] = useState<Language>("tr");
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [samples, setSamples] = useState<SampleTranscriptInfo[]>([]);
  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [stats, setStats] = useState<StatsInfo | null>(null);
  const [activeMeeting, setActiveMeeting] = useState<MeetingDetail | null>(null);
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [viewMode, setViewMode] = useState<"extract" | "meeting" | "all_tasks">("extract");

  const [sessionApiKey, setSessionApiKey] = useState<string>(
    () => window.sessionStorage.getItem(SESSION_KEY_STORAGE) ?? ""
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [showSettings, setShowSettings] = useState(false);

  const t = copy[lang];
  const hasActiveKey = Boolean(sessionApiKey.trim() || health?.has_server_gemini_key);

  const refreshGlobal = useCallback(async () => {
    const [mList, s] = await Promise.all([api.listMeetings(), api.stats()]);
    setMeetings(mList);
    setStats(s);
    return mList;
  }, []);

  useEffect(() => {
    Promise.all([api.health(), api.samples(), api.listMeetings(), api.stats()])
      .then(([h, smp, mList, s]) => {
        setHealth(h);
        setSamples(smp);
        setMeetings(mList);
        setStats(s);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  const handleSaveKey = (key: string) => {
    setSessionApiKey(key);
    if (key) window.sessionStorage.setItem(SESSION_KEY_STORAGE, key);
    else window.sessionStorage.removeItem(SESSION_KEY_STORAGE);
  };

  const openMeeting = async (id: string) => {
    try {
      setError(null);
      const detail = await api.getMeeting(id);
      setActiveMeeting(detail);
      setTasks(detail.tasks);
      setViewMode("meeting");
      setSidebarOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const showAllTasks = async () => {
    try {
      setError(null);
      const all = await api.listTasks();
      setActiveMeeting(null);
      setTasks(all);
      setViewMode("all_tasks");
      setSidebarOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleExtract = async (title: string, rawNotes: string) => {
    try {
      setError(null);
      setBusy(true);
      const detail = await api.extractMeeting(
        { title: title || undefined, raw_notes: rawNotes, lang },
        sessionApiKey
      );
      await refreshGlobal();
      setActiveMeeting(detail);
      setTasks(detail.tasks);
      setViewMode("meeting");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleImportSample = async (sampleId: string) => {
    try {
      setError(null);
      setBusy(true);
      const detail = await api.importSample(sampleId, sessionApiKey);
      await refreshGlobal();
      setActiveMeeting(detail);
      setTasks(detail.tasks);
      setViewMode("meeting");
      setSidebarOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleUploadFile = async (file: File) => {
    try {
      setError(null);
      setBusy(true);
      const detail = await api.uploadTranscript(file, lang, sessionApiKey);
      await refreshGlobal();
      setActiveMeeting(detail);
      setTasks(detail.tasks);
      setViewMode("meeting");
      setSidebarOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteMeeting = async (id: string) => {
    try {
      setError(null);
      await api.deleteMeeting(id);
      await refreshGlobal();
      if (activeMeeting?.id === id) {
        setActiveMeeting(null);
        setTasks([]);
        setViewMode("extract");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleCreateTask = async (payload: {
    title: string;
    assignee: string;
    due_date: string;
    priority: Priority;
  }) => {
    try {
      setError(null);
      const created = await api.createTask({
        meeting_id: viewMode === "meeting" ? (activeMeeting?.id ?? null) : null,
        ...payload,
      });
      setTasks((prev) => [...prev, created]);
      await refreshGlobal();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleMoveTask = async (taskId: string, nextStatus: TaskStatus) => {
    try {
      setError(null);
      const updated = await api.updateTask(taskId, { status: nextStatus });
      setTasks((prev) => prev.map((item) => (item.id === taskId ? updated : item)));
      await refreshGlobal();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleDeleteTask = async (taskId: string) => {
    try {
      setError(null);
      await api.deleteTask(taskId);
      setTasks((prev) => prev.filter((item) => item.id !== taskId));
      await refreshGlobal();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <button
            type="button"
            className="btn btn-ghost btn-icon mobile-menu-btn"
            aria-label={t.menu}
            onClick={() => setSidebarOpen((v) => !v)}
          >
            <Menu size={18} />
          </button>
          <div className="brand-mark" aria-hidden="true">
            <CheckSquare size={18} />
          </div>
          <div>
            <h1 className="brand-title">ActionFlow</h1>
            <span className="brand-subtitle">{t.subtitle}</span>
          </div>
        </div>

        <div className="topbar-actions">
          <div className="lang-toggle" role="group" aria-label="Language">
            <button
              type="button"
              className={`lang-btn ${lang === "tr" ? "active" : ""}`}
              onClick={() => setLang("tr")}
            >
              TR
            </button>
            <button
              type="button"
              className={`lang-btn ${lang === "en" ? "active" : ""}`}
              onClick={() => setLang("en")}
            >
              EN
            </button>
          </div>
          <button type="button" className="btn" onClick={() => setShowSettings(true)}>
            <Settings size={14} />
            <span>{t.settings}</span>
          </button>
        </div>
      </header>

      <div className="workspace">
        <Sidebar
          lang={lang}
          isOpen={sidebarOpen}
          meetings={meetings}
          activeMeetingId={activeMeeting?.id ?? null}
          viewMode={viewMode}
          samples={samples}
          busy={busy}
          onNewExtraction={() => {
            setViewMode("extract");
            setSidebarOpen(false);
          }}
          onShowAllTasks={showAllTasks}
          onSelectMeeting={openMeeting}
          onDeleteMeeting={handleDeleteMeeting}
          onImportSample={handleImportSample}
          onUploadFile={handleUploadFile}
        />

        <main className="main-pane">
          <div className="main-inner">
            {error && (
              <div className="alert-banner" role="alert">
                <span>
                  <strong>{t.errorPrefix}:</strong> {error}
                </span>
                <button
                  type="button"
                  className="btn btn-ghost btn-icon"
                  aria-label={t.close}
                  onClick={() => setError(null)}
                >
                  <X size={14} />
                </button>
              </div>
            )}

            {stats && (
              <section className="stats-grid" aria-label="Metrics">
                <div className="stat-card">
                  <div className="stat-label">{t.statMeetings}</div>
                  <div className="stat-value">{stats.total_meetings}</div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">{t.statTotal}</div>
                  <div className="stat-value">{stats.total_tasks}</div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">{t.statDone}</div>
                  <div className="stat-value" style={{ color: "var(--ok)" }}>
                    {stats.done_count}
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">{t.statCritical}</div>
                  <div className="stat-value" style={{ color: "var(--danger)" }}>
                    {stats.critical_open_count}
                  </div>
                </div>
              </section>
            )}

            {viewMode === "extract" && (
              <ExtractPanel
                lang={lang}
                hasActiveKey={hasActiveKey}
                busy={busy}
                onExtract={handleExtract}
              />
            )}

            {viewMode === "meeting" && activeMeeting && (
              <>
                <MeetingBrief lang={lang} meeting={activeMeeting} />
                <KanbanBoard
                  lang={lang}
                  meetingId={activeMeeting.id}
                  tasks={tasks}
                  onCreateTask={handleCreateTask}
                  onMoveTask={handleMoveTask}
                  onDeleteTask={handleDeleteTask}
                />
              </>
            )}

            {viewMode === "all_tasks" && (
              <KanbanBoard
                lang={lang}
                meetingId={null}
                tasks={tasks}
                onCreateTask={handleCreateTask}
                onMoveTask={handleMoveTask}
                onDeleteTask={handleDeleteTask}
              />
            )}
          </div>
        </main>
      </div>

      {showSettings && (
        <SettingsModal
          lang={lang}
          currentKey={sessionApiKey}
          hasServerKey={Boolean(health?.has_server_gemini_key)}
          onClose={() => setShowSettings(false)}
          onSaveKey={handleSaveKey}
        />
      )}
    </div>
  );
}
