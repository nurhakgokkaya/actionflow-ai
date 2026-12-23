import { useState, type FormEvent } from "react";
import { Sparkles } from "lucide-react";

import { copy } from "../lib/i18n";
import type { Language } from "../types";

interface ExtractPanelProps {
  lang: Language;
  hasActiveKey: boolean;
  busy: boolean;
  onExtract: (title: string, rawNotes: string) => void;
}

export function ExtractPanel({ lang, hasActiveKey, busy, onExtract }: ExtractPanelProps) {
  const t = copy[lang];
  const [title, setTitle] = useState("");
  const [notes, setNotes] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (notes.trim().length < 15 || busy) return;
    onExtract(title.trim(), notes.trim());
  };

  return (
    <section className="card">
      <div className="card-header">
        <div>
          <h2 className="card-title">{t.extractTitle}</h2>
          <p className="help-text" style={{ marginTop: 4 }}>
            {t.extractSubtitle}
          </p>
        </div>
        <span className={`mode-chip ${hasActiveKey ? "ai" : ""}`}>
          <Sparkles size={12} />
          {hasActiveKey ? t.modeAi : t.modeLocal}
        </span>
      </div>

      <form className="card-body" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="meeting-title-input">{t.meetingTitleLabel}</label>
          <input
            id="meeting-title-input"
            type="text"
            maxLength={180}
            placeholder={t.meetingTitlePlaceholder}
            value={title}
            disabled={busy}
            onChange={(e) => setTitle(e.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="meeting-notes-input">{t.notesLabel}</label>
          <textarea
            id="meeting-notes-input"
            placeholder={t.notesPlaceholder}
            value={notes}
            disabled={busy}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>

        <button
          id="btn-extract-meeting"
          type="submit"
          className="btn btn-primary"
          disabled={busy || notes.trim().length < 15}
        >
          {busy ? <span className="spinner" /> : <Sparkles size={15} />}
          {busy ? t.extracting : t.extractBtn}
        </button>
      </form>
    </section>
  );
}
