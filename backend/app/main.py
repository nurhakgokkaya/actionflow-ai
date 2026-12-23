"""ActionFlow AI — FastAPI backend for Meeting Notes & Task Automation."""

from contextlib import asynccontextmanager
import csv
from io import StringIO
import logging
from pathlib import Path
import sys
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, init_db
from app.models import Meeting, Task
from app.schemas import (
    ExtractRequest,
    HealthOut,
    MeetingDetailOut,
    MeetingExtractionResult,
    MeetingOut,
    SampleExtractRequest,
    SampleTranscriptInfo,
    StatsOut,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from app.services.extractor import extract_meeting_deterministic
from app.services.gemini import extract_meeting_with_gemini
from app.services.samples import get_sample_by_id, get_sample_metadata

logger = logging.getLogger(__name__)
settings = get_settings()

_TR_ASCII_MAP = str.maketrans(
    {
        "ç": "c", "Ç": "c",
        "ğ": "g", "Ğ": "g",
        "ı": "i", "İ": "i",
        "ö": "o", "Ö": "o",
        "ş": "s", "Ş": "s",
        "ü": "u", "Ü": "u",
    }
)


def _ascii_slug(value: str, fallback: str = "export") -> str:
    lowered = (value or "").translate(_TR_ASCII_MAP).lower()
    slug = "".join(ch if (ch.isascii() and ch.isalnum()) else "_" for ch in lowered).strip("_")[:50]
    return slug or fallback


def _resolve_api_key(header_key: str | None) -> str | None:
    cleaned = (header_key or "").strip()
    if cleaned:
        return cleaned
    return (settings.gemini_api_key or "").strip() or None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ActionFlow AI API",
    description="AI Meeting Notes & Task Automation Workbench powered by Gemini 4 Structured Outputs, FastAPI, and PostgreSQL.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _save_extraction(
    db: Session,
    *,
    raw_notes: str,
    source_type: str,
    extracted: MeetingExtractionResult,
    mode: str,
) -> MeetingDetailOut:
    meeting = Meeting(
        title=extracted.title.strip()[:180],
        source_type=source_type,
        raw_notes=raw_notes,
        summary=extracted.summary.strip(),
        decisions=[d.strip() for d in extracted.decisions if d.strip()],
        risks=[r.strip() for r in extracted.risks if r.strip()],
        mode=mode,
    )
    db.add(meeting)
    db.flush()

    created_tasks: list[Task] = []
    for item in extracted.tasks:
        task = Task(
            meeting_id=meeting.id,
            title=item.title.strip()[:220],
            assignee=(item.assignee or "Unassigned").strip()[:100],
            due_date=(item.due_date or "").strip()[:60],
            priority=item.priority,
            status="todo",
            category=(item.category or "General").strip()[:40],
            rationale=(item.rationale or "").strip(),
        )
        db.add(task)
        created_tasks.append(task)

    db.commit()
    db.refresh(meeting)
    for t in created_tasks:
        db.refresh(t)

    return MeetingDetailOut(
        id=meeting.id,
        title=meeting.title,
        source_type=meeting.source_type,
        raw_notes=meeting.raw_notes,
        summary=meeting.summary,
        decisions=meeting.decisions,
        risks=meeting.risks,
        mode=meeting.mode,
        task_count=len(created_tasks),
        created_at=meeting.created_at,
        tasks=[TaskOut.model_validate(t) for t in created_tasks],
    )


def _run_extraction(
    *,
    raw_notes: str,
    title: str | None,
    lang: str,
    api_key: str | None,
) -> tuple[MeetingExtractionResult, str]:
    if api_key:
        try:
            result = extract_meeting_with_gemini(
                raw_notes=raw_notes,
                api_key=api_key,
                title=title,
                model=settings.gemini_model,
                lang=lang,
            )
            return result, settings.gemini_model
        except Exception as exc:
            logger.warning("Gemini structured output extraction failed: %s", exc)
            raise HTTPException(status_code=400, detail=f"Gemini API request failed: {exc}") from exc
    return extract_meeting_deterministic(raw_notes=raw_notes, title=title, lang=lang), "smart-nlp"


@app.get("/api/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(
        status="ok",
        database_backend=settings.database_backend,
        has_server_gemini_key=bool(settings.gemini_api_key),
        model=settings.gemini_model,
    )


@app.get("/api/samples", response_model=list[SampleTranscriptInfo])
def list_samples() -> list[SampleTranscriptInfo]:
    return [SampleTranscriptInfo(**item) for item in get_sample_metadata()]


