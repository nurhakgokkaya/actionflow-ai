import { AlertTriangle, CheckCircle2, Download, Sparkles } from "lucide-react";

import { api } from "../lib/api";
import { copy } from "../lib/i18n";
import type { Language, MeetingDetail } from "../types";

interface MeetingBriefProps {
  lang: Language;
  meeting: MeetingDetail;
}

export function MeetingBrief({ lang, meeting }: MeetingBriefProps) {
  const t = copy[lang];
  const isAi = meeting.mode !== "smart-nlp";

  return (
    <section className="card">
      <div className="card-header">
        <div>
          <h2 className="card-title">{meeting.title}</h2>
          <span className={`mode-chip ${isAi ? "ai" : ""}`} style={{ marginTop: 6 }}>
            <Sparkles size={11} />
            {isAi ? t.modeAi : t.modeLocal}
          </span>
        </div>

        <a className="btn" href={api.exportMeetingMdUrl(meeting.id)}>
          <Download size={14} />
          {t.exportMd}
        </a>
      </div>

      <div className="card-body">
        <span className="section-label">{t.summary}</span>
        <p className="brief-summary">{meeting.summary}</p>

        <div className="brief-cols">
          <div className="brief-box decisions">
            <h4 style={{ color: "var(--ok)" }}>
              <CheckCircle2 size={14} />
              {t.decisions} ({meeting.decisions.length})
            </h4>
            {meeting.decisions.length > 0 ? (
              <ul>
                {meeting.decisions.map((d, i) => (
                  <li key={i}>{d}</li>
                ))}
              </ul>
            ) : (
              <p className="help-text">—</p>
            )}
          </div>

          <div className="brief-box risks">
            <h4 style={{ color: "var(--danger)" }}>
              <AlertTriangle size={14} />
              {t.risks} ({meeting.risks.length})
            </h4>
            {meeting.risks.length > 0 ? (
              <ul>
                {meeting.risks.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            ) : (
              <p className="help-text">—</p>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
