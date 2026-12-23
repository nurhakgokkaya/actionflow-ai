import { useState, type FormEvent } from "react";
import { ArrowLeft, ArrowRight, Calendar, Download, Trash2, User } from "lucide-react";

import { api } from "../lib/api";
import { copy } from "../lib/i18n";
import type { Language, Priority, TaskItem, TaskStatus } from "../types";

interface KanbanBoardProps {
  lang: Language;
  meetingId: string | null;
  tasks: TaskItem[];
  onCreateTask: (payload: {
    title: string;
    assignee: string;
    due_date: string;
    priority: Priority;
  }) => void;
  onMoveTask: (taskId: string, nextStatus: TaskStatus) => void;
  onDeleteTask: (taskId: string) => void;
}

const COLUMNS: TaskStatus[] = ["todo", "in_progress", "done"];

export function KanbanBoard({
  lang,
  meetingId,
  tasks,
  onCreateTask,
  onMoveTask,
  onDeleteTask,
}: KanbanBoardProps) {
  const t = copy[lang];
  const [priorityFilter, setPriorityFilter] = useState<"all" | Priority>("all");
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [overCol, setOverCol] = useState<TaskStatus | null>(null);
  const [showAdd, setShowAdd] = useState(false);

  const [newTitle, setNewTitle] = useState("");
  const [newAssignee, setNewAssignee] = useState("");
  const [newDue, setNewDue] = useState("");
  const [newPriority, setNewPriority] = useState<Priority>("medium");

  const filtered =
    priorityFilter === "all" ? tasks : tasks.filter((item) => item.priority === priorityFilter);

  const colLabel = (status: TaskStatus) =>
    status === "todo" ? t.todo : status === "in_progress" ? t.inProgress : t.done;

  const priorityLabel = (p: Priority) => t[p] ?? p;

  const submitNewTask = (e: FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    onCreateTask({
      title: newTitle.trim(),
      assignee: newAssignee.trim(),
      due_date: newDue.trim(),
      priority: newPriority,
    });
    setNewTitle("");
    setNewAssignee("");
    setNewDue("");
    setNewPriority("medium");
    setShowAdd(false);
  };

  return (
    <section style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div className="kanban-toolbar">
        <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
          <h3 style={{ margin: 0, fontSize: "1.02rem", fontWeight: 800 }}>{t.kanbanTitle}</h3>
          <div className="filter-row">
            {(["all", "critical", "high", "medium", "low"] as const).map((p) => (
              <button
                key={p}
                type="button"
                className={`chip ${priorityFilter === p ? "active" : ""}`}
                onClick={() => setPriorityFilter(p)}
              >
                {p === "all" ? t.all : t[p]}
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: "flex", gap: 8 }}>
          <button type="button" className="btn btn-primary" onClick={() => setShowAdd((v) => !v)}>
            {t.addTask}
          </button>
          <a className="btn" href={api.exportTasksCsvUrl(meetingId)}>
            <Download size={14} />
            {t.exportCsv}
          </a>
        </div>
      </div>

      {showAdd && (
        <form className="add-task-form" onSubmit={submitNewTask}>
          <input
            type="text"
            placeholder={t.taskTitlePh}
            value={newTitle}
            autoFocus
            onChange={(e) => setNewTitle(e.target.value)}
          />
          <input
            type="text"
            placeholder={t.assigneePh}
            value={newAssignee}
            onChange={(e) => setNewAssignee(e.target.value)}
          />
          <input
            type="text"
            placeholder={t.duePh}
            value={newDue}
            onChange={(e) => setNewDue(e.target.value)}
          />
          <select value={newPriority} onChange={(e) => setNewPriority(e.target.value as Priority)}>
            <option value="critical">{t.critical}</option>
            <option value="high">{t.high}</option>
            <option value="medium">{t.medium}</option>
            <option value="low">{t.low}</option>
          </select>
          <button type="submit" className="btn btn-primary" disabled={!newTitle.trim()}>
            {t.saveTask}
          </button>
          <button type="button" className="btn" onClick={() => setShowAdd(false)}>
            {t.cancel}
          </button>
        </form>
      )}

      <div className="kanban-grid">
        {COLUMNS.map((status, colIdx) => {
          const colTasks = filtered.filter((item) => item.status === status);
          return (
            <div
              key={status}
              className={`kanban-col ${overCol === status ? "drag-over" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setOverCol(status);
              }}
              onDragLeave={() => setOverCol(null)}
              onDrop={(e) => {
                e.preventDefault();
                setOverCol(null);
                if (draggedId) {
                  onMoveTask(draggedId, status);
                  setDraggedId(null);
                }
              }}
            >
              <div className="col-head">
                <span className="col-title">{colLabel(status)}</span>
                <span className="col-count">{colTasks.length}</span>
              </div>

              {colTasks.length === 0 ? (
                <div className="empty-col">{t.emptyColumn}</div>
              ) : (
                colTasks.map((task) => (
                  <article
                    key={task.id}
                    className="task-card"
                    draggable
                    onDragStart={() => setDraggedId(task.id)}
                    onDragEnd={() => {
                      setDraggedId(null);
                      setOverCol(null);
                    }}
                  >
                    <div className="task-top">
                      <span className={`priority-pill ${task.priority}`}>
                        {priorityLabel(task.priority)}
                      </span>
                      <span className="cat-tag">{task.category}</span>
                    </div>

                    <p className="task-title">{task.title}</p>

                    <div className="task-meta">
                      <span>
                        <User size={12} />
                        {task.assignee}
                      </span>
                      {task.due_date && (
                        <span>
                          <Calendar size={12} />
                          {task.due_date}
                        </span>
                      )}
                    </div>

                    <div className="task-actions">
                      <div className="move-btns">
                        <button
                          type="button"
                          className="btn btn-ghost btn-icon"
                          disabled={colIdx === 0}
                          title={t.moveLeft}
                          aria-label={t.moveLeft}
                          onClick={() => onMoveTask(task.id, COLUMNS[colIdx - 1])}
                        >
                          <ArrowLeft size={14} />
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-icon"
                          disabled={colIdx === COLUMNS.length - 1}
                          title={t.moveRight}
                          aria-label={t.moveRight}
                          onClick={() => onMoveTask(task.id, COLUMNS[colIdx + 1])}
                        >
                          <ArrowRight size={14} />
                        </button>
                      </div>
                      <button
                        type="button"
                        className="del-btn"
                        title={t.deleteTask}
                        aria-label={`${t.deleteTask}: ${task.title}`}
                        onClick={() => onDeleteTask(task.id)}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </article>
                ))
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
