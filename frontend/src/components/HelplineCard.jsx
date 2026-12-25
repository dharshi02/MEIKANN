import { PhoneCall, ExternalLink, ShieldAlert } from 'lucide-react';

export default function HelplineCard({ helpline, isHighRisk }) {
  if (!helpline) return null;

  return (
    <section
      id="cybercrime-helpline-section"
      className={`helpline-card ${isHighRisk ? '' : 'subtle'}`}
      aria-label={helpline.title}
    >
      {isHighRisk && (
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            background: 'var(--risk-high)',
            color: '#fff',
            padding: '6px 14px',
            borderRadius: 999,
            fontSize: '0.84rem',
            fontWeight: 700,
            marginBottom: 14,
          }}
        >
          <ShieldAlert size={16} />
          {helpline.high_risk_banner}
        </div>
      )}

      <div className="helpline-top">
        <div>
          <h2 style={{ margin: '0 0 6px', fontSize: '1.22rem', fontWeight: 800 }}>
            {helpline.title}
          </h2>
          <p style={{ margin: 0, color: 'var(--ink-secondary)', maxWidth: 620, fontSize: '0.94rem' }}>
            {helpline.when_to_call}
          </p>
        </div>
        <div className="helpline-number" aria-label={`Helpline number ${helpline.number}`}>
          {helpline.number}
        </div>
      </div>

      <div className="helpline-actions">
        <a
          id="helpline-call-btn"
          href={`tel:${helpline.number}`}
          className={`btn ${isHighRisk ? 'btn-danger' : 'btn-primary'} btn-lg`}
        >
          <PhoneCall size={18} />
          {helpline.call_btn}
        </a>
        <a
          id="helpline-report-btn"
          href={helpline.portal_url}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-secondary btn-lg"
        >
          <ExternalLink size={18} />
          {helpline.report_btn}
        </a>
      </div>
    </section>
  );
}
