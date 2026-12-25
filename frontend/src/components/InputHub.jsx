import { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  MessageSquareText,
  ImageUp,
  Mic,
  MicOff,
  SearchCheck,
  Trash2,
  AlertTriangle,
  Link2,
  Upload,
} from 'lucide-react';
import { LANGUAGES, SAMPLE_INPUTS } from '../i18n/uiText';
import { runImageOcr, transcribeAudioFile } from '../services/api';

const EMAIL_STRIP_RE = /\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b/g;
const URL_DETECT_RE = /(?:https?:\/\/|www\.)\S+|(?<![@\w/.-])(?:[a-z0-9-]+\.)+(?:com|in|org|net|xyz|top|click|vip|loan|win|gq|tk|ml|cf|ga|site|online|shop|ly|cfd|sbs|icu|info)\b/i;

function detectLocalType(text) {
  const trimmed = (text || '').trim();
  if (!trimmed) return null;
  const withoutEmails = trimmed.replace(EMAIL_STRIP_RE, ' ');
  const hasUrl = URL_DETECT_RE.test(withoutEmails);
  if (!hasUrl) return 'message_only';
  const withoutUrls = withoutEmails.replace(new RegExp(URL_DETECT_RE.source, 'gi'), '').replace(/\s+/g, '');
  if (withoutUrls.length <= 5) return 'url_only';
  return 'message_with_url';
}

