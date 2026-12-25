import {
  ShieldCheck,
  ArrowRight,
  ScanText,
  Link2,
  UserCheck,
  Globe,
  PhoneCall,
  Layers,
  Eye,
  Lock,
} from 'lucide-react';

export default function Dashboard({ t, onStartDetection, onShowIntro }) {
  const benefits = [
    { icon: Layers, title: t.benefit1Title, desc: t.benefit1Desc },
    { icon: Eye, title: t.benefit2Title, desc: t.benefit2Desc },
    { icon: UserCheck, title: t.benefit3Title, desc: t.benefit3Desc },
    { icon: Globe, title: t.benefit4Title, desc: t.benefit4Desc },
    { icon: Lock, title: t.benefit5Title, desc: t.benefit5Desc },
    { icon: PhoneCall, title: t.benefit6Title, desc: t.benefit6Desc },
  ];

  return (
    <main className="animate-fade-up">
      <section className="hero">
        <div className="container hero-grid">
          <div>
            <div className="hero-kicker">
              <ShieldCheck size={16} />
              {t.heroKicker}
            </div>
            <h1 className="hero-title">MEIKANN</h1>
            <p className="hero-tagline">{t.brandTag}</p>
            <p className="hero-desc">{t.heroDesc}</p>
            <div className="hero-actions">
              <button id="start-detection-btn" className="btn btn-primary btn-lg" onClick={onStartDetection}>
                {t.startDetection}
                <ArrowRight size={19} />
              </button>
              <button className="btn btn-secondary btn-lg" onClick={onShowIntro}>
                {t.learnMore}
              </button>
            </div>
          </div>

          <aside className="hero-visual" aria-label="MEIKANN active protection capabilities">
            <div className="visual-header">
              <div className="visual-header-title">
                <ShieldCheck size={18} color="#5eead4" />
                {t.visualTitle}
              </div>
              <span className="visual-badge">{t.visualBadge}</span>
            </div>
            <div className="visual-stat-list">
              <div className="visual-row">
                <Link2 size={20} className="visual-row-icon" />
                <div>
                  <strong>{t.visualRow1Title}</strong>
                  <span>{t.visualRow1Desc}</span>
                </div>
              </div>
              <div className="visual-row">
                <ScanText size={20} className="visual-row-icon" />
                <div>
                  <strong>{t.visualRow2Title}</strong>
                  <span>{t.visualRow2Desc}</span>
                </div>
              </div>
              <div className="visual-row">
                <UserCheck size={20} className="visual-row-icon" />
                <div>
                  <strong>{t.visualRow3Title}</strong>
                  <span>{t.visualRow3Desc}</span>
                </div>
              </div>
            </div>
          </aside>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="purpose-band">
            <div>
              <h2 style={{ margin: '0 0 10px', fontSize: '1.5rem', fontWeight: 800, letterSpacing: '-0.02em' }}>
                {t.purposeTitle}
              </h2>
              <p style={{ margin: 0, color: 'var(--ink-secondary)', fontSize: '0.98rem' }}>
                {t.purposeDesc}
              </p>
            </div>
            <div className="purpose-langs" aria-label="Supported languages">
              <span className="lang-chip">English</span>
              <span className="lang-chip">தமிழ் (Tamil)</span>
              <span className="lang-chip">हिन्दी (Hindi)</span>
            </div>
          </div>
        </div>
      </section>

      <section className="section" style={{ paddingTop: 12 }}>
        <div className="container">
          <div className="section-header">
            <h2>{t.benefitsTitle}</h2>
          </div>
          <div className="benefits-grid">
            {benefits.map(({ icon: Icon, title, desc }) => (
              <div className="benefit-card" key={title}>
                <div className="benefit-icon">
                  <Icon size={21} />
                </div>
                <h3>{title}</h3>
                <p>{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
