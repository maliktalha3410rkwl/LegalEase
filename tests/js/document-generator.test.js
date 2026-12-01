// Unit tests for the client-side document generator.
// Run with: node --test tests/js/
const { test, describe } = require('node:test');
const assert = require('node:assert/strict');
const docs = require('../../app/static/js/document-generator.js');

describe('clampText', () => {
  test('removes tags, control characters and trims', () => {
    assert.equal(docs.clampText('  <i>Hi</i>\u0007  '), 'Hi');
  });

  test('handles null and undefined', () => {
    assert.equal(docs.clampText(null), '');
    assert.equal(docs.clampText(undefined), '');
  });

  test('caps length', () => {
    assert.equal(docs.clampText('x'.repeat(50), 10).length, 10);
  });
});

describe('sanitizeDocument', () => {
  test('provides a default title and template for empty input', () => {
    const d = docs.sanitizeDocument({});
    assert.equal(d.title, 'Untitled Document');
    assert.equal(d.template, 'report');
    assert.deepEqual(d.sections, []);
  });

  test('neutralises script tags inside titles and bodies', () => {
    const d = docs.sanitizeDocument({
      title: '<script>steal()</script>Report',
      sections: [{ heading: '<img src=x onerror=1>H', body: '<b>body</b>' }]
    });
    assert.ok(!d.title.includes('<script'));
    assert.ok(!d.sections[0].heading.includes('<img'));
    assert.equal(d.sections[0].body, 'body');
  });

  test('pads table rows and clips extra cells to header width', () => {
    const d = docs.sanitizeDocument({
      sections: [{ heading: 'T', table: { headers: ['a', 'b'], rows: [['1', '2', '3'], ['only']] } }]
    });
    assert.deepEqual(d.sections[0].table.rows, [['1', '2'], ['only', '']]);
  });

  test('drops tables without headers', () => {
    const d = docs.sanitizeDocument({ sections: [{ heading: 'T', table: { headers: [], rows: [['x']] } }] });
    assert.equal(d.sections[0].table, null);
  });

  test('drops sections that have no content at all', () => {
    const d = docs.sanitizeDocument({ sections: [{ heading: '', body: '' }, { heading: 'Keep' }] });
    assert.deepEqual(d.sections.map(s => s.heading), ['Keep']);
  });

  test('caps the number of sections', () => {
    const many = { sections: Array.from({ length: 200 }, (_, i) => ({ heading: 'h' + i })) };
    assert.equal(docs.sanitizeDocument(many).sections.length, docs.LIMITS.sections);
  });

  test('ignores non-object metadata', () => {
    assert.deepEqual(docs.sanitizeDocument({ metadata: 'nope' }).metadata, {});
  });
});

describe('buildDocument', () => {
  test('splits prose and bullet points into sections for the report template', () => {
    const d = docs.buildDocument({
      title: 'Tenancy',
      content: 'Intro paragraph.\n- first point\n- second point\n\nClosing words.',
      template: 'report'
    });
    assert.equal(d.title, 'Tenancy');
    assert.equal(d.template, 'report');
    assert.equal(d.sections[0].heading, 'Summary');
    assert.match(d.sections[0].body, /Intro paragraph\./);
    assert.deepEqual(d.sections[1].bullets, ['first point', 'second point']);
  });

  test('uses the summary template headings', () => {
    const d = docs.buildDocument({ content: '1. one\n2. two', template: 'summary' });
    assert.equal(d.template, 'summary');
    assert.equal(d.sections[0].heading, 'Overview');
    assert.equal(d.sections[1].heading, 'Key Points');
  });

  test('falls back to the report template for an unknown template name', () => {
    assert.equal(docs.buildDocument({ content: 'x', template: 'nonsense' }).template, 'report');
  });

  test('sanitizes injected markup coming from assistant output', () => {
    const d = docs.buildDocument({ content: '<img src=x onerror=alert(1)>Safe text' });
    assert.ok(!JSON.stringify(d).includes('<img'));
  });
});

describe('shouldOfferDocument', () => {
  test('does not offer for short conversational replies', () => {
    assert.equal(docs.shouldOfferDocument('Sure, happy to help.'), false);
  });

  test('offers for long replies', () => {
    assert.equal(docs.shouldOfferDocument('x'.repeat(950)), true);
  });

  test('offers for structured replies with several bullets', () => {
    const text = 'Intro sentence that is long enough to pass the minimum length threshold for this check here.\n- a\n- b\n- c';
    assert.equal(docs.shouldOfferDocument(text.padEnd(450, ' ')), true);
  });

  test('handles empty input', () => {
    assert.equal(docs.shouldOfferDocument(''), false);
    assert.equal(docs.shouldOfferDocument(null), false);
  });
});