export default function InputHub({ t, language, isAnalyzing, onAnalyze, onBack }) {
  const [mode, setMode] = useState('paste'); // 'paste' | 'screenshot' | 'voice'
  const [text, setText] = useState('');
  const [error, setError] = useState('');

  // Screenshot OCR state
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrWarning, setOcrWarning] = useState('');
  const [imagePreviewUrl, setImagePreviewUrl] = useState(null);
  const [ocrDone, setOcrDone] = useState(false);
  const [ocrText, setOcrText] = useState('');
  const [ocrPhones, setOcrPhones] = useState('');
  const [ocrEmails, setOcrEmails] = useState('');
  const [ocrSenders, setOcrSenders] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef(null);

  // Voice state
  const [isListening, setIsListening] = useState(false);
  const [voiceText, setVoiceText] = useState('');
  const [voiceUploading, setVoiceUploading] = useState(false);
  const [voiceNotice, setVoiceNotice] = useState('');
  const recognitionRef = useRef(null);
  const audioInputRef = useRef(null);

  const locale = useMemo(
    () => (LANGUAGES.find((l) => l.code === language) || LANGUAGES[0]).locale,
    [language]
  );

  const SpeechRecognition = typeof window !== 'undefined'
    ? window.SpeechRecognition || window.webkitSpeechRecognition
    : null;

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore
        }
      }
      if (imagePreviewUrl) {
        URL.revokeObjectURL(imagePreviewUrl);
      }
    };
  }, [imagePreviewUrl]);

  const inputType = useMemo(() => detectLocalType(text), [text]);

  const handlePasteAnalyse = () => {
    setError('');
    if (!text.trim()) {
      setError('Please paste a suspicious message, email, or website URL first.');
      return;
    }
    onAnalyze({ text: text.trim(), inputSource: 'text' });
  };

  const handleFileSelected = async (file) => {
    if (!file) return;
    setError('');
    setOcrWarning('');
    setOcrDone(false);

    if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
    const preview = URL.createObjectURL(file);
    setImagePreviewUrl(preview);
    setOcrLoading(true);

    try {
      const result = await runImageOcr(file, language);
      if (!result.success) {
        setError(result.error || 'OCR could not process this image.');
        setOcrLoading(false);
        return;
      }
      setOcrText(result.extracted_text || '');
      setOcrPhones((result.entities?.phones || []).join(', '));
      setOcrEmails((result.entities?.emails || []).join(', '));
      setOcrSenders((result.entities?.sender_names || []).join(', '));
      setOcrWarning(result.warning || '');
      setOcrDone(true);
    } catch (err) {
      setError(err.message || 'Failed to extract text from screenshot.');
    } finally {
      setOcrLoading(false);
    }
  };

  const handleOcrAnalyse = () => {
    setError('');
    const splitClean = (s) => s.split(',').map((v) => v.trim()).filter(Boolean);
    if (!ocrText.trim() && !ocrPhones.trim() && !ocrEmails.trim()) {
      setError('Please enter or correct the extracted text before running analysis.');
      return;
    }
    onAnalyze({
      text: ocrText.trim() || `${ocrPhones} ${ocrEmails}`.trim(),
      inputSource: 'ocr',
      extraPhones: splitClean(ocrPhones),
      extraEmails: splitClean(ocrEmails),
      extraSenderNames: splitClean(ocrSenders),
      referenceImageUrl: imagePreviewUrl,
    });
  };

  const toggleVoice = () => {
    setError('');
    setVoiceNotice('');
    if (!SpeechRecognition) {
      setVoiceNotice(t.voiceNotSupported);
      return;
    }
    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
      return;
    }
    try {
      const recog = new SpeechRecognition();
      recog.lang = locale;
      recog.continuous = true;
      recog.interimResults = true;

      let finalTranscript = voiceText ? voiceText + ' ' : '';
      recog.onresult = (event) => {
        let interim = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const piece = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += piece + ' ';
          } else {
            interim += piece;
          }
        }
        setVoiceText((finalTranscript + interim).trim());
      };
      recog.onerror = (event) => {
        setIsListening(false);
        setVoiceNotice(`Microphone input stopped (${event.error}). You can upload an audio file or edit text below.`);
      };
      recog.onend = () => {
        setIsListening(false);
      };
      recognitionRef.current = recog;
      recog.start();
      setIsListening(true);
    } catch {
      setVoiceNotice(t.voiceNotSupported);
    }
  };

  const handleAudioUpload = async (file) => {
    if (!file) return;
    setError('');
    setVoiceNotice('');
    setVoiceUploading(true);
    try {
      const res = await transcribeAudioFile(file, language);
      if (!res.success) {
        setError(res.error || 'Could not transcribe audio file.');
      } else {
        setVoiceText(res.transcript || '');
        setVoiceNotice(res.warning || '');
      }
    } catch (err) {
      setError(err.message || 'Audio transcription failed.');
    } finally {
      setVoiceUploading(false);
    }
  };

  const handleVoiceAnalyse = () => {
    setError('');
    if (!voiceText.trim()) {
      setError('Please record or enter a transcription before analysing.');
      return;
    }
    onAnalyze({ text: voiceText.trim(), inputSource: 'voice' });
  };

  return (
    <main className="page-wrap animate-fade-up">
      <div className="container" style={{ maxWidth: 920 }}>
        <div className="page-header-row">
          <button className="btn btn-ghost" onClick={onBack}>
            <ArrowLeft size={17} />
            {t.backBtn}
          </button>
          <span className="section-tag">
            {LANGUAGES.find((l) => l.code === language)?.native}
          </span>
        </div>

        <div style={{ marginBottom: 22 }}>
          <h1 style={{ margin: '0 0 8px', fontSize: 'clamp(1.6rem, 3vw, 2.1rem)', fontWeight: 800, letterSpacing: '-0.02em' }}>
            {t.inputTitle}
          </h1>
          <p style={{ margin: 0, color: 'var(--ink-secondary)' }}>{t.inputSubtitle}</p>
        </div>

        <div className="input-hub-card">
          <div className="mode-tabs" role="tablist" aria-label="Input methods">
            <button
              id="tab-paste"
              role="tab"
              aria-selected={mode === 'paste'}
              className={`mode-tab ${mode === 'paste' ? 'active' : ''}`}
              onClick={() => { setMode('paste'); setError(''); }}
            >
              <MessageSquareText size={17} />
              {t.tabPaste}
            </button>
            <button
              id="tab-screenshot"
              role="tab"
              aria-selected={mode === 'screenshot'}
              className={`mode-tab ${mode === 'screenshot' ? 'active' : ''}`}
              onClick={() => { setMode('screenshot'); setError(''); }}
            >
              <ImageUp size={17} />
              {t.tabScreenshot}
            </button>
            <button
              id="tab-voice"
              role="tab"
              aria-selected={mode === 'voice'}
              className={`mode-tab ${mode === 'voice' ? 'active' : ''}`}
              onClick={() => { setMode('voice'); setError(''); }}
            >
              <Mic size={17} />
              {t.tabVoice}
            </button>
          </div>

          {/* A. UNIFIED PASTE MESSAGE OR URL */}
          {mode === 'paste' && (
            <div>
              <textarea
                id="unified-message-input"
                className="unified-textarea"
                placeholder={t.pastePlaceholder}
                value={text}
                onChange={(e) => {
                  setText(e.target.value);
                  if (error) setError('');
                }}
                maxLength={10000}
              />

              <div className="input-meta-bar">
                <div>
                  {inputType === 'message_only' && (
                    <span className="detected-pill">
                      <MessageSquareText size={14} />
                      {t.detectedMessageOnly}
                    </span>
                  )}
                  {inputType === 'url_only' && (
                    <span className="detected-pill">
                      <Link2 size={14} />
                      {t.detectedUrlOnly}
                    </span>
                  )}
                  {inputType === 'message_with_url' && (
                    <span className="detected-pill">
                      <Link2 size={14} />
                      {t.detectedBoth}
                    </span>
                  )}
                </div>
                <span style={{ fontSize: '0.8rem', color: 'var(--ink-muted)' }} className="mono">
                  {text.length} / 10000
                </span>
              </div>

              <div className="samples-row">
                <span className="samples-label">{t.trySample}</span>
                <button className="sample-chip" onClick={() => setText(SAMPLE_INPUTS.otp)}>{t.sampleOtp}</button>
                <button className="sample-chip" onClick={() => setText(SAMPLE_INPUTS.url)}>{t.sampleUrl}</button>
                <button className="sample-chip" onClick={() => setText(SAMPLE_INPUTS.job)}>{t.sampleJob}</button>
                <button className="sample-chip" onClick={() => setText(SAMPLE_INPUTS.reported)}>{t.sampleReported}</button>
                <button className="sample-chip" onClick={() => setText(SAMPLE_INPUTS.genuine)}>{t.sampleGenuine}</button>
              </div>

              <div className="input-actions">
                <button
                  id="analyse-btn"
                  className="btn btn-primary btn-lg"
                  onClick={handlePasteAnalyse}
                  disabled={isAnalyzing}
                >
                  {isAnalyzing ? <span className="spinner" /> : <SearchCheck size={19} />}
                  {isAnalyzing ? t.analysing : t.analyseBtn}
                </button>
                <button
                  id="clear-btn"
                  className="btn btn-secondary"
                  onClick={() => { setText(''); setError(''); }}
                  disabled={isAnalyzing || !text}
                >
                  <Trash2 size={16} />
                  {t.clearBtn}
                </button>
              </div>
            </div>
          )}

          {/* B. IMAGE & SCREENSHOT UPLOAD WITH OCR */}
          {mode === 'screenshot' && (
            <div>
              {!ocrDone && !ocrLoading && (
                <div
                  className={`upload-zone ${dragActive ? 'drag' : ''}`}
                  onClick={() => fileInputRef.current?.click()}
                  onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
                  onDragLeave={() => setDragActive(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragActive(false);
                    const file = e.dataTransfer.files?.[0];
                    handleFileSelected(file);
                  }}
                >
                  <input
                    ref={fileInputRef}
                    id="screenshot-file-input"
                    type="file"
                    accept="image/png,image/jpeg,image/webp,image/bmp,image/tiff"
                    style={{ display: 'none' }}
                    onChange={(e) => handleFileSelected(e.target.files?.[0])}
                  />
                  <div className="upload-zone-icon">
                    <ImageUp size={26} />
                  </div>
                  <div style={{ fontWeight: 700, fontSize: '1.02rem', marginBottom: 6 }}>{t.uploadTitle}</div>
                  <div style={{ fontSize: '0.86rem', color: 'var(--ink-muted)' }}>{t.uploadHint}</div>
                </div>
              )}

              {ocrLoading && (
                <div style={{ textAlign: 'center', padding: '44px 20px' }}>
                  <span className="spinner spinner-dark" style={{ width: 32, height: 32, borderWidth: 3 }} />
                  <p style={{ marginTop: 14, fontWeight: 600, color: 'var(--brand-ink)' }}>{t.extractingOcr}</p>
                </div>
              )}

              {ocrDone && (
                <div>
                  <div style={{ marginBottom: 10 }}>
                    <h3 style={{ margin: '0 0 4px', fontSize: '1.08rem' }}>{t.ocrReviewTitle}</h3>
                    <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--ink-muted)' }}>{t.ocrReviewSubtitle}</p>
                  </div>

                  {ocrWarning && (
                    <div className="alert alert-warning" style={{ marginTop: 10 }}>
                      <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
                      <span>{ocrWarning}</span>
                    </div>
                  )}

                  <div className="ocr-review-grid">
                    <div className="preview-box">
                      <div className="field-label">{t.ocrOriginalImage}</div>
                      {imagePreviewUrl && <img src={imagePreviewUrl} alt="Uploaded screenshot preview" />}
                      <button
                        className="btn btn-secondary"
                        style={{ marginTop: 12, width: '100%' }}
                        onClick={() => {
                          setOcrDone(false);
                          setOcrText('');
                          setOcrPhones('');
                          setOcrEmails('');
                          setOcrSenders('');
                          setOcrWarning('');
                          if (fileInputRef.current) fileInputRef.current.value = '';
                        }}
                      >
                        <Upload size={16} />
                        {t.replaceImageBtn}
                      </button>
                    </div>

                    <div>
                      <div className="field-group">
                        <label className="field-label" htmlFor="ocr-extracted-text">{t.ocrExtractedLabel}</label>
                        <textarea
                          id="ocr-extracted-text"
                          className="unified-textarea"
                          style={{ minHeight: 140 }}
                          value={ocrText}
                          onChange={(e) => setOcrText(e.target.value)}
                        />
                      </div>
                      <div className="field-group">
                        <label className="field-label" htmlFor="ocr-phones-input">{t.ocrPhonesLabel}</label>
                        <input
                          id="ocr-phones-input"
                          className="field-input mono"
                          value={ocrPhones}
                          onChange={(e) => setOcrPhones(e.target.value)}
                          placeholder="+91..."
                        />
                      </div>
                      <div className="field-group">
                        <label className="field-label" htmlFor="ocr-emails-input">{t.ocrEmailsLabel}</label>
                        <input
                          id="ocr-emails-input"
                          className="field-input mono"
                          value={ocrEmails}
                          onChange={(e) => setOcrEmails(e.target.value)}
                          placeholder="sender@domain.com"
                        />
                      </div>
                      <div className="field-group">
                        <label className="field-label" htmlFor="ocr-senders-input">{t.ocrSendersLabel}</label>
                        <input
                          id="ocr-senders-input"
                          className="field-input"
                          value={ocrSenders}
                          onChange={(e) => setOcrSenders(e.target.value)}
                          placeholder="e.g., Bank Alert"
                        />
                      </div>

                      <button
                        id="ocr-analyse-btn"
                        className="btn btn-primary btn-lg"
                        onClick={handleOcrAnalyse}
                        disabled={isAnalyzing}
                        style={{ marginTop: 6 }}
                      >
                        {isAnalyzing ? <span className="spinner" /> : <SearchCheck size={19} />}
                        {isAnalyzing ? t.analysing : t.analyseExtractedBtn}
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* C. VOICE INPUT */}
          {mode === 'voice' && (
            <div>
              <div className="voice-box">
                <button
                  id="voice-mic-btn"
                  className={`mic-btn ${isListening ? 'listening' : ''}`}
                  onClick={toggleVoice}
                  aria-label={isListening ? t.voiceStop : t.voiceStart}
                >
                  {isListening ? <MicOff size={32} /> : <Mic size={32} />}
                </button>
                <div style={{ fontWeight: 700, marginBottom: 4 }}>
                  {isListening ? t.voiceStop : t.voiceStart}
                </div>
                <div style={{ fontSize: '0.88rem', color: 'var(--ink-muted)', marginBottom: 16 }}>
                  {isListening ? t.voiceListening : t.voiceIdle}
                </div>

                <div>
                  <input
                    ref={audioInputRef}
                    id="voice-audio-input"
                    type="file"
                    accept="audio/*,.wav,.mp3,.m4a,.ogg,.webm,.flac"
                    style={{ display: 'none' }}
                    onChange={(e) => handleAudioUpload(e.target.files?.[0])}
                  />
                  <button
                    className="btn btn-secondary"
                    onClick={() => audioInputRef.current?.click()}
                    disabled={voiceUploading}
                  >
                    {voiceUploading ? <span className="spinner spinner-dark" /> : <Upload size={16} />}
                    {voiceUploading ? t.voiceTranscribing : t.voiceUploadAlt}
                  </button>
                </div>
              </div>

              {voiceNotice && (
                <div className="alert alert-info" style={{ marginBottom: 16 }}>
                  <span>{voiceNotice}</span>
                </div>
              )}

              <div className="field-group">
                <label className="field-label" htmlFor="voice-transcript-input">{t.voiceEditLabel}</label>
                <textarea
                  id="voice-transcript-input"
                  className="unified-textarea"
                  style={{ minHeight: 130 }}
                  value={voiceText}
                  onChange={(e) => setVoiceText(e.target.value)}
                  placeholder={t.pastePlaceholder}
                />
              </div>

              <div className="input-actions">
                <button
                  id="voice-analyse-btn"
                  className="btn btn-primary btn-lg"
                  onClick={handleVoiceAnalyse}
                  disabled={isAnalyzing}
                >
                  {isAnalyzing ? <span className="spinner" /> : <SearchCheck size={19} />}
                  {isAnalyzing ? t.analysing : t.analyseBtn}
                </button>
                <button
                  className="btn btn-secondary"
                  onClick={() => { setVoiceText(''); setVoiceNotice(''); }}
                  disabled={!voiceText}
                >
                  <Trash2 size={16} />
                  {t.clearBtn}
                </button>
              </div>
            </div>
          )}

          {error && (
            <div className="alert alert-error" role="alert">
              <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
