const API_BASE = '/api';

async function parseResponse(res) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || data.error || `Request failed (${res.status})`);
  }
  return data;
}

export async function analyzeContent({
  text,
  language = 'en',
  inputSource = 'text',
  extraPhones = [],
  extraEmails = [],
  extraSenderNames = [],
}) {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text,
      language,
      input_source: inputSource,
      extra_phones: extraPhones,
      extra_emails: extraEmails,
      extra_sender_names: extraSenderNames,
    }),
  });
  return parseResponse(res);
}

export async function runImageOcr(file, language = 'en') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('language', language);
  const res = await fetch(`${API_BASE}/ocr`, {
    method: 'POST',
    body: formData,
  });
  return parseResponse(res);
}

export async function transcribeAudioFile(file, language = 'en') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('language', language);
  const res = await fetch(`${API_BASE}/transcribe`, {
    method: 'POST',
    body: formData,
  });
  return parseResponse(res);
}

export async function getHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return parseResponse(res);
}
