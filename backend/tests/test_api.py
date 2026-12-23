import os
import tempfile
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

_TMP_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP_DB.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.name}"

from app.database import Base, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas import ExtractedTask, MeetingExtractionResult  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    init_db()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_samples(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["model"] == "gemini-4-hydrogen"

    samples = client.get("/api/samples")
    assert samples.status_code == 200
    assert len(samples.json()) == 2


def test_sample_meeting_kanban_exports_and_cascade(client: TestClient):
    m_resp = client.post("/api/meetings/sample", json={"sample_id": "sprint-planning-tr"})
    assert m_resp.status_code == 201
    meeting = m_resp.json()
    assert meeting["mode"] == "smart-nlp"
    assert len(meeting["tasks"]) >= 3
    task_id = meeting["tasks"][0]["id"]

    # Move task to done
    patch_resp = client.patch(f"/api/tasks/{task_id}", json={"status": "done", "priority": "critical"})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "done"

    # Manual task creation
    manual = client.post(
        "/api/tasks",
        json={"meeting_id": meeting["id"], "title": "API dokümanını güncelle", "assignee": "Nurhak", "priority": "high"},
    )
    assert manual.status_code == 201

    stats = client.get("/api/stats").json()
    assert stats["total_meetings"] == 1
    assert stats["done_count"] == 1

    # Turkish title Markdown export must succeed with ASCII-safe header
    md_resp = client.get(f"/api/meetings/{meeting['id']}/export.md")
    assert md_resp.status_code == 200
    assert "text/markdown" in md_resp.headers["content-type"]
    assert "## Decisions" in md_resp.text

    csv_resp = client.get(f"/api/tasks/export.csv?meeting_id={meeting['id']}")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    # Cascade delete meeting removes its tasks
    del_resp = client.delete(f"/api/meetings/{meeting['id']}")
    assert del_resp.status_code == 204
    assert client.get("/api/tasks").json() == []


def test_upload_and_mocked_gemini_structured_output(client: TestClient):
    fake_result = MeetingExtractionResult(
        title="Security Audit Review",
        summary="Reviewed OAuth and database audit checklist.",
        decisions=["Rotate staging credentials weekly."],
        risks=["Missing rate limit on login route."],
        tasks=[
            ExtractedTask(
                title="Add API rate limiter",
                assignee="Nurhak",
                due_date="2027-01-10",
                priority="critical",
                category="Security",
                rationale="Mitigates brute-force risk.",
            )
        ],
    )

    with patch("app.main.extract_meeting_with_gemini", return_value=fake_result) as mock_extract:
        resp = client.post(
            "/api/meetings/upload",
            files={"file": ("audit_notes.txt", b"Security review notes: add rate limiter urgently.", "text/plain")},
            data={"lang": "en"},
            headers={"X-Gemini-Api-Key": "test-session-key"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["mode"] == "gemini-4-hydrogen"
        assert data["title"] == "Security Audit Review"
        assert data["tasks"][0]["priority"] == "critical"
        mock_extract.assert_called_once()
