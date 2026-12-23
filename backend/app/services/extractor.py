"""Deterministic Turkish & English NLP meeting extractor (zero-key fallback)."""

import re

from app.schemas import ExtractedTask, MeetingExtractionResult, Priority

_TR_LOWER = str.maketrans({"İ": "i", "I": "ı"})

_SPEAKER_RE = re.compile(r"^([A-ZÇĞİÖŞÜ][a-zçğıöşüA-ZÇĞİÖŞÜ0-9_.\-]{1,28}):\s*(.+)$")
_MENTION_RE = re.compile(r"@([A-ZÇĞİÖŞÜa-zçğıöşü][a-zçğıöşüA-ZÇĞİÖŞÜ0-9_.-]{1,28})")
_ISO_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_DUE_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|"
    r"(?:by|until)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|eod|next\s+week|next\s+sprint)|"
    r"(?:pazartesi|salı|sali|çarşamba|carsamba|perşembe|persembe|cuma|cumartesi|pazar)(?:\s+gününe\s+kadar)?|"
    r"yarın|yarin|hafta\s+sonuna\s+kadar|bugün|bugun)\b",
    re.IGNORECASE,
)

_DECISION_CUES = (
    "karar:",
    "kararlaştırıldı",
    "karar verildi",
    "mutabık",
    "decision:",
    "decided to",
    "we will run",
    "agreed to",
    "approved",
)
_RISK_CUES = (
    "risk:",
    "riski",
    "bloke",
    "engel",
    "gecikme",
    "kesinti",
    "sorun",
    "blocker:",
    "risk ",
    "blocks ",
    "delay",
    "may break",
    "concern",
)
_ACTION_CUES = (
    "todo",
    "action:",
    "aksiyon:",
    "görev:",
    "hazırlayacak",
    "bitirecek",
    "tamamlanmalı",
    "düzeltmeli",
    "paylaşmalı",
    "çekebiliriz",
    "yapacak",
    "kontrol etmeli",
    "güncellemeli",
    "will ",
    "needs to",
    "must ",
    "should ",
    "follow-up",
    "schedule",
    "draft",
    "implement",
    "build",
    "update",
)


def _norm(val: str) -> str:
    return val.translate(_TR_LOWER).lower()


def _detect_priority(line_norm: str) -> Priority:
    if any(k in line_norm for k in ("critical", "kritik", "bloke", "blocker", "acil", "urgent", "hemen", "asap", "güvenlik", "security")):
        return "critical"
    if any(k in line_norm for k in ("high", "yüksek", "yuksek", "önemli", "onemli", "must", "düzeltmeli", "bitirecek", "friday", "cuma")):
        return "high"
    if any(k in line_norm for k in ("low", "düşük", "dusuk", "ileride", "nice to have", "next sprint")):
        return "low"
    return "medium"


def _detect_category(line_norm: str) -> str:
    if any(k in line_norm for k in ("güvenlik", "guvenlik", "security", "jwt", "sso", "auth", "kimlik")):
        return "Security"
    if any(k in line_norm for k in ("api", "backend", "queue", "webhook", "script", "postgresql", "database")):
        return "Backend"
    if any(k in line_norm for k in ("react", "frontend", "ui", "responsive", "mobil", "panel", "table")):
        return "Frontend"
    if any(k in line_norm for k in ("veri", "data", "csv", "utf-8", "dedup", "migration", "göç")):
        return "Data"
    if any(k in line_norm for k in ("yedek", "backup", "izleme", "monitor", "ci", "deploy", "ops", "test")):
        return "Ops"
    return "General"


def _clean_task_title(text: str) -> str:
    cleaned = re.sub(r"^(?:TODO|Action|Aksiyon|Görev|Low priority follow-up)\s*:?\s*", "", text, flags=re.IGNORECASE)
    cleaned = _MENTION_RE.sub("", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" -:;.,")
    if not cleaned:
        return text.strip()[:200]
    cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned[:200]


def extract_meeting_deterministic(
    raw_notes: str,
    title: str | None = None,
    lang: str = "tr",
) -> MeetingExtractionResult:
    """Parse raw meeting transcripts into structured summary, decisions, risks, and tasks."""
    lines = [ln.strip() for ln in raw_notes.replace("\r\n", "\n").splitlines() if ln.strip()]
    detected_title = (title or "").strip()
    if not detected_title:
        first_line = lines[0] if lines else ("Toplantı Özeti" if lang == "tr" else "Meeting Summary")
        if len(first_line) <= 100 and ":" not in first_line:
            detected_title = first_line
        else:
            detected_title = "Toplantı Özeti" if lang == "tr" else "Meeting Summary"

    decisions: list[str] = []
    risks: list[str] = []
    tasks: list[ExtractedTask] = []
    default_owner = "Atanmadı" if lang == "tr" else "Unassigned"

    for raw_line in lines:
        if raw_line == detected_title:
            continue

        speaker = ""
        body = raw_line
        sp_match = _SPEAKER_RE.match(raw_line)
        if sp_match:
            prefix, rest = sp_match.group(1), sp_match.group(2)
            if _norm(prefix) in ("karar", "decision"):
                decisions.append(rest.strip())
                continue
            if _norm(prefix) in ("risk", "blocker", "engel"):
                risks.append(rest.strip())
                continue
            if _norm(prefix) in ("action", "aksiyon", "görev", "todo"):
                body = rest.strip()
            else:
                speaker = prefix
                body = rest.strip()

        body_norm = _norm(body)

        if any(cue in body_norm for cue in _DECISION_CUES):
            decisions.append(body)
            continue

        if any(cue in body_norm for cue in _RISK_CUES) and "@" not in body:
            risks.append(body)
            continue

        is_action = "@" in body or any(cue in body_norm for cue in _ACTION_CUES)
        if is_action:
            mention = _MENTION_RE.search(body)
            assignee = mention.group(1) if mention else (speaker or default_owner)

            iso_match = _ISO_DATE_RE.search(body)
            due_match = iso_match or _DUE_RE.search(body)
            due_date = due_match.group(1).strip() if due_match else ""

            priority = _detect_priority(body_norm)
            category = _detect_category(body_norm)
            task_title = _clean_task_title(body)

            rationale = (
                f"Toplantı notlarından çıkarıldı ({category})."
                if lang == "tr"
                else f"Extracted from meeting notes ({category})."
            )
            tasks.append(
                ExtractedTask(
                    title=task_title,
                    assignee=assignee,
                    due_date=due_date,
                    priority=priority,
                    category=category,
                    rationale=rationale,
                )
            )

    if lang == "tr":
        summary = (
            f"'{detected_title}' toplantı notları analiz edildi: "
            f"{len(decisions)} karar, {len(risks)} risk/engel ve {len(tasks)} aksiyon maddesi çıkarıldı."
        )
    else:
        summary = (
            f"Analyzed '{detected_title}': extracted {len(decisions)} decisions, "
            f"{len(risks)} risks/blockers, and {len(tasks)} prioritized action items."
        )

    return MeetingExtractionResult(
        title=detected_title[:180],
        summary=summary,
        decisions=decisions[:12],
        risks=risks[:12],
        tasks=tasks[:25],
    )
