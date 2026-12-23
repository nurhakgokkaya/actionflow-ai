from app.services.extractor import extract_meeting_deterministic
from app.services.samples import get_sample_by_id


def test_turkish_sample_extraction():
    sample = get_sample_by_id("sprint-planning-tr")
    assert sample is not None
    result = extract_meeting_deterministic(sample["raw_notes"], title=sample["title"], lang="tr")
    assert len(result.decisions) >= 2
    assert len(result.risks) >= 2
    assert len(result.tasks) >= 3
    assignees = {t.assignee for t in result.tasks}
    assert "Ayşe" in assignees or "Kerem" in assignees
    assert any(t.priority in ("critical", "high") for t in result.tasks)


def test_english_sample_extraction():
    sample = get_sample_by_id("crm-migration-en")
    assert sample is not None
    result = extract_meeting_deterministic(sample["raw_notes"], title=sample["title"], lang="en")
    assert len(result.decisions) >= 2
    assert len(result.risks) >= 2
    assert len(result.tasks) >= 3
    assert any(t.assignee == "Nurhak" for t in result.tasks)
    assert any(t.due_date == "2027-01-12" for t in result.tasks)
