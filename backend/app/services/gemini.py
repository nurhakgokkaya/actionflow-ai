"""Google Gemini 4 Interactions API Structured Outputs integration."""

from google import genai

from app.schemas import MeetingExtractionResult


def extract_meeting_with_gemini(
    raw_notes: str,
    api_key: str,
    title: str | None = None,
    model: str = "gemini-4-hydrogen",
    lang: str = "tr",
) -> MeetingExtractionResult:
    """Extract strictly typed summary, decisions, risks, and action items via Gemini 4."""
    client = genai.Client(api_key=api_key)
    target_lang = "Turkish" if lang == "tr" else "English"

    system_instruction = (
        "You are ActionFlow AI, an executive project manager and information systems analyst. "
        "Extract a structured brief from the raw meeting transcript strictly conforming to the JSON schema.\n"
        f"- Write title, summary, decisions, risks, task titles, and rationale in {target_lang}.\n"
        "- Assign concrete owners whenever mentioned (otherwise 'Atanmadı' in Turkish or 'Unassigned' in English).\n"
        "- Extract exact due dates or deadlines when stated; otherwise use an empty string.\n"
        "- Assign realistic priority levels: critical, high, medium, or low.\n"
        "- Categorize each task concisely (Backend, Frontend, Data, Security, Ops, or General)."
    )

    prompt = f"SUGGESTED TITLE: {title}\n\nMEETING TRANSCRIPT:\n{raw_notes}" if title else raw_notes

    interaction = client.interactions.create(
        model=model,
        system_instruction=system_instruction,
        input=prompt,
        store=False,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": MeetingExtractionResult.model_json_schema(),
        },
    )
    return MeetingExtractionResult.model_validate_json(interaction.output_text or "{}")
