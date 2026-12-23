from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Priority = Literal["critical", "high", "medium", "low"]
TaskStatus = Literal["todo", "in_progress", "done"]


class HealthOut(BaseModel):
    status: str
    database_backend: str
    has_server_gemini_key: bool
    model: str


class SampleTranscriptInfo(BaseModel):
    id: str
    title: str
    language: Literal["tr", "en"]
    description: str


class ExtractedTask(BaseModel):
    """Structured action item schema used by both Gemini 4 and local NLP extractor."""

    title: str = Field(..., description="Short, actionable task title starting with a verb.")
    assignee: str = Field(default="Unassigned", description="Person responsible for completing the task.")
    due_date: str = Field(default="", description="Deadline or target date if mentioned, else empty string.")
    priority: Priority = Field(default="medium", description="Urgency level: critical, high, medium, or low.")
    category: str = Field(default="General", description="Workstream such as Backend, Frontend, Data, Security, Ops, or General.")
    rationale: str = Field(default="", description="Brief context explaining why this action item matters.")


class MeetingExtractionResult(BaseModel):
    """Strict JSON schema passed to Gemini 4 Interactions API response_format."""

    title: str = Field(..., description="Concise meeting title.")
    summary: str = Field(..., description="2-4 sentence executive summary of the discussion.")
    decisions: list[str] = Field(default_factory=list, description="Explicit decisions agreed upon.")
    risks: list[str] = Field(default_factory=list, description="Risks, open blockers, or concerns raised.")
    tasks: list[ExtractedTask] = Field(default_factory=list, description="Concrete action items extracted.")


class ExtractRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=180)
    raw_notes: str = Field(..., min_length=15, max_length=100_000)
    lang: Literal["tr", "en"] = "tr"


class SampleExtractRequest(BaseModel):
    sample_id: str = Field(..., min_length=1, max_length=64)


class TaskCreate(BaseModel):
    meeting_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=220)
    assignee: str = Field(default="", max_length=100)
    due_date: str = Field(default="", max_length=60)
    priority: Priority = "medium"
    status: TaskStatus = "todo"
    category: str = Field(default="General", max_length=40)
    rationale: str = Field(default="", max_length=600)


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=220)
    assignee: Optional[str] = Field(default=None, max_length=100)
    due_date: Optional[str] = Field(default=None, max_length=60)
    priority: Optional[Priority] = None
    status: Optional[TaskStatus] = None
    category: Optional[str] = Field(default=None, max_length=40)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    meeting_id: Optional[str]
    title: str
    assignee: str
    due_date: str
    priority: str
    status: str
    category: str
    rationale: str
    created_at: datetime
    updated_at: datetime


class MeetingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    source_type: str
    summary: str
    decisions: list[str]
    risks: list[str]
    mode: str
    task_count: int = 0
    created_at: datetime


class MeetingDetailOut(MeetingOut):
    raw_notes: str
    tasks: list[TaskOut] = Field(default_factory=list)


class StatsOut(BaseModel):
    total_meetings: int
    total_tasks: int
    todo_count: int
    in_progress_count: int
    done_count: int
    critical_open_count: int
