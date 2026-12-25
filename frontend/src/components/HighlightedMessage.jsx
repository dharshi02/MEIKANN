export default function HighlightedMessage({ text = '', phrases = [], noPhrasesText }) {
  if (!text) return null;

  // Build segments from exact start/end positions that literally exist in text
  const valid = [...phrases]
    .filter((p) => typeof p.start === 'number' && typeof p.end === 'number' && p.start >= 0 && p.end <= text.length && p.end > p.start)
    .sort((a, b) => a.start - b.start);

  const segments = [];
  let cursor = 0;
  for (const item of valid) {
    if (item.start < cursor) continue;
    if (item.start > cursor) {
      segments.push({ type: 'text', value: text.slice(cursor, item.start) });
    }
    segments.push({
      type: 'mark',
      value: text.slice(item.start, item.end),
      explanation: item.explanation,
    });
    cursor = item.end;
  }
  if (cursor < text.length) {
    segments.push({ type: 'text', value: text.slice(cursor) });
  }

  return (
    <div>
      <div className="message-surface">
        {segments.map((seg, i) =>
          seg.type === 'mark' ? (
            <mark key={i} className="hl-mark" title={seg.explanation}>
              {seg.value}
            </mark>
          ) : (
            <span key={i}>{seg.value}</span>
          )
        )}
      </div>

      {valid.length > 0 ? (
        <div className="phrase-cards">
          {valid.map((item, idx) => (
            <div className="phrase-card" key={`${item.phrase}-${idx}`}>
              <strong>&ldquo;{item.phrase}&rdquo;</strong>
              <p>{item.explanation}</p>
            </div>
          ))}
        </div>
      ) : (
        <p style={{ margin: '12px 0 0', fontSize: '0.9rem', color: 'var(--ink-muted)' }}>
          {noPhrasesText}
        </p>
      )}
    </div>
  );
}
