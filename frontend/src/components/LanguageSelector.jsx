import { Check, ArrowLeft, ArrowRight, Globe } from 'lucide-react';
import { LANGUAGES } from '../i18n/uiText';

export default function LanguageSelector({ t, language, onSelectLanguage, onContinue, onBack }) {
  return (
    <main className="page-wrap animate-fade-up">
      <div className="container">
        <div className="page-header-row">
          <button className="btn btn-ghost" onClick={onBack}>
            <ArrowLeft size={17} />
            {t.backBtn}
          </button>
        </div>

        <div className="lang-panel">
          <div style={{ display: 'inline-flex', padding: 12, borderRadius: 16, background: 'var(--brand-soft)', color: 'var(--brand)', marginBottom: 14 }}>
            <Globe size={28} />
          </div>
          <h1>{t.chooseLangTitle}</h1>
          <p>{t.chooseLangDesc}</p>

          <div className="lang-grid" role="radiogroup" aria-label="Language selection">
            {LANGUAGES.map((lang) => {
              const active = language === lang.code;
              return (
                <button
                  key={lang.code}
                  id={`lang-option-${lang.code}`}
                  role="radio"
                  aria-checked={active}
                  className={`lang-card ${active ? 'selected' : ''}`}
                  onClick={() => onSelectLanguage(lang.code)}
                >
                  <span className="lang-script">{lang.native}</span>
                  <span className="lang-sub">{lang.label}</span>
                  {active && (
                    <span className="lang-check" aria-hidden="true">
                      <Check size={14} strokeWidth={3} />
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          <button id="lang-continue-btn" className="btn btn-primary btn-lg" onClick={onContinue}>
            {t.continueBtn}
            <ArrowRight size={18} />
          </button>
        </div>
      </div>
    </main>
  );
}
