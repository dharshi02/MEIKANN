import { X, MessageSquareWarning, ImageUp, UserCheck, ShieldCheck, ArrowRight } from 'lucide-react';

export default function IntroModal({ t, onClose }) {
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="intro-modal-title">
      <div className="modal-card">
        <button
          id="intro-close-btn"
          className="modal-close"
          onClick={onClose}
          aria-label="Close introduction"
        >
          <X size={18} />
        </button>

        <div className="modal-brand-row">
          <div className="brand-icon" aria-hidden="true">
            <ShieldCheck size={22} />
          </div>
          <div>
            <div className="brand-name">MEIKANN</div>
            <div className="brand-tag">{t.brandTag}</div>
          </div>
        </div>

        <h2 id="intro-modal-title" className="modal-title">
          {t.introTitle}
        </h2>
        <p className="modal-desc">{t.introDesc}</p>

        <div className="modal-caps">
          <div className="cap-card">
            <div className="cap-icon">
              <MessageSquareWarning size={20} />
            </div>
            <h3>{t.introCap1Title}</h3>
            <p>{t.introCap1Desc}</p>
          </div>
          <div className="cap-card">
            <div className="cap-icon">
              <ImageUp size={20} />
            </div>
            <h3>{t.introCap2Title}</h3>
            <p>{t.introCap2Desc}</p>
          </div>
          <div className="cap-card">
            <div className="cap-icon">
              <UserCheck size={20} />
            </div>
            <h3>{t.introCap3Title}</h3>
            <p>{t.introCap3Desc}</p>
          </div>
        </div>

        <div className="modal-footer">
          <span style={{ fontSize: '0.84rem', color: 'var(--ink-muted)', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <ShieldCheck size={16} color="var(--brand)" />
            {t.introPrivacy}
          </span>
          <button id="intro-get-started-btn" className="btn btn-primary btn-lg" onClick={onClose}>
            {t.getStarted}
            <ArrowRight size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
