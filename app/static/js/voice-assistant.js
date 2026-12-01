/* ==========================================================================
   LegalEase PK - Voice Assistant UI controller
   Speech input : Web Speech API (SpeechRecognition / webkitSpeechRecognition)
   Speech output: speechSynthesis
   Logic lives in voice-core.js; this file only wires it to the DOM.
   All AI/user text is inserted via textContent (never innerHTML).
   ========================================================================== */
(function () {
    'use strict';

    var core = window.LEVoiceCore;
    var panel = document.getElementById('va-panel');
    if (!panel) return;
    if (!core) {
        // Fail visibly rather than leaving a FAB that does nothing.
        var fab = document.getElementById('va-fab');
        if (fab) { fab.disabled = true; fab.title = 'Voice assistant failed to load'; }
        console.error('LegalEase: voice-core.js did not load; voice assistant disabled.');
        return;
    }

    var el = {
        fab: document.getElementById('va-fab'),
        close: document.getElementById('va-close'),
        status: document.getElementById('va-status'),
        unsupported: document.getElementById('va-unsupported'),
        settingsToggle: document.getElementById('va-settings-toggle'),
        settings: document.getElementById('va-settings'),
        voice: document.getElementById('va-voice'),
        rate: document.getElementById('va-rate'),
        rateOut: document.getElementById('va-rate-out'),
        continuous: document.getElementById('va-continuous'),
        mute: document.getElementById('va-mute'),
        autoPreview: document.getElementById('va-auto-preview'),
        transcript: document.getElementById('va-transcript'),
        empty: document.getElementById('va-empty'),
        live: document.getElementById('va-live'),
        interim: document.getElementById('va-interim'),
        form: document.getElementById('va-form'),
        text: document.getElementById('va-text'),
        mic: document.getElementById('va-mic'),
        stopSpeech: document.getElementById('va-stop-speech')
    };

    var lang = panel.getAttribute('data-lang') || 'en';
    var csrf = panel.getAttribute('data-csrf') || '';
    var endpoint = panel.getAttribute('data-endpoint') || '';
    var useMock = /[?&]voice_mock=1/.test(window.location.search);

    var support = core.resolveSpeechSupport(window);
    var history = core.createHistory(50);
    var recognition = null;
    var listening = false;
    var pendingFinal = '';
    var sending = false;
    var sendStartedAt = 0;
    var MIN_SEND_MS = 250; // avoid flicker when the mock responds instantly

    var STRINGS = {
        en: {
            ready: 'Ready', listening: 'Listening…', thinking: 'Thinking…', speaking: 'Speaking…',
            hearing: 'Hearing you…', micOn: 'Stop listening', micOff: 'Hold or click to speak',
            unsupported: 'Voice input is not available in this browser. Chrome, Edge or Safari work best. You can still type your question here.',
            ttsUnsupported: 'Spoken replies are not available in this browser.',
            error: 'Sorry, something went wrong on my side. Please try again.',
            you: 'You', assistant: 'LegalEase', sample: 'Sample reply'
        },
        ur: {
            ready: 'تیار', listening: 'سن رہا ہوں…', thinking: 'سوچ رہا ہوں…', speaking: 'بول رہا ہوں…',
            hearing: 'سن رہا ہوں…', micOn: 'سننا بند کریں', micOff: 'بولنے کے لیے دبائیں',
            unsupported: 'اس براؤزر میں آواز سے ان پٹ دستیاب نہیں۔ Chrome، Edge یا Safari استعمال کریں۔ آپ اب بھی ٹائپ کر سکتے ہیں۔',
            ttsUnsupported: 'اس براؤزر میں آواز سے جواب دستیاب نہیں۔',
            error: 'کچھ غلط ہو گیا۔ دوبارہ کوشش کریں۔',
            you: 'آپ', assistant: 'لیگل ایز', sample: 'نمونہ جواب'
        }
    };
    var T = STRINGS[lang] || STRINGS.en;

    /* ---------- Status & accessibility ---------- */
    function setStatus(text) { el.status.textContent = text; }

    function setListeningUI(on) {
        listening = on;
        el.mic.setAttribute('aria-pressed', on ? 'true' : 'false');
        el.mic.setAttribute('aria-label', on ? T.micOn : T.micOff);
        el.mic.classList.toggle('is-listening', on);
        el.live.hidden = !on;
        el.fab.classList.toggle('is-listening', on);
        if (on) setStatus(T.listening);
    }

    /* ---------- Transcript rendering (textContent only) ---------- */
    function renderMessage(role, text, opts) {
        if (el.empty) el.empty.hidden = true;
        var row = document.createElement('div');
        row.className = 'va-msg va-msg-' + (role === 'user' ? 'user' : 'bot') + (opts && opts.error ? ' va-msg-error' : '');

        var who = document.createElement('div');
        who.className = 'va-msg-who';
        who.textContent = role === 'user' ? T.you : T.assistant;

        var body = document.createElement('div');
        body.className = 'va-msg-body';
        if (role === 'assistant' && window.LEDocs) {
            body.innerHTML = window.LEDocs.markdownToSafeHtml(text); // escaped, safe Markdown
        } else {
            body.textContent = text;
        }

        row.appendChild(who);
        row.appendChild(body);

        if (role === 'assistant' && !(opts && opts.error)) {
            var speakBtn = document.createElement('button');
            speakBtn.type = 'button';
            speakBtn.className = 'va-replay';
            speakBtn.setAttribute('aria-label', 'Read this reply aloud');
            speakBtn.innerHTML = '<i class="bi bi-volume-up" aria-hidden="true"></i>';
            speakBtn.addEventListener('click', function () { speak(text); });
            row.appendChild(speakBtn);
        }

        el.transcript.appendChild(row);
        el.transcript.scrollTop = el.transcript.scrollHeight;
        return row;
    }

    /* ---------- Speech output ---------- */
    var voices = [];
    function loadVoices() {
        if (!support.synthesis) return;
        voices = window.speechSynthesis.getVoices() || [];
        el.voice.innerHTML = '';
        var auto = document.createElement('option');
        auto.value = ''; auto.textContent = 'Automatic';
        el.voice.appendChild(auto);
        voices.forEach(function (v, i) {
            var o = document.createElement('option');
            o.value = String(i);
            o.textContent = v.name + ' (' + v.lang + ')';
            el.voice.appendChild(o);
        });
    }

    function pickVoice() {
        var idx = el.voice.value;
        if (idx !== '' && voices[+idx]) return voices[+idx];
        var want = lang === 'ur' ? 'ur' : 'en';
        return voices.find(function (v) { return v.lang && v.lang.toLowerCase().indexOf(want) === 0; }) || null;
    }

    function speak(text) {
        if (!support.synthesis) return;
        if (el.mute.checked) return;
        var clean = core.sanitizeForSpeech(text);
        if (!clean) return;
        window.speechSynthesis.cancel();
        var u = new SpeechSynthesisUtterance(clean);
        var v = pickVoice();
        if (v) u.voice = v;
        u.lang = v ? v.lang : (lang === 'ur' ? 'ur-PK' : 'en-PK');
        u.rate = parseFloat(el.rate.value) || 1;
        u.onstart = function () { el.stopSpeech.hidden = false; setStatus(T.speaking); };
        u.onend = u.onerror = function () {
            el.stopSpeech.hidden = true;
            if (!sending && !listening) setStatus(T.ready);
        };
        window.speechSynthesis.speak(u);
    }

    function stopSpeaking() {
        if (support.synthesis) window.speechSynthesis.cancel();
        el.stopSpeech.hidden = true;
        if (!sending && !listening) setStatus(T.ready);
    }

    /* ---------- Speech input ---------- */
    function buildRecognition() {
        if (!support.RecognitionCtor) return null;
        var r = new support.RecognitionCtor();
        r.lang = lang === 'ur' ? 'ur-PK' : 'en-PK';
        r.interimResults = true;
        r.continuous = false;
        r.maxAlternatives = 1;

        r.onresult = function (ev) {
            var interim = '';
            for (var i = ev.resultIndex; i < ev.results.length; i++) {
                var res = ev.results[i];
                if (res.isFinal) pendingFinal += res[0].transcript;
                else interim += res[0].transcript;
            }
            el.interim.textContent = (pendingFinal + interim).trim();
        };

        r.onerror = function (ev) {
            setListeningUI(false);
            if (ev.error === 'aborted') return;
            if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed') {
                disableVoiceInput(core.describeSpeechError(ev.error, lang));
                return;
            }
            var msg = core.describeSpeechError(ev.error, lang);
            if (msg) window.LEUI && window.LEUI.showToast(msg, { type: 'warning' });
        };

        r.onend = function () {
            var was = listening;
            setListeningUI(false);
            var text = pendingFinal.trim();
            pendingFinal = '';
            el.interim.textContent = '';
            if (text) {
                submitMessage(text);
            } else if (was && el.continuous.checked && !sending) {
                // Nothing heard in continuous mode: restart quietly.
                startListening();
            }
        };
        return r;
    }

    function disableVoiceInput(reason) {
        el.mic.disabled = true;
        el.mic.setAttribute('aria-label', reason);
        el.mic.title = reason;
        el.unsupported.textContent = reason;
        el.unsupported.hidden = false;
        setStatus(reason);
    }

    function startListening() {
        if (!support.recognition || sending) return;
        if (!recognition) recognition = buildRecognition();
        if (!recognition) return;
        try {
            pendingFinal = '';
            recognition.start();
            setListeningUI(true);
        } catch (e) {
            // start() throws if already started; ignore.
        }
    }

    function stopListening() {
        if (recognition && listening) {
            try { recognition.stop(); } catch (e) { /* noop */ }
        }
    }

    /* ---------- Sending ---------- */
    function submitMessage(text) {
        var clean = String(text || '').trim();
        if (!clean || sending) return;
        history.add('user', clean);
        renderMessage('user', clean);
        if (docOffer) docOffer.hidden = true;
        el.text.value = '';
        sending = true;
        sendStartedAt = Date.now();
        setStatus(T.thinking);
        el.form.setAttribute('aria-busy', 'true');

        core.sendToAssistant(clean, {
            endpoint: endpoint,
            csrfToken: csrf,
            language: lang,
            useMock: useMock
        }).then(function (res) {
            var wait = Math.max(0, MIN_SEND_MS - (Date.now() - sendStartedAt));
            setTimeout(function () {
                sending = false;
                el.form.removeAttribute('aria-busy');
                if (res.success) {
                    history.add('assistant', res.reply);
                    renderMessage('assistant', res.reply);
                    lastReply = res.reply;
                    offerDocumentIfUseful(res.reply, clean);
                    speak(res.reply);
                    if (!support.synthesis || el.mute.checked) setStatus(T.ready);
                } else {
                    renderMessage('assistant', res.error || T.error, { error: true });
                    setStatus(T.ready);
                    window.LEUI && window.LEUI.showToast(res.error || T.error, { type: 'danger' });
                }
                if (el.continuous.checked && support.recognition && !listening && !el.mic.disabled) {
                    // Continuous mode: listen again after the reply is spoken.
                    setTimeout(function () { if (!sending && !window.speechSynthesis.speaking) startListening(); }, 400);
                }
            }, wait);
        });
    }

    /* ---------- Document offer ---------- */
    var lastReply = '';
    var docOffer = document.getElementById('va-doc-offer');
    var makeDocBtn = document.getElementById('va-make-doc');

    function offerDocumentIfUseful(reply, question) {
        var docs = window.LEDocs;
        var show = !!(docs && docs.shouldOfferDocument(reply));
        if (docOffer) docOffer.hidden = !show;
        if (show && makeDocBtn) {
            makeDocBtn.onclick = function () {
                if (!window.LEDocsUI) return;
                var built = docs.buildDocument({
                    title: (question || '').slice(0, 80) || 'Legal Summary',
                    content: reply,
                    template: 'report',
                    metadata: { Source: 'LegalEase Voice Assistant', Language: lang === 'ur' ? 'Urdu' : 'English' }
                });
                window.LEDocsUI.open(built, { language: lang, csrfToken: csrf });
            };
            // User setting: open the preview automatically instead of waiting for the button.
            if (show && el.autoPreview && el.autoPreview.checked) makeDocBtn.onclick();
        }
    }

    /* ---------- Panel open/close ---------- */
    function openPanel() {
        panel.hidden = false;
        el.fab.setAttribute('aria-expanded', 'true');
        el.text.focus();
    }
    function closePanel() {
        if (panel.hidden || panel.classList.contains('va-closing')) return;
        stopListening();
        stopSpeaking();
        el.fab.setAttribute('aria-expanded', 'false');
        el.fab.focus();
        panel.classList.add('va-closing');
        var finish = function () {
            panel.classList.remove('va-closing');
            panel.hidden = true;
        };
        panel.addEventListener('animationend', finish, { once: true });
        setTimeout(function () { if (panel.classList.contains('va-closing')) finish(); }, 250); // safety net
    }

    /* ---------- Settings persistence ---------- */
    var SETTINGS_KEY = 'le-voice-settings';
    function loadSettings() {
        try {
            var s = JSON.parse(localStorage.getItem(SETTINGS_KEY) || '{}');
            if (typeof s.rate === 'number') el.rate.value = String(s.rate);
            if (typeof s.mute === 'boolean') el.mute.checked = s.mute;
            if (typeof s.autoPreview === 'boolean') el.autoPreview.checked = s.autoPreview;
            if (typeof s.continuous === 'boolean') el.continuous.checked = s.continuous;
            if (typeof s.voice === 'string') el.voice.value = s.voice;
        } catch (e) { /* ignore */ }
        el.rateOut.textContent = (parseFloat(el.rate.value) || 1).toFixed(1) + 'x';
    }
    function saveSettings() {
        try {
            localStorage.setItem(SETTINGS_KEY, JSON.stringify({
                rate: parseFloat(el.rate.value),
                mute: el.mute.checked,
                autoPreview: el.autoPreview.checked,
                continuous: el.continuous.checked,
                voice: el.voice.value
            }));
        } catch (e) { /* ignore */ }
    }

    /* ---------- Init ---------- */
    function init() {
        // Unsupported: keep typing available, hide mic and speech controls.
        if (!support.recognition) {
            el.mic.hidden = true;
            el.unsupported.textContent = T.unsupported;
            el.unsupported.hidden = false;
        }
        if (!support.synthesis) {
            el.mute.disabled = true;
            el.mute.parentElement.title = T.ttsUnsupported;
            el.rate.disabled = true;
            el.voice.disabled = true;
        }
        if (support.synthesis) {
            loadVoices();
            if ('onvoiceschanged' in window.speechSynthesis) {
                window.speechSynthesis.onvoiceschanged = loadVoices;
            }
        }
        loadSettings();

        el.fab.addEventListener('click', function () { panel.hidden ? openPanel() : closePanel(); });
        el.close.addEventListener('click', closePanel);
        el.settingsToggle.addEventListener('click', function () {
            var open = el.settings.hidden;
            el.settings.hidden = !open;
            el.settingsToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        });
        el.rate.addEventListener('input', function () {
            el.rateOut.textContent = parseFloat(el.rate.value).toFixed(1) + 'x';
            saveSettings();
        });
        [el.voice, el.mute, el.continuous, el.autoPreview].forEach(function (c) {
            c.addEventListener('change', saveSettings);
        });
        el.mute.addEventListener('change', function () { if (el.mute.checked) stopSpeaking(); });

        // Push-to-talk: click toggles; pointer hold also works on touch.
        el.mic.addEventListener('click', function () {
            if (listening) stopListening(); else startListening();
        });
        el.stopSpeech.addEventListener('click', stopSpeaking);

        el.form.addEventListener('submit', function (e) {
            e.preventDefault();
            submitMessage(el.text.value);
        });

        // Escape closes the panel.
        panel.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') { e.preventDefault(); closePanel(); }
        });

        // Stop speaking/listening when the page is hidden.
        document.addEventListener('visibilitychange', function () {
            if (document.hidden) { stopListening(); stopSpeaking(); }
        });

        // Keyboard shortcut: Alt+V toggles the panel.
        document.addEventListener('keydown', function (e) {
            if (e.altKey && (e.key === 'v' || e.key === 'V')) {
                e.preventDefault();
                panel.hidden ? openPanel() : closePanel();
            }
        });

        setStatus(T.ready);
    }

    init();

    // Exposed for debugging and for other modules (e.g. document generator).
    window.LEVoiceAssistant = {
        send: submitMessage,
        history: history,
        open: openPanel,
        close: closePanel,
        speak: speak
    };
})();
