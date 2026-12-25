import { useEffect, useState } from 'react';
import {
  ArrowLeft,
  ShieldAlert,
  ShieldCheck,
  ShieldQuestion,
  AlertTriangle,
  Volume2,
  VolumeX,
  Link2,
  Phone,
  Mail,
  Info,
  RefreshCw,
} from 'lucide-react';
import { LANGUAGES } from '../i18n/uiText';
import RiskGauge from './RiskGauge';
import HighlightedMessage from './HighlightedMessage';
import HelplineCard from './HelplineCard';

function statusClass(status) {
  return (status || 'unable-to-check').toLowerCase().replace(/\s+/g, '-');
}

export default function ResultsView({ t, result, language, referenceImageUrl, onNewCheck, onBack }) {
  const [speaking, setSpeaking] = useState(false);
  const msg = result?.message_analysis || {};
  const urls = result?.url_analysis || [];
  const sender = result?.sender_verification || { phones: [], emails: [], total_checked: 0 };
  const isHighRisk = msg.risk_level === 'high';
  const hasTts = typeof window !== 'undefined' && 'speechSynthesis' in window;

  useEffect(() => {
    return () => {
      if (hasTts) {
        window.speechSynthesis.cancel();
      }
    };
  }, [hasTts]);

  const toggleTts = () => {
    if (!hasTts) return;
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    const textToRead = msg.tts_text || msg.summary_explanation || '';
    if (!textToRead) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(textToRead);
    utter.lang = (LANGUAGES.find((l) => l.code === language) || LANGUAGES[0]).locale;
    utter.rate = 0.96;
    utter.onend = () => setSpeaking(false);
    utter.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utter);
  };

  const RiskIcon =
    msg.risk_level === 'high'
      ? ShieldAlert
      : msg.risk_level === 'medium'
      ? AlertTriangle
      : msg.risk_level === 'low'
      ? ShieldCheck
      : ShieldQuestion;

  return (
    <main className="page-wrap animate-fade-up">
      <div className="container" style={{ maxWidth: 980 }}>
        <div className="page-header-row">
          <button className="btn btn-ghost" onClick={onBack}>
            <ArrowLeft size={17} />
            {t.backBtn}
          </button>
          <button id="new-check-btn" className="btn btn-secondary" onClick={onNewCheck}>
            <RefreshCw size={16} />
            {t.newCheckBtn}
          </button>
        </div>

        <div style={{ marginBottom: 22 }}>
          <h1 style={{ margin: '0 0 6px', fontSize: 'clamp(1.6rem, 3vw, 2.15rem)', fontWeight: 800, letterSpacing: '-0.02em' }}>
            {t.resultsTitle}
          </h1>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <span className="section-tag">
              {result.input_source?.toUpperCase()}
            </span>
            <span className="section-tag">
              {result.input_type?.replace(/_/g, ' ').toUpperCase()}
            </span>
            <span className="section-tag">
              {LANGUAGES.find((l) => l.code === language)?.native}
            </span>
          </div>
        </div>

        <div className="results-stack">
          {/* High-risk helpline surfaced prominently right at the top too */}
          {isHighRisk && <HelplineCard helpline={result.helpline} isHighRisk={true} />}

          {/* 1. MESSAGE & SCAM ANALYSIS (SEPARATE FROM SENDER VERIFICATION) */}
          <section className="result-card" id="message-analysis-section">
            <div className="result-card-head">
              <h2 className="result-card-title">
                <RiskIcon size={22} color={`var(--risk-${msg.risk_level || 'uncertain'})`} />
                {t.sectionMsgAnalysis}
              </h2>
              <span className={`risk-badge ${msg.risk_level || 'uncertain'}`}>
                {msg.risk_label}
              </span>
            </div>

            <div className="risk-overview">
              <RiskGauge score={msg.risk_score} level={msg.risk_level} />
              <div>
                <h3 style={{ margin: '0 0 8px', fontSize: '1.22rem', fontWeight: 800 }}>
                  {msg.category_title}
                </h3>
                <p style={{ margin: '0 0 12px', color: 'var(--ink-secondary)', fontSize: '0.96rem' }}>
                  {msg.summary_explanation}
                </p>

                {hasTts && (
                  <button id="tts-read-btn" className="btn btn-secondary" onClick={toggleTts} style={{ marginBottom: 14 }}>
                    {speaking ? <VolumeX size={17} /> : <Volume2 size={17} />}
                    {speaking ? t.stopReading : t.readAloud}
                  </button>
                )}

                {msg.reasons?.length > 0 && (
                  <div>
                    <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--ink)' }}>
                      {t.reasonsLabel}
                    </div>
                    <ul className="reason-list">
                      {msg.reasons.map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="experimental-note">
                  <Info size={15} style={{ flexShrink: 0, marginTop: 2 }} />
                  <span>{msg.experimental_label}</span>
                </div>
              </div>
            </div>
          </section>

          {/* 2. HIGHLIGHTED ORIGINAL MESSAGE */}
          <section className="result-card" id="highlighted-message-section">
            <div className="result-card-head">
              <h2 className="result-card-title">{t.sectionHighlights}</h2>
              {msg.highlighted_phrases?.length > 0 && (
                <span className="section-tag">
                  {msg.highlighted_phrases.length} found
                </span>
              )}
            </div>
            <HighlightedMessage
              text={result.original_text}
              phrases={msg.highlighted_phrases || []}
              noPhrasesText={t.noPhrasesFound}
            />
            {referenceImageUrl && (
              <div style={{ marginTop: 18 }}>
                <div className="field-label">{t.ocrOriginalImage}</div>
                <img
                  src={referenceImageUrl}
                  alt="Reference screenshot"
                  style={{ maxWidth: 320, maxHeight: 280, borderRadius: 12, border: '1px solid var(--border)', objectFit: 'contain' }}
                />
              </div>
            )}
          </section>

          {/* 3. PREDICTION & POSSIBLE SCAM SCENARIO */}
          <section className="result-card" id="scam-scenario-section">
            <div className="result-card-head">
              <h2 className="result-card-title">{t.sectionScenario}</h2>
              <span className="section-tag">{msg.predicted_category}</span>
            </div>

            <div className="scenario-grid">
              <div className="info-subbox">
                <h4>{t.scenarioLabel}</h4>
                <p>{msg.possible_scenario}</p>
              </div>
              <div className="info-subbox">
                <h4>{t.consequenceLabel}</h4>
                <p>{msg.potential_consequences}</p>
              </div>
            </div>

            {msg.recommended_actions?.length > 0 && (
              <div className="info-subbox" style={{ marginTop: 16 }}>
                <h4>{t.actionsLabel}</h4>
                <ul>
                  {msg.recommended_actions.map((act, idx) => (
                    <li key={idx}>{act}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {/* 4. URL ANALYSIS */}
          <section className="result-card" id="url-analysis-section">
            <div className="result-card-head">
              <h2 className="result-card-title">
                <Link2 size={20} color="var(--brand)" />
                {t.sectionUrls}
              </h2>
              <span className="section-tag">{urls.length} URL(s)</span>
            </div>
            <p style={{ margin: '0 0 14px', fontSize: '0.84rem', color: 'var(--ink-muted)' }}>
              {t.urlSafetyNote}
            </p>

            {urls.length === 0 ? (
              <p style={{ margin: 0, color: 'var(--ink-muted)', fontSize: '0.92rem' }}>{t.noUrlsFound}</p>
            ) : (
              urls.map((u, idx) => (
                <div className="entity-card" key={`${u.url}-${idx}`}>
                  <div className="entity-card-top">
                    <span className="entity-value">{u.url}</span>
                    <span className={`risk-badge ${u.risk_level}`}>
                      {u.risk_score}/100 • {u.risk_level.toUpperCase()}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.84rem', color: 'var(--ink-secondary)', marginBottom: 8 }}>
                    Host: <span className="mono">{u.hostname || 'unknown'}</span> | Scheme: <span className="mono">{u.scheme}</span>
                  </div>
                  {u.flags?.length > 0 && (
                    <ul className="reason-list" style={{ marginBottom: 10 }}>
                      {u.flags.map((f, i) => <li key={i}>{f}</li>)}
                    </ul>
                  )}
                  <div className="alert alert-info" style={{ marginTop: 8, padding: '10px 12px', fontSize: '0.82rem' }}>
                    <Info size={15} style={{ flexShrink: 0, marginTop: 2 }} />
                    <span>{u.reputation_check?.detail}</span>
                  </div>
                </div>
              ))
            )}
          </section>

          {/* 5. SEPARATE SENDER VERIFICATION SECTION */}
          <section className="result-card" id="sender-verification-section">
            <div className="result-card-head">
              <h2 className="result-card-title">
                <ShieldCheck size={21} color="var(--brand)" />
                {t.sectionSender}
              </h2>
              <span className="section-tag">{sender.total_checked} checked</span>
            </div>

            <p style={{ margin: '0 0 16px', fontSize: '0.85rem', color: 'var(--ink-muted)' }}>
              {t.senderNote}
            </p>

            {sender.total_checked === 0 ? (
              <p style={{ margin: 0, color: 'var(--ink-muted)', fontSize: '0.92rem' }}>{t.noSendersFound}</p>
            ) : (
              <div>
                {/* Phone Results */}
                {sender.phones?.map((ph, idx) => (
                  <div className="entity-card" key={`ph-${idx}`}>
                    <div className="entity-card-top">
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                        <Phone size={17} color="var(--brand)" />
                        <span className="entity-value">{ph.value}</span>
                      </span>
                      <span className={`status-pill ${statusClass(ph.status)}`}>
                        {ph.status_label || ph.status}
                      </span>
                    </div>

                    {ph.impersonation_warning && (
                      <div className="alert alert-warning" style={{ marginTop: 0, marginBottom: 12 }}>
                        <AlertTriangle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
                        <span>{ph.impersonation_warning}</span>
                      </div>
                    )}

                    <div className="check-matrix">
                      <div className="check-item">
                        <div className="check-item-title">{t.checkFormat}</div>
                        <div className="check-item-detail">
                          {ph.checks?.format_validation?.detail}
                          {ph.checks?.format_validation?.country_code && ` (${ph.checks.format_validation.country_code}, ${ph.checks.format_validation.region})`}
                        </div>
                      </div>
                      <div className="check-item">
                        <div className="check-item-title">{t.checkOfficial}</div>
                        <div className="check-item-detail">{ph.checks?.official_contact_match?.detail}</div>
                      </div>
                      <div className="check-item">
                        <div className="check-item-title">{t.checkReputation}</div>
                        <div className="check-item-detail">{ph.checks?.reputation_check?.detail}</div>
                      </div>
                    </div>
                  </div>
                ))}

                {/* Email Results */}
                {sender.emails?.map((em, idx) => (
                  <div className="entity-card" key={`em-${idx}`}>
                    <div className="entity-card-top">
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                        <Mail size={17} color="var(--brand)" />
                        <span className="entity-value">{em.value}</span>
                      </span>
                      <span className={`status-pill ${statusClass(em.status)}`}>
                        {em.status_label || em.status}
                      </span>
                    </div>

                    {em.impersonation_warning && (
                      <div className="alert alert-warning" style={{ marginTop: 0, marginBottom: 12 }}>
                        <AlertTriangle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
                        <span>{em.impersonation_warning}</span>
                      </div>
                    )}

                    <div className="check-matrix">
                      <div className="check-item">
                        <div className="check-item-title">{t.checkFormat}</div>
                        <div className="check-item-detail">{em.checks?.format_validation?.detail}</div>
                      </div>
                      <div className="check-item">
                        <div className="check-item-title">{t.checkOfficial}</div>
                        <div className="check-item-detail">{em.checks?.official_contact_match?.detail}</div>
                      </div>
                      <div className="check-item">
                        <div className="check-item-title">{t.checkAuth}</div>
                        <div className="check-item-detail">{em.checks?.domain_authentication?.detail}</div>
                      </div>
                      <div className="check-item">
                        <div className="check-item-title">{t.checkReputation}</div>
                        <div className="check-item-detail">{em.checks?.reputation_check?.detail}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* 6. HELPLINE (always displayed after analysis; subtle for non-high-risk) */}
          {!isHighRisk && <HelplineCard helpline={result.helpline} isHighRisk={false} />}
        </div>
      </div>
    </main>
  );
}