@app.get("/api/stats", response_model=StatsOut)
def get_stats(db: Session = Depends(get_db)) -> StatsOut:
    total_meetings = db.scalar(select(func.count(Meeting.id))) or 0
    tasks = db.scalars(select(Task)).all()
    return StatsOut(
        total_meetings=total_meetings,
        total_tasks=len(tasks),
        todo_count=sum(1 for t in tasks if t.status == "todo"),
        in_progress_count=sum(1 for t in tasks if t.status == "in_progress"),
        done_count=sum(1 for t in tasks if t.status == "done"),
        critical_open_count=sum(
            1 for t in tasks if t.priority in ("critical", "high") and t.status != "done"
        ),
    )


@app.get("/api/meetings", response_model=list[MeetingOut])
def list_meetings(db: Session = Depends(get_db)) -> list[MeetingOut]:
    meetings = db.scalars(select(Meeting).order_by(Meeting.created_at.desc())).all()
    counts = dict(
        db.execute(
            select(Task.meeting_id, func.count(Task.id))
            .where(Task.meeting_id.is_not(None))
            .group_by(Task.meeting_id)
        ).all()
    )
    return [
        MeetingOut(
            id=m.id,
            title=m.title,
            source_type=m.source_type,
            summary=m.summary,
            decisions=m.decisions,
            risks=m.risks,
            mode=m.mode,
            task_count=counts.get(m.id, 0),
            created_at=m.created_at,
        )
        for m in meetings
    ]


@app.get("/api/meetings/{meeting_id}", response_model=MeetingDetailOut)
def get_meeting(meeting_id: str, db: Session = Depends(get_db)) -> MeetingDetailOut:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    tasks = db.scalars(
        select(Task).where(Task.meeting_id == meeting_id).order_by(Task.created_at.asc())
    ).all()
    return MeetingDetailOut(
        id=meeting.id,
        title=meeting.title,
        source_type=meeting.source_type,
        raw_notes=meeting.raw_notes,
        summary=meeting.summary,
        decisions=meeting.decisions,
        risks=meeting.risks,
        mode=meeting.mode,
        task_count=len(tasks),
        created_at=meeting.created_at,
        tasks=[TaskOut.model_validate(t) for t in tasks],
    )


@app.post("/api/meetings/extract", response_model=MeetingDetailOut, status_code=status.HTTP_201_CREATED)
def extract_meeting(
    payload: ExtractRequest,
    x_gemini_api_key: Optional[str] = Header(default=None, alias="X-Gemini-Api-Key"),
    db: Session = Depends(get_db),
) -> MeetingDetailOut:
    extracted, mode = _run_extraction(
        raw_notes=payload.raw_notes,
        title=payload.title,
        lang=payload.lang,
        api_key=_resolve_api_key(x_gemini_api_key),
    )
    return _save_extraction(
        db, raw_notes=payload.raw_notes, source_type="text", extracted=extracted, mode=mode
    )