describe('safeFileName', () => {
  test('keeps letters, numbers, spaces and dashes, replacing spaces with underscores', () => {
    assert.equal(docs.safeFileName('My Report - 2026'), 'My_Report_-_2026');
  });

  test('strips path separators and dots to prevent traversal', () => {
    assert.equal(docs.safeFileName('../../etc/passwd'), 'etcpasswd');
  });

  test('falls back to a default when nothing remains', () => {
    assert.equal(docs.safeFileName('///'), 'Document');
  });

  test('keeps Urdu letters in the filename', () => {
    assert.match(docs.safeFileName('قانونی مسودہ'), /\S/);
  });

  test('caps the length at 80 characters', () => {
    assert.ok(docs.safeFileName('a'.repeat(300)).length <= 80);
  });
});

describe('exportDocument', () => {
  test('rejects when fetch is unavailable', async () => {
    await assert.rejects(docs.exportDocument({ title: 'x' }, 'pdf', { fetchImpl: null, download: false }), /not supported|fetch/i);
  });

  test('posts sanitized document to the format-specific endpoint', async () => {
    let captured;
    const fetchImpl = (url, init) => {
      captured = { url, init };
      return Promise.resolve({ ok: true, blob: () => Promise.resolve({ size: 3 }) });
    };
    const res = await docs.exportDocument({ title: '<b>T</b>' }, 'docx', { fetchImpl, csrfToken: 'c', language: 'ur', download: false });
    assert.equal(captured.url, '/documents/api/export/docx');
    assert.equal(captured.init.headers['X-CSRFToken'], 'c');
    const body = JSON.parse(captured.init.body);
    assert.equal(body.document.title, 'T');
    assert.equal(body.language, 'ur');
    assert.equal(res.filename, 'T.docx');
  });

  test('defaults to pdf for an unsupported format', async () => {
    let url;
    const fetchImpl = (u) => { url = u; return Promise.resolve({ ok: true, blob: () => Promise.resolve({}) }); };
    await docs.exportDocument({ title: 'x' }, 'exe', { fetchImpl, download: false });
    assert.equal(url, '/documents/api/export/pdf');
  });

  test('rejects with the server error message on failure', async () => {
    const fetchImpl = () => Promise.resolve({ ok: false, json: () => Promise.resolve({ error: 'Too big' }) });
    await assert.rejects(docs.exportDocument({ title: 'x' }, 'pdf', { fetchImpl, download: false }), /Too big/);
  });
});

describe('Markdown handling (assistant replies)', () => {
  const REPLY = [
    '**Direct answer:**',
    'I can help with the agreement.',
    '',
    '| Section | Detail |',
    '|---|---|',
    '| **Parties** | Names and CNIC |',
    '',
    '**Next steps for you**',
    '1. **Tell me the type** (rental, sale).',
    '2. Provide the details.',
  ].join('\n');

  test('inlineToPlain removes bold markers and backslash escapes', () => {
    assert.equal(docs.inlineToPlain('**Bold** and \\_under\\_ score'), 'Bold and _under_ score');
  });

  test('inlineToPlain keeps underscores inside words', () => {
    assert.equal(docs.inlineToPlain('snake_case_name'), 'snake_case_name');
  });

  test('parseMarkdownBlocks finds headings, tables and bullets', () => {
    const types = docs.parseMarkdownBlocks(REPLY).map(b => b.type);
    assert.ok(types.includes('table'));
    assert.ok(types.includes('bullet'));
    assert.equal(types.filter(t => t === 'heading').length, 2);
  });

  test('a Markdown table becomes a real table, not pipe text', () => {
    const d = docs.buildDocument({ content: REPLY });
    const withTable = d.sections.find(s => s.table);
    assert.deepEqual(withTable.table.headers, ['Section', 'Detail']);
    assert.deepEqual(withTable.table.rows, [['Parties', 'Names and CNIC']]);
  });

  test('exported text contains no Markdown markers', () => {
    const d = docs.buildDocument({ content: REPLY });
    const json = JSON.stringify(d);
    assert.ok(!json.includes('**'), 'no bold markers');
    assert.ok(!json.includes('|---'), 'no table separator');
    assert.ok(!json.includes('\\_'), 'no escape backslashes');
  });

  test('bold-only lines become headings with the bold text', () => {
    const d = docs.buildDocument({ content: '**Direct answer:**\nText here.' });
    assert.equal(d.sections[0].heading, 'Direct answer:');
    assert.equal(d.sections[0].body, 'Text here.');
  });

  test('markdownToSafeHtml renders bold, bullets and tables as HTML', () => {
    const html = docs.markdownToSafeHtml(REPLY);
    assert.ok(html.includes('<strong>Direct answer:</strong>') || html.includes('<strong>Direct answer:'));
    assert.ok(html.includes('<ul class="md-list">'));
    assert.ok(html.includes('<table class="md-table">'));
    assert.ok(!html.includes('**'));
  });

  test('markdownToSafeHtml escapes injected HTML', () => {
    const html = docs.markdownToSafeHtml('<img src=x onerror=alert(1)> **ok**');
    assert.ok(html.includes('&lt;img'));
    assert.ok(!html.includes('<img'));
  });

  test('markdownToSafeHtml handles headings', () => {
    assert.ok(docs.markdownToSafeHtml('## Title').includes('md-heading'));
  });
});
