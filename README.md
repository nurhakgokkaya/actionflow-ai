<div align="center">

# ActionFlow AI

**AI Meeting Notes & Task Automation Workbench (Gemini 4 Structured Outputs + Kanban Studio)**

[![CI](https://github.com/nurhakgokkaya/actionflow-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/nurhakgokkaya/actionflow-ai/actions/workflows/ci.yml)
![Release](https://img.shields.io/badge/Windows-.exe_Available-C2410C)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![React](https://img.shields.io/badge/React_19-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_4-8E75B2?logo=googlegemini&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-15803D)

</div>

---

## Overview

**ActionFlow AI** converts messy meeting transcripts, sprint planning logs, and raw notes into **structured executive briefs** (summary, decisions, risks/blockers) and an **interactive Kanban task board** with owners, deadlines, categories, and priority levels.

It enforces strict **schema-driven extraction** using **Pydantic v2 JSON Schema** passed directly into **Gemini 4 Hydrogen (`client.interactions.create` `response_format`)**, and includes a deterministic **Turkish & English Smart NLP fallback** so every feature works immediately without an API key.

<details>
<summary>🇹🇷 <b>Türkçe Özet</b> (Görüntülemek için tıklayın)</summary>

<br/>

**ActionFlow AI**, ham toplantı notlarını ve transkriptleri otomatik olarak **yönetici özeti, alınan kararlar, riskler/engeller** ve sürükle-bırak **Kanban görev panosuna** dönüştüren bir AI iş akışı otomasyon uygulamasıdır.

- **Yapılandırılmış Çıktı (Structured Output):** `MeetingExtractionResult` Pydantic v2 şeması doğrudan Gemini 4 `response_format` alanına verilerek kesin tipte JSON elde edilir.
- **İki Çalışma Modu:** API anahtarı olmadan yerleşik **Akıllı NLP Modu** ile Türkçe/İngilizce notları ayrıştırır; isteğe bağlı Gemini API anahtarı eklendiğinde **`gemini-4-hydrogen`** aktif olur.
- **Kanban & Dışa Aktarma:** Sürükle-bırak veya yön tuşlarıyla durum değiştirme, öncelik filtreleri, manuel görev ekleme, **Markdown özet** ve **CSV görev listesi** indirme.
- **Windows `.exe` Desteği:** Kurulumsuz tek dosya `ActionFlowAI.exe` doğrudan [GitHub Releases](https://github.com/nurhakgokkaya/actionflow-ai/releases/latest) üzerinden indirilebilir.

</details>

---

## Architecture

```mermaid
flowchart LR
    U["Browser (React 19 + TypeScript Kanban)"] -->|"/api/* (REST)"| API["FastAPI Backend"]
    API --> EXT["Smart NLP Extractor (TR/EN Fallback)"]
    API -->|"Optional Key"| GEM["Gemini 4 Hydrogen (Structured Output JSON Schema)"]
    EXT --> VAL["Pydantic v2 Schema Validation"]
    GEM --> VAL
    VAL --> DB[("PostgreSQL 16 / SQLite")]
    DB --> EXP["Markdown Brief & CSV Task Export"]
```

---

## Structured Output Schema

Both Gemini 4 and the zero-key NLP fallback validate output against [`MeetingExtractionResult`](backend/app/schemas.py):

```json
{
  "title": "Q1 Product Launch Planning",
  "summary": "2-4 sentence executive brief of key outcomes.",
  "decisions": ["Beta launch on PostgreSQL 16 scheduled for Jan 15."],
  "risks": ["Payment sandbox outage blocks integration testing."],
  "tasks": [
    {
      "title": "Complete security audit and JWT refresh tests",
      "assignee": "Ayşe",
      "due_date": "Friday",
      "priority": "critical",
      "category": "Security",
      "rationale": "Required prior to pilot release."
    }
  ]
}
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health, database backend, and active model |
| `GET` | `/api/samples` | List built-in Turkish & English sample transcripts |
| `GET` | `/api/stats` | Aggregated meeting and Kanban task counters |
| `GET` | `/api/meetings` | List processed meetings with task counts |
| `GET / DELETE` | `/api/meetings/{id}` | Inspect meeting brief/tasks or cascade-delete |
| `POST` | `/api/meetings/extract` | Extract brief & tasks from pasted transcript |
| `POST` | `/api/meetings/upload` | Upload `.txt` / `.md` transcript and extract |
| `POST` | `/api/meetings/sample` | Import & extract a sample transcript in 1 click |
| `GET` | `/api/meetings/{id}/export.md` | Export structured brief as Markdown |
| `GET / POST` | `/api/tasks` | List (filter by meeting/status/priority) or add tasks |
| `PATCH / DELETE` | `/api/tasks/{id}` | Update task status/priority/owner or delete |
| `GET` | `/api/tasks/export.csv` | Export tasks as CSV |

---

## Quick Start

### Option 1: Windows Standalone (`.exe`) — Zero Setup

Download **`ActionFlowAI.exe`** from [GitHub Releases](https://github.com/nurhakgokkaya/actionflow-ai/releases/latest) and double-click to run — no Python, Node.js, or Docker required.

### Option 2: Docker Compose (PostgreSQL 16 + FastAPI + React/Nginx)

```bash
cp .env.example .env
# Optional: set GEMINI_API_KEY in .env for Gemini 4 Structured Outputs
docker compose up --build
```

Open **http://localhost:3000** (API docs at **http://localhost:8000/docs**).

### Option 3: Local Development (SQLite Fallback)

**Backend:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend (separate terminal):**
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**.

---

## Testing & Verification

```bash
# Backend unit & API integration tests
cd backend && PYTHONPATH=. pytest -v

# Frontend TypeScript check & production build
cd frontend && npm run build
```

Both suites run automatically via [GitHub Actions CI](.github/workflows/ci.yml), and tagged releases (`v*`) compile and smoke-test `ActionFlowAI.exe` on `windows-latest` via [release-exe.yml](.github/workflows/release-exe.yml).

---

## License

Licensed under the [MIT License](LICENSE) — created by [Nurhak Gökkaya](https://github.com/nurhakgokkaya).
