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
} from "../types";

const BASE = "/api";

function headersWithKey(apiKey: string, extra?: Record<string, string>): Record<string, string> {
  const headers: Record<string, string> = { ...extra };
  const trimmed = apiKey.trim();
  if (trimmed) headers["X-Gemini-Api-Key"] = trimmed;
  return headers;
}

async function handleResponse<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    try {
      const data = (await resp.json()) as { detail?: string };
      if (data.detail) msg = data.detail;
    } catch {
      // keep default
    }
    throw new Error(msg);
  }
  if (resp.status === 204) return undefined as T;
  return (await resp.json()) as T;
}

export const api = {
  health: () => fetch(`${BASE}/health`).then((r) => handleResponse<HealthInfo>(r)),

  samples: () => fetch(`${BASE}/samples`).then((r) => handleResponse<SampleTranscriptInfo[]>(r)),

  stats: () => fetch(`${BASE}/stats`).then((r) => handleResponse<StatsInfo>(r)),

  listMeetings: () => fetch(`${BASE}/meetings`).then((r) => handleResponse<Meeting[]>(r)),

  getMeeting: (id: string) =>
    fetch(`${BASE}/meetings/${encodeURIComponent(id)}`).then((r) =>
      handleResponse<MeetingDetail>(r)
    ),

  extractMeeting: (payload: { title?: string; raw_notes: string; lang: Language }, apiKey: string) =>
    fetch(`${BASE}/meetings/extract`, {
      method: "POST",
      headers: headersWithKey(apiKey, { "Content-Type": "application/json" }),
      body: JSON.stringify(payload),
    }).then((r) => handleResponse<MeetingDetail>(r)),

  uploadTranscript: (file: File, lang: Language, apiKey: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("lang", lang);
    return fetch(`${BASE}/meetings/upload`, {
      method: "POST",
      headers: headersWithKey(apiKey),
      body: form,
    }).then((r) => handleResponse<MeetingDetail>(r));
  },

  importSample: (sampleId: string, apiKey: string) =>
    fetch(`${BASE}/meetings/sample`, {
      method: "POST",
      headers: headersWithKey(apiKey, { "Content-Type": "application/json" }),
      body: JSON.stringify({ sample_id: sampleId }),
    }).then((r) => handleResponse<MeetingDetail>(r)),

  deleteMeeting: (id: string) =>
    fetch(`${BASE}/meetings/${encodeURIComponent(id)}`, { method: "DELETE" }).then((r) =>
      handleResponse<void>(r)
    ),

  listTasks: (meetingId?: string | null) => {
    const qs = meetingId ? `?meeting_id=${encodeURIComponent(meetingId)}` : "";
    return fetch(`${BASE}/tasks${qs}`).then((r) => handleResponse<TaskItem[]>(r));
  },

  createTask: (payload: {
    meeting_id: string | null;
    title: string;
    assignee: string;
    due_date: string;
    priority: Priority;
    status?: TaskStatus;
    category?: string;
  }) =>
    fetch(`${BASE}/tasks`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => handleResponse<TaskItem>(r)),

  updateTask: (id: string, payload: Partial<Pick<TaskItem, "status" | "priority" | "assignee" | "title" | "due_date">>) =>
    fetch(`${BASE}/tasks/${encodeURIComponent(id)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => handleResponse<TaskItem>(r)),

  deleteTask: (id: string) =>
    fetch(`${BASE}/tasks/${encodeURIComponent(id)}`, { method: "DELETE" }).then((r) =>
      handleResponse<void>(r)
    ),

  exportMeetingMdUrl: (meetingId: string) => `${BASE}/meetings/${encodeURIComponent(meetingId)}/export.md`,
  exportTasksCsvUrl: (meetingId?: string | null) =>
    meetingId ? `${BASE}/tasks/export.csv?meeting_id=${encodeURIComponent(meetingId)}` : `${BASE}/tasks/export.csv`,
};
