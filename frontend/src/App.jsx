import { useEffect, useState } from 'react';
import { UI_TEXT } from './i18n/uiText';
import { analyzeContent } from './services/api';
import IntroModal from './components/IntroModal';
import Navbar from './components/Navbar';
import Dashboard from './components/Dashboard';
import LanguageSelector from './components/LanguageSelector';
import InputHub from './components/InputHub';
import ResultsView from './components/ResultsView';

const SESSION_INTRO_KEY = 'meikann_intro_seen_session';

export default function App() {
  const [showIntro, setShowIntro] = useState(false);
  const [view, setView] = useState('dashboard'); // 'dashboard' | 'language' | 'input' | 'results'
  const [language, setLanguage] = useState('en');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [referenceImageUrl, setReferenceImageUrl] = useState(null);
  const [globalError, setGlobalError] = useState('');

  const t = UI_TEXT[language] || UI_TEXT.en;

  // Show introductory pop-up automatically once per new browser session
  useEffect(() => {
    try {
      const seen = sessionStorage.getItem(SESSION_INTRO_KEY);
      if (!seen) {
        setShowIntro(true);
      }
    } catch {
      setShowIntro(true);
    }
  }, []);

  const closeIntro = () => {
    setShowIntro(false);
    try {
      sessionStorage.setItem(SESSION_INTRO_KEY, '1');
    } catch {
      // ignore storage errors
    }
  };

  const handleAnalyze = async ({
    text,
    inputSource = 'text',
    extraPhones = [],
    extraEmails = [],
    extraSenderNames = [],
    referenceImageUrl: refImg = null,
  }) => {
    setGlobalError('');
    setIsAnalyzing(true);
    try {
      const data = await analyzeContent({
        text,
        language,
        inputSource,
        extraPhones,
        extraEmails,
        extraSenderNames,
      });
      setAnalysisResult(data);
      setReferenceImageUrl(refImg);
      setView('results');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (err) {
      setGlobalError(err.message || 'Analysis failed. Please check your connection and try again.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {showIntro && <IntroModal t={t} onClose={closeIntro} />}

      <Navbar
        t={t}
        language={language}
        onLanguageChange={(nextLang) => {
          setLanguage(nextLang);
          // Re-run current analysis in the newly selected language so explanations stay consistent
          if (view === 'results' && analysisResult?.original_text) {
            analyzeContent({
              text: analysisResult.original_text,
              language: nextLang,
              inputSource: analysisResult.input_source || 'text',
              extraPhones: analysisResult.entities_extracted?.phones || [],
              extraEmails: analysisResult.entities_extracted?.emails || [],
              extraSenderNames: analysisResult.entities_extracted?.sender_names || [],
            })
              .then(setAnalysisResult)
              .catch(() => {});
          }
        }}
        onNavigate={(nextView) => {
          setGlobalError('');
          setView(nextView);
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }}
        onShowIntro={() => setShowIntro(true)}
      />

      {globalError && (
        <div className="container" style={{ paddingTop: 16 }}>
          <div className="alert alert-error" role="alert">
            <span>{globalError}</span>
          </div>
        </div>
      )}

      <div style={{ flex: 1 }}>
        {view === 'dashboard' && (
          <Dashboard
            t={t}
            onStartDetection={() => {
              setView('language');
              window.scrollTo({ top: 0, behavior: 'smooth' });
            }}
            onShowIntro={() => setShowIntro(true)}
          />
        )}

        {view === 'language' && (
          <LanguageSelector
            t={t}
            language={language}
            onSelectLanguage={setLanguage}
            onContinue={() => {
              setView('input');
              window.scrollTo({ top: 0, behavior: 'smooth' });
            }}
            onBack={() => setView('dashboard')}
          />
        )}

        {view === 'input' && (
          <InputHub
            t={t}
            language={language}
            isAnalyzing={isAnalyzing}
            onAnalyze={handleAnalyze}
            onBack={() => setView('language')}
          />
        )}

        {view === 'results' && analysisResult && (
          <ResultsView
            t={t}
            result={analysisResult}
            language={language}
            referenceImageUrl={referenceImageUrl}
            onNewCheck={() => {
              setAnalysisResult(null);
              setReferenceImageUrl(null);
              setView('input');
              window.scrollTo({ top: 0, behavior: 'smooth' });
            }}
            onBack={() => setView('input')}
          />
        )}
      </div>

      <footer className="site-footer">
        <div className="container footer-inner">
          <div>
            <strong>MEIKANN</strong> — {t.brandTag}
          </div>
          <div style={{ maxWidth: 620 }}>{t.footerNote}</div>
        </div>
      </footer>
    </div>
  );
}
