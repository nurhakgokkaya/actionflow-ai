export type Language = "tr" | "en";

export type Priority = "critical" | "high" | "medium" | "low";
export type TaskStatus = "todo" | "in_progress" | "done";

export interface HealthInfo {
  status: string;
  database_backend: string;
  has_server_gemini_key: boolean;
  model: string;
}

export interface SampleTranscriptInfo {
  id: string;
  title: string;
  language: "tr" | "en";
  description: string;
}

export interface TaskItem {
  id: string;
  meeting_id: string | null;
  title: string;
  assignee: string;
  due_date: string;
  priority: Priority;
  status: TaskStatus;
  category: string;
  rationale: string;
  created_at: string;
  updated_at: string;
}

export interface Meeting {
  id: string;
  title: string;
  source_type: string;
  summary: string;
  decisions: string[];
  risks: string[];
  mode: string;
  task_count: number;
  created_at: string;
}

export interface MeetingDetail extends Meeting {
  raw_notes: string;
  tasks: TaskItem[];
}

export interface StatsInfo {
  total_meetings: number;
  total_tasks: number;
  todo_count: number;
  in_progress_count: number;
  done_count: number;
  critical_open_count: number;
}