@app.post("/api/meetings/upload", response_model=MeetingDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_transcript(
    file: UploadFile = File(...),
    lang: str = Form(default="tr"),
    x_gemini_api_key: Optional[str] = Header(default=None, alias="X-Gemini-Api-Key"),
    db: Session = Depends(get_db),
) -> MeetingDetailOut:
    file_name = Path(file.filename or "transcript.txt").name
    ext = Path(file_name).suffix.lower()
    if ext not in {".txt", ".md"}:
        raise HTTPException(status_code=400, detail="Unsupported file type. Upload a .txt or .md transcript.")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(status_code=400, detail="File exceeds 5 MB limit.")

    text_content = raw_bytes.decode("utf-8", errors="replace").strip()
    if len(text_content) < 15:
        raise HTTPException(status_code=400, detail="Transcript content is too short.")

    friendly_title = Path(file_name).stem.replace("_", " ").replace("-", " ")
    chosen_lang = "en" if lang == "en" else "tr"
    extracted, mode = _run_extraction(
        raw_notes=text_content,
        title=friendly_title,
        lang=chosen_lang,
        api_key=_resolve_api_key(x_gemini_api_key),
    )
    return _save_extraction(
        db, raw_notes=text_content, source_type="file", extracted=extracted, mode=mode
    )


@app.post("/api/meetings/sample", response_model=MeetingDetailOut, status_code=status.HTTP_201_CREATED)
def import_sample_meeting(
    payload: SampleExtractRequest,
    x_gemini_api_key: Optional[str] = Header(default=None, alias="X-Gemini-Api-Key"),
    db: Session = Depends(get_db),
) -> MeetingDetailOut:
    sample = get_sample_by_id(payload.sample_id)
    if sample is None:
        raise HTTPException(status_code=404, detail="Sample transcript not found.")
    extracted, mode = _run_extraction(
        raw_notes=sample["raw_notes"],
        title=sample["title"],
        lang=sample["language"],
        api_key=_resolve_api_key(x_gemini_api_key),
    )
    return _save_extraction(
        db, raw_notes=sample["raw_notes"], source_type="sample", extracted=extracted, mode=mode
    )


@app.delete("/api/meetings/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_meeting(meeting_id: str, db: Session = Depends(get_db)) -> None:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    db.delete(meeting)
    db.commit()


@app.get("/api/meetings/{meeting_id}/export.md")
def export_meeting_markdown(meeting_id: str, db: Session = Depends(get_db)) -> StreamingResponse:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    tasks = db.scalars(
        select(Task).where(Task.meeting_id == meeting_id).order_by(Task.created_at.asc())
    ).all()

    lines = [
        f"# {meeting.title}",
        "",
        "## Summary",
        meeting.summary,
        "",
    ]
    if meeting.decisions:
        lines.append("## Decisions")
        lines.extend(f"- {d}" for d in meeting.decisions)
        lines.append("")
    if meeting.risks:
        lines.append("## Risks & Blockers")
        lines.extend(f"- {r}" for r in meeting.risks)
        lines.append("")
    lines.append("## Action Items")
    if tasks:
        for t in tasks:
            check = "x" if t.status == "done" else " "
            due = f" (Due: {t.due_date})" if t.due_date else ""
            lines.append(f"- [{check}] **{t.title}** — *{t.assignee}* [{t.priority.upper()} | {t.category}]{due}")
    else:
        lines.append("- None")

    md_content = "\n".join(lines) + "\n"
    filename = f"{_ascii_slug(meeting.title, 'meeting_brief')}.md"
    return StreamingResponse(
        iter([md_content]),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/tasks", response_model=list[TaskOut])
def list_tasks(
    meeting_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TaskOut]:
    stmt = select(Task).order_by(Task.created_at.desc())
    if meeting_id:
        stmt = stmt.where(Task.meeting_id == meeting_id)
    if status_filter:
        stmt = stmt.where(Task.status == status_filter)
    if priority:
        stmt = stmt.where(Task.priority == priority)
    return [TaskOut.model_validate(t) for t in db.scalars(stmt).all()]


@app.post("/api/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> TaskOut:
    if payload.meeting_id and db.get(Meeting, payload.meeting_id) is None:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    task = Task(
        meeting_id=payload.meeting_id,
        title=payload.title.strip(),
        assignee=(payload.assignee or "Unassigned").strip(),
        due_date=payload.due_date.strip(),
        priority=payload.priority,
        status=payload.status,
        category=payload.category.strip() or "General",
        rationale=payload.rationale.strip(),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return TaskOut.model_validate(task)


@app.patch("/api/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: str, payload: TaskUpdate, db: Session = Depends(get_db)) -> TaskOut:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    if payload.title is not None:
        task.title = payload.title.strip()
    if payload.assignee is not None:
        task.assignee = payload.assignee.strip() or "Unassigned"
    if payload.due_date is not None:
        task.due_date = payload.due_date.strip()
    if payload.priority is not None:
        task.priority = payload.priority
    if payload.status is not None:
        task.status = payload.status
    if payload.category is not None:
        task.category = payload.category.strip() or "General"
    db.commit()
    db.refresh(task)
    return TaskOut.model_validate(task)


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str, db: Session = Depends(get_db)) -> None:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    db.delete(task)
    db.commit()


@app.get("/api/tasks/export.csv")
def export_tasks_csv(
    meeting_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    stmt = select(Task).order_by(Task.created_at.asc())
    if meeting_id:
        stmt = stmt.where(Task.meeting_id == meeting_id)
    tasks = db.scalars(stmt).all()

    buf = StringIO()
    cols = ["title", "assignee", "due_date", "priority", "status", "category"]
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for t in tasks:
        writer.writerow(
            {
                "title": t.title,
                "assignee": t.assignee,
                "due_date": t.due_date,
                "priority": t.priority,
                "status": t.status,
                "category": t.category,
            }
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="actionflow_tasks.csv"'},
    )


def _resolve_frontend_dist() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return (Path(sys._MEIPASS) / "frontend_dist").resolve()
    return (Path(__file__).resolve().parents[2] / "frontend" / "dist").resolve()


_FRONTEND_DIST = _resolve_frontend_dist()
if _FRONTEND_DIST.is_dir():
    if (_FRONTEND_DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=_FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="Not Found")
        if full_path:
            candidate = (_FRONTEND_DIST / full_path).resolve()
            if candidate.is_file() and candidate.is_relative_to(_FRONTEND_DIST):
                return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
