// Unit tests for the DOM-free voice assistant logic.
// Run with: node --test tests/js/
const { test, describe } = require('node:test');
const assert = require('node:assert/strict');
const core = require('../../app/static/js/voice-core.js');

describe('sendToAssistant', () => {
  test('rejects empty and whitespace-only messages without calling fetch', async () => {
    let called = false;
    const fetchImpl = () => { called = true; return Promise.resolve(); };
    const r = await core.sendToAssistant('   ', { endpoint: '/x', fetchImpl });
    assert.equal(r.success, false);
    assert.equal(called, false);
  });

  test('rejects messages over the length cap', async () => {
    const r = await core.sendToAssistant('a'.repeat(core.MAX_MESSAGE_CHARS + 1), { endpoint: '/x', fetchImpl: () => Promise.resolve() });
    assert.equal(r.success, false);
    assert.match(r.error, /too long/i);
  });

  test('uses the offline mock when no endpoint is configured', async () => {
    const r = await core.sendToAssistant('hello', {});
    assert.equal(r.success, true);
    assert.equal(r.mock, true);
    assert.ok(r.reply.length > 0);
  });

  test('uses the mock when useMock is set, even with an endpoint', async () => {
    let called = false;
    const r = await core.sendToAssistant('hello', { endpoint: '/x', useMock: true, fetchImpl: () => { called = true; } });
    assert.equal(called, false);
    assert.equal(r.mock, true);
  });

  test('posts JSON with CSRF header and returns the reply on success', async () => {
    let captured;
    const fetchImpl = (url, init) => {
      captured = { url, init };
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ success: true, reply: 'Answer', conversation_id: 7 }) });
    };
    const r = await core.sendToAssistant('Question?', { endpoint: '/chatbot/message', csrfToken: 'tok', language: 'ur', conversationId: 3, fetchImpl });
    assert.equal(captured.url, '/chatbot/message');
    assert.equal(captured.init.method, 'POST');
    assert.equal(captured.init.headers['X-CSRFToken'], 'tok');
    assert.equal(captured.init.headers['Content-Type'], 'application/json');
    const body = JSON.parse(captured.init.body);
    assert.deepEqual(body, { message: 'Question?', language: 'ur', conversation_id: 3 });
    assert.deepEqual(r, { success: true, reply: 'Answer', conversation_id: 7 });
  });

  test('surfaces a server error message', async () => {
    const fetchImpl = () => Promise.resolve({ ok: false, json: () => Promise.resolve({ success: false, error: 'Quota exceeded' }) });
    const r = await core.sendToAssistant('Q', { endpoint: '/x', fetchImpl });
    assert.equal(r.success, false);
    assert.equal(r.error, 'Quota exceeded');
  });

  test('falls back to a generic error when the body is not JSON', async () => {
    const fetchImpl = () => Promise.resolve({ ok: false, json: () => Promise.reject(new Error('bad json')) });
    const r = await core.sendToAssistant('Q', { endpoint: '/x', fetchImpl });
    assert.equal(r.success, false);
    assert.ok(r.error.length > 0);
  });

  test('returns a network error (not a throw) when fetch rejects', async () => {
    const fetchImpl = () => Promise.reject(new Error('offline'));
    const r = await core.sendToAssistant('Q', { endpoint: '/x', fetchImpl });
    assert.equal(r.success, false);
    assert.match(r.error, /network/i);
  });

  test('coerces a missing reply field to an empty string', async () => {
    const fetchImpl = () => Promise.resolve({ ok: true, json: () => Promise.resolve({ success: true }) });
    const r = await core.sendToAssistant('Q', { endpoint: '/x', fetchImpl });
    assert.equal(r.reply, '');
  });
});

describe('createHistory', () => {
  test('stores entries in order with incrementing ids and roles', () => {
    const h = core.createHistory(10);
    h.add('user', 'hi');
    h.add('assistant', 'hello');
    const all = h.all();
    assert.deepEqual(all.map(e => [e.id, e.role, e.text]), [[1, 'user', 'hi'], [2, 'assistant', 'hello']]);
  });

  test('normalises unknown roles to user', () => {
    const h = core.createHistory(10);
    assert.equal(h.add('system', 'x').role, 'user');
  });

  test('evicts the oldest entries beyond the limit', () => {
    const h = core.createHistory(3);
    ['a', 'b', 'c', 'd', 'e'].forEach(t => h.add('user', t));
    assert.equal(h.size(), 3);
    assert.deepEqual(h.all().map(e => e.text), ['c', 'd', 'e']);
  });

  test('clear empties the history', () => {
    const h = core.createHistory();
    h.add('user', 'x');
    h.clear();
    assert.equal(h.size(), 0);
  });

  test('all() returns a copy, so callers cannot mutate internal state', () => {
    const h = core.createHistory();
    h.add('user', 'x');
    h.all().pop();
    assert.equal(h.size(), 1);
  });
});

describe('sanitizeForSpeech', () => {
  test('strips HTML tags', () => {
    assert.equal(core.sanitizeForSpeech('<b>Bold</b> text'), 'Bold text');
  });

  test('keeps link text and drops the URL', () => {
    assert.equal(core.sanitizeForSpeech('See [the Act](https://x.pk/act) for detail'), 'See the Act for detail');
  });

  test('removes bare URLs and markdown emphasis characters', () => {
    assert.equal(core.sanitizeForSpeech('**Note**: visit https://pakistancode.gov.pk now'), 'Note: visit now');
  });

  test('collapses whitespace and returns empty for nullish input', () => {
    assert.equal(core.sanitizeForSpeech('a \n\n  b'), 'a b');
    assert.equal(core.sanitizeForSpeech(null), '');
  });
});

describe('resolveSpeechSupport', () => {
  test('detects standard SpeechRecognition', () => {
    class R {}
    const s = core.resolveSpeechSupport({ SpeechRecognition: R, speechSynthesis: {} });
    assert.equal(s.recognition, true);
    assert.equal(s.RecognitionCtor, R);
    assert.equal(s.synthesis, true);
  });

  test('falls back to webkitSpeechRecognition', () => {
    class W {}
    const s = core.resolveSpeechSupport({ webkitSpeechRecognition: W });
    assert.equal(s.recognition, true);
    assert.equal(s.RecognitionCtor, W);
  });

  test('reports no support in browsers without the API (e.g. Firefox)', () => {
    const s = core.resolveSpeechSupport({});
    assert.equal(s.recognition, false);
    assert.equal(s.synthesis, false);
    assert.equal(s.RecognitionCtor, null);
  });
});

describe('describeSpeechError', () => {
  test('explains permission denial clearly in English', () => {
    assert.match(core.describeSpeechError('not-allowed', 'en'), /permission/i);
  });

  test('returns empty string for aborted (not user-facing)', () => {
    assert.equal(core.describeSpeechError('aborted', 'en'), '');
  });

  test('returns a generic message for unknown codes', () => {
    assert.ok(core.describeSpeechError('something-new', 'en').length > 0);
  });

  test('returns Urdu text when language is ur', () => {
    const msg = core.describeSpeechError('no-speech', 'ur');
    assert.match(msg, /[\u0600-\u06FF]/);
  });
});
