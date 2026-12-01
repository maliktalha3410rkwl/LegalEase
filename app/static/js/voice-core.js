/* ==========================================================================
   LegalEase PK - Voice assistant core logic (DOM-free, unit-testable)
   - sendToAssistant(): the single adapter the UI uses. Swap the backend here.
   - createMockReply(): offline fallback so the UI can be exercised without a
     model or network.
   - createHistory(): bounded chat history store.
   - sanitizeForSpeech(): strips markup/links before text-to-speech.
   - resolveSpeechSupport(): feature detection, no side effects.
   ========================================================================== */
(function (root, factory) {
    'use strict';
    var api = factory();
    if (typeof module === 'object' && module.exports) module.exports = api;
    root.LEVoiceCore = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
    'use strict';

    var MAX_HISTORY = 50;
    var MAX_MESSAGE_CHARS = 4000;

    /**
     * ADAPTER: send a user message to the assistant backend.
     *
     * Plug the real model in here. The default implementation posts to the
     * existing Flask endpoint `/chatbot/message` (Groq/Gemini on the server, so
     * no API keys ever reach the browser). To use a different model, change the
     * `endpoint` or replace the body; keep the return shape:
     *   { success: boolean, reply: string, error?: string, conversation_id?: number }
     *
     * @param {string} message
     * @param {object} opts  { endpoint, csrfToken, language, conversationId, fetchImpl, useMock }
     * @returns {Promise<{success:boolean, reply?:string, error?:string, conversation_id?:number, mock?:boolean}>}
     */
    function sendToAssistant(message, opts) {
        var o = opts || {};
        var text = typeof message === 'string' ? message.trim() : '';
        if (!text) return Promise.resolve({ success: false, error: 'Message is empty.' });
        if (text.length > MAX_MESSAGE_CHARS) {
            return Promise.resolve({ success: false, error: 'Message is too long.' });
        }
        if (o.useMock || !o.endpoint) {
            return Promise.resolve(createMockReply(text, o.language));
        }
        var doFetch = o.fetchImpl || (typeof fetch === 'function' ? fetch : null);
        if (!doFetch) return Promise.resolve(createMockReply(text, o.language));

        var headers = { 'Content-Type': 'application/json' };
        if (o.csrfToken) headers['X-CSRFToken'] = o.csrfToken;

        return doFetch(o.endpoint, {
            method: 'POST',
            headers: headers,
            credentials: 'same-origin',
            body: JSON.stringify({
                message: text,
                language: o.language || 'en',
                conversation_id: o.conversationId || null
            })
        }).then(function (res) {
            return res.json().catch(function () { return {}; }).then(function (data) {
                if (res.ok && data && data.success) {
                    return {
                        success: true,
                        reply: String(data.reply || ''),
                        conversation_id: data.conversation_id || null
                    };
                }
                return { success: false, error: (data && data.error) || 'I am taking a short break. Please try again in a moment.' };
            });
        }).catch(function () {
            return { success: false, error: 'Network issue: the connection dropped. Check your internet and I will try again with you.' };
        });
    }

    /**
     * Offline mock. Clearly labelled so it is never mistaken for real legal advice.
     */
    function createMockReply(message, language) {
        var isUrdu = language === 'ur';
        var reply = isUrdu
            ? 'یہ ایک نمونہ جواب ہے (آف لائن موڈ)۔ حقیقی جواب کے لیے سرور سے منسلک ہوں۔ اپنے سوال کی تصدیق کے لیے سند یافتہ وکیل سے رجوع کریں۔'
            : 'This is a sample reply (offline mode). Connect the assistant backend for a real answer. Please verify any legal question with an enrolled advocate.';
        return { success: true, reply: reply, mock: true };
    }

    /** Bounded chat history. Entries: {id, role: 'user'|'assistant', text, ts} */
    function createHistory(limit) {
        var max = limit || MAX_HISTORY;
        var items = [];
        var nextId = 1;
        return {
            add: function (role, text) {
                var entry = { id: nextId++, role: role === 'assistant' ? 'assistant' : 'user', text: String(text || ''), ts: Date.now() };
                items.push(entry);
                if (items.length > max) items.splice(0, items.length - max);
                return entry;
            },
            all: function () { return items.slice(); },
            clear: function () { items = []; },
            size: function () { return items.length; }
        };
    }

    /**
     * Strip markup and link syntax so speech is clean and nothing is read as code.
     */
    function sanitizeForSpeech(text) {
        return String(text || '')
            .replace(/<[^>]*>/g, ' ')
            .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
            .replace(/https?:\/\/\S+/g, '')
            .replace(/[*_#`~>]+/g, '')
            .replace(/\s+/g, ' ')
            .trim();
    }

    /**
     * Feature detection. Accepts an injected `win` so it can be tested.
     */
    function resolveSpeechSupport(win) {
        var w = win || (typeof window !== 'undefined' ? window : {});
        var Rec = w.SpeechRecognition || w.webkitSpeechRecognition || null;
        var synth = w.speechSynthesis || null;
        return {
            recognition: !!Rec,
            synthesis: !!synth,
            RecognitionCtor: Rec
        };
    }

    /** Map a getUserMedia / SpeechRecognition error code to a friendly message. */
    function describeSpeechError(code, language) {
        var isUrdu = language === 'ur';
        var table = {
            'not-allowed': isUrdu ? 'مائیک کی اجازت نہیں دی گئی۔ براؤزر کی ترتیبات میں اجازت دیں۔' : 'I need microphone permission to hear you. Allow it in your browser settings, or type your question.',
            'service-not-allowed': isUrdu ? 'مائیک کی اجازت نہیں دی گئی۔' : 'Speech service is not allowed. Check browser permissions.',
            'no-speech': isUrdu ? 'کوئی آواز سنائی نہیں دی۔ دوبارہ کوشش کریں۔' : 'I did not catch that. Try again, a little closer to the mic.',
            'audio-capture': isUrdu ? 'مائیک نہیں ملا۔ ڈیوائس چیک کریں۔' : 'No microphone was found. Check your device.',
            'network': isUrdu ? 'تقریر کی سروس سے رابطہ نہیں ہو سکا۔' : 'The speech service could not be reached. Check your connection.',
            'aborted': ''
        };
        if (Object.prototype.hasOwnProperty.call(table, code)) return table[code];
        return isUrdu ? 'آواز کی شناخت میں خرابی ہوئی۔' : 'Something went wrong while listening. Please try again.';
    }

    return {
        sendToAssistant: sendToAssistant,
        createMockReply: createMockReply,
        createHistory: createHistory,
        sanitizeForSpeech: sanitizeForSpeech,
        resolveSpeechSupport: resolveSpeechSupport,
        describeSpeechError: describeSpeechError,
        MAX_MESSAGE_CHARS: MAX_MESSAGE_CHARS
    };
});
