import { useState } from 'react';
import { ShieldCheck, Globe, Menu, X } from 'lucide-react';
import { LANGUAGES } from '../i18n/uiText';

export default function Navbar({ t, language, onLanguageChange, onNavigate, onShowIntro }) {
  const [menuOpen, setMenuOpen] = useState(false);

  const handleNav = (view) => {
    setMenuOpen(false);
    onNavigate(view);
  };

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <button className="brand-mark" onClick={() => handleNav('dashboard')} aria-label="MEIKANN Home">
          <div className="brand-icon" aria-hidden="true">
            <ShieldCheck size={22} />
          </div>
          <div>
            <div className="brand-name">MEIKANN</div>
            <div className="brand-tag">{t.brandTag}</div>
          </div>
        </button>

        <nav className={`nav-links ${menuOpen ? 'open' : ''}`} aria-label="Main navigation">
          <button className="btn btn-ghost" onClick={() => handleNav('dashboard')}>
            {t.navHome}
          </button>
          <button
            className="btn btn-ghost"
            onClick={() => {
              setMenuOpen(false);
              onShowIntro();
            }}
          >
            {t.navHowItWorks}
          </button>
          <label className="nav-lang-select" aria-label="Select Language">
            <Globe size={15} color="var(--brand)" />
            <select
              value={language}
              onChange={(e) => onLanguageChange(e.target.value)}
              style={{ border: 'none', background: 'transparent', fontWeight: 600, color: 'inherit', cursor: 'pointer', outline: 'none' }}
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.native}
                </option>
              ))}
            </select>
          </label>
          <button className="btn btn-primary" onClick={() => handleNav('language')}>
            {t.navDetect}
          </button>
        </nav>

        <button
          className="nav-menu-btn"
          onClick={() => setMenuOpen((o) => !o)}
          aria-label="Toggle navigation menu"
        >
          {menuOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>
    </header>
  );
}
