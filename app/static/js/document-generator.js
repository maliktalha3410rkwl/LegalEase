/* ==========================================================================
   LegalEase PK - Document Generator (client)
   - Templates (report, summary) share the app's brand styling via the server.
   - buildDocument(): turn assistant output or form data into a structured doc.
   - shouldOfferDocument(): decide when a reply is worth saving as a document.
   - sanitizeDocument(): client-side defence in depth (server re-sanitizes).
   - exportDocument(): POST to /documents/api/export/<format>, then download.
   - Preview modal: edit title and sections, then download in any format.
   All text is set via textContent, never innerHTML.
   ========================================================================== */
(function (root, factory) {
    'use strict';
    var api = factory();
    if (typeof module === 'object' && module.exports) module.exports = api;
    if (typeof window !== 'undefined') {
        root.LEDocs = api;
        document.addEventListener('DOMContentLoaded', function () { api.hydrateMarkdown(document); api.initPreview(); });
    }
})(typeof window !== 'undefined' ? window : globalThis, function () {
    'use strict';

    var LIMITS = { title: 200, heading: 200, body: 20000, item: 2000, cell: 500, sections: 60 };
    var FORMATS = ['pdf', 'docx', 'md'];

    /** Templates. Each defines the default section layout for a document kind. */
    var TEMPLATES = {
        report: {
            id: 'report',
            label: { en: 'Report', ur: 'رپورٹ' },
            description: { en: 'Titled report with summary, findings and recommendations.', ur: 'خلاصہ، نتائج اور سفارشات پر مبنی رپورٹ۔' },
            sections: [
                { heading: 'Summary', body: '' },
                { heading: 'Key Findings', bullets: [] },
                { heading: 'Recommendations', bullets: [] }
            ]
        },
        summary: {
            id: 'summary',
            label: { en: 'Summary', ur: 'خلاصہ' },
            description: { en: 'Short overview with key points and next steps.', ur: 'مختصر جائزہ، اہم نکات اور اگلے اقدامات۔' },
            sections: [
                { heading: 'Overview', body: '' },
                { heading: 'Key Points', bullets: [] },
                { heading: 'Next Steps', bullets: [] }
            ]
        }
    };

    /** Read the CSRF token from the page's meta tag when none is passed in. */
    function pageCsrfToken() {
        if (typeof document === 'undefined') return '';
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') || '' : '';
    }

    function clampText(value, max) {
        if (value === null || value === undefined) return '';
        return String(value).replace(/<[^>]*>/g, '').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, '')
            .replace(/\r\n?/g, '\n').trim().slice(0, max);
    }

    function sanitizeList(items, max) {
        if (!Array.isArray(items)) return [];
        return items.map(function (i) { return clampText(i, LIMITS.item); }).filter(Boolean).slice(0, max);
    }

    /** Client-side sanitizer. Mirrors the server but is a defence in depth only. */
    function sanitizeDocument(raw) {
        var src = raw && typeof raw === 'object' ? raw : {};
        var doc = {
            title: clampText(src.title, LIMITS.title) || 'Untitled Document',
            template: clampText(src.template, 40) || 'report',
            metadata: {},
            sections: []
        };
        if (src.metadata && typeof src.metadata === 'object') {
            Object.keys(src.metadata).slice(0, 30).forEach(function (k) {
                var key = clampText(k, 80);
                if (key) doc.metadata[key] = clampText(src.metadata[k], LIMITS.item);
            });
        }
        (Array.isArray(src.sections) ? src.sections : []).slice(0, LIMITS.sections).forEach(function (s) {
            if (!s || typeof s !== 'object') return;
            var sec = {
                heading: clampText(s.heading, LIMITS.heading),
                body: clampText(s.body, LIMITS.body),
                bullets: sanitizeList(s.bullets, 100),
                table: null
            };
            if (s.table && Array.isArray(s.table.headers)) {
                var headers = s.table.headers.map(function (h) { return clampText(h, LIMITS.cell); }).slice(0, 12);
                var rows = (Array.isArray(s.table.rows) ? s.table.rows : []).slice(0, 200).map(function (r) {
                    var cells = (Array.isArray(r) ? r : []).slice(0, headers.length).map(function (c) { return clampText(c, LIMITS.cell); });
                    while (cells.length < headers.length) cells.push('');
                    return cells;
                });
                if (headers.length) sec.table = { headers: headers, rows: rows };
            }
            if (sec.heading || sec.body || sec.bullets.length || sec.table) doc.sections.push(sec);
        });
        return doc;
    }

    /* ==================== Markdown handling ====================
       Assistant replies are Markdown (headings, **bold**, bullets, tables).
       We parse them into blocks once, then produce either clean plain text
       (for PDF/DOCX/Markdown exports) or escaped HTML (for chat bubbles).
       Raw text is never inserted as HTML. */

    function escapeHtml(s) {
        return String(s == null ? '' : s)
            .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    }

    /** Markdown inline text -> plain text (no markers, no escapes). */
    function inlineToPlain(s) {
        // Escaped characters (\_ \* ...) are protected with placeholders so the
        // emphasis rules below cannot treat them as markup.
        var ESC = /\\([\\`*_{}\[\]()#+\-.!|<>~])/g;
        var text = String(s == null ? '' : s).replace(ESC, function (m, c) {
            return '\u0001' + c.charCodeAt(0) + '\u0002';
        });
        text = text
            .replace(/!\[([^\]]*)\]\([^)]*\)/g, '$1')
            .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
            .replace(/`([^`]+)`/g, '$1')
            .replace(/(\*\*|__)(.+?)\1/g, '$2')
            .replace(/(^|[^*])\*(?!\s)([^*]+?)\*(?!\*)/g, '$1$2')
            .replace(/(^|[^_\w])_(?!\s)([^_]+?)_(?!\w)/g, '$1$2');
        return text
            .replace(/\u0001(\d+)\u0002/g, function (m, n) { return String.fromCharCode(+n); })
            .replace(/\s+/g, ' ')
            .trim();
    }

    /** Markdown inline text -> escaped HTML with <strong>, <em>, <code>. */
    function inlineToHtml(raw) {
        return escapeHtml(raw)
            .replace(/\\([\\`*_{}\[\]()#+\-.!|<>~])/g, '$1')
            .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/(\*\*|__)(.+?)\1/g, '<strong>$2</strong>')
            .replace(/(^|[^*])\*(?!\s)([^*]+?)\*(?!\*)/g, '$1<em>$2</em>');
    }

    function splitTableRow(line) {
        var s = line.trim();
        if (s.charAt(0) === '|') s = s.slice(1);
        if (s.charAt(s.length - 1) === '|') s = s.slice(0, -1);
        return s.split('|').map(function (c) { return c.trim(); });
    }

    function isTableSeparator(line) {
        return /^\s*\|?\s*:?-{2,}:?(\s*\|\s*:?-{2,}:?)*\s*\|?\s*$/.test(line);
    }

    /**
     * Split Markdown into blocks. Text is kept raw; callers convert it to
     * plain text or HTML. Block types: heading, para, bullet, table.
     */
    function parseMarkdownBlocks(text) {
        var lines = String(text == null ? '' : text).replace(/\r\n?/g, '\n').split('\n');
        var blocks = [];
        var para = [];
        function flush() {
            if (para.length) { blocks.push({ type: 'para', text: para.join(' ') }); para = []; }
        }
        for (var i = 0; i < lines.length; i++) {
            var line = lines[i].trim();
            if (!line) { flush(); continue; }

            // Table: a row with pipes followed by a separator row (|---|---|)
            if (line.indexOf('|') !== -1 && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
                flush();
                var headers = splitTableRow(line);
                var rows = [];
                i += 2;
                while (i < lines.length && lines[i].trim() && lines[i].indexOf('|') !== -1) {
                    rows.push(splitTableRow(lines[i]));
                    i++;
                }
                i--; // the loop increment moves to the first non-table line
                blocks.push({ type: 'table', headers: headers, rows: rows });
                continue;
            }

            var h = line.match(/^#{1,6}\s+(.*)$/);
            if (h) { flush(); blocks.push({ type: 'heading', text: h[1] }); continue; }

            // A line that is only bold (e.g. "**Direct answer:**") acts as a heading
            var bold = line.match(/^(\*\*|__)(.+?)\1:?$/);
            if (bold) { flush(); blocks.push({ type: 'heading', text: bold[2] }); continue; }

            var b = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)$/);
            if (b) { flush(); blocks.push({ type: 'bullet', text: b[1] }); continue; }

            para.push(line.replace(/^>\s?/, ''));
        }
        flush();
        return blocks;
    }

    function plainTable(block) {
        return {
            headers: block.headers.map(inlineToPlain),
            rows: block.rows.map(function (r) { return r.map(inlineToPlain); })
        };
    }

    /** Markdown -> safe HTML. Every piece of text is escaped before markup is added. */
    function markdownToSafeHtml(text) {
        var out = [];
        var listOpen = false;
        function closeList() { if (listOpen) { out.push('</ul>'); listOpen = false; } }
        parseMarkdownBlocks(text).forEach(function (b) {
            if (b.type !== 'bullet') closeList();
            if (b.type === 'heading') {
                out.push('<p class="md-heading"><strong>' + inlineToHtml(b.text) + '</strong></p>');
            } else if (b.type === 'para') {
                out.push('<p>' + inlineToHtml(b.text) + '</p>');
            } else if (b.type === 'bullet') {
                if (!listOpen) { out.push('<ul class="md-list">'); listOpen = true; }
                out.push('<li>' + inlineToHtml(b.text) + '</li>');
            } else if (b.type === 'table') {
                var head = '<tr>' + b.headers.map(function (h) { return '<th>' + inlineToHtml(h) + '</th>'; }).join('') + '</tr>';
                var body = b.rows.map(function (r) {
                    return '<tr>' + r.map(function (c) { return '<td>' + inlineToHtml(c) + '</td>'; }).join('') + '</tr>';
                }).join('');
                out.push('<div class="md-table-wrap"><table class="md-table"><thead>' + head +
                         '</thead><tbody>' + body + '</tbody></table></div>');
            }
        });
        closeList();
        return out.join('');
    }

    /** Render every element marked data-md-render (server-side history, assistant results). */
    function hydrateMarkdown(root) {
        var scope = root || (typeof document !== 'undefined' ? document : null);
        if (!scope || !scope.querySelectorAll) return;
        scope.querySelectorAll('[data-md-render]').forEach(function (el) {
            el.innerHTML = markdownToSafeHtml(el.textContent);
        });
    }

    /**
     * Build a structured document from assistant output.
     * Headings in the reply become section headings. Without headings, prose
     * goes into the template's first section and bullets into its second.
     */
    function buildDocument(opts) {
        var o = opts || {};
        var template = TEMPLATES[o.template] || TEMPLATES.report;
        var text = clampText(o.content, LIMITS.body);
        var blocks = parseMarkdownBlocks(text);
        var hasHeadings = blocks.some(function (b) { return b.type === 'heading'; });
        var firstHeading = template.id === 'summary' ? 'Overview' : 'Summary';
        var bulletHeading = template.id === 'summary' ? 'Key Points' : 'Key Findings';
        var sections = [];
        var cur = null;

        function ensureSection() {
            if (!cur) { cur = { heading: firstHeading, body: '', bullets: [], table: null }; sections.push(cur); }
            return cur;
        }

        if (hasHeadings) {
            blocks.forEach(function (b) {
                if (b.type === 'heading') {
                    cur = { heading: inlineToPlain(b.text), body: '', bullets: [], table: null };
                    sections.push(cur);
                } else if (b.type === 'para') {
                    var sec = ensureSection();
                    sec.body = (sec.body ? sec.body + '\n\n' : '') + inlineToPlain(b.text);
                } else if (b.type === 'bullet') {
                    ensureSection().bullets.push(inlineToPlain(b.text));
                } else if (b.type === 'table') {
                    var target = ensureSection();
                    if (target.table) {
                        cur = { heading: '', body: '', bullets: [], table: null };
                        sections.push(cur);
                        target = cur;
                    }
                    target.table = plainTable(b);
                }
            });
        } else {
            var prose = [], bullets = [], tables = [];
            blocks.forEach(function (b) {
                if (b.type === 'para') prose.push(inlineToPlain(b.text));
                else if (b.type === 'bullet') bullets.push(inlineToPlain(b.text));
                else if (b.type === 'table') tables.push(plainTable(b));
            });
            sections.push({ heading: firstHeading, body: prose.join('\n\n'), bullets: [], table: tables[0] || null });
            if (bullets.length) sections.push({ heading: bulletHeading, body: '', bullets: bullets, table: null });
            tables.slice(1).forEach(function (t) { sections.push({ heading: '', body: '', bullets: [], table: t }); });
        }

        return sanitizeDocument({
            title: o.title || (template.id === 'summary' ? 'Summary' : 'Report'),
            template: template.id,
            metadata: o.metadata || {},
            sections: sections
        });
    }

    /**
     * Heuristic: should the UI offer to make a document from this reply?
     * Long, structured replies are likely worth keeping. Short chit-chat is not.
     */
    function shouldOfferDocument(text) {
        var t = String(text || '');
        if (t.length < 400) return false;
        var structured = (t.match(/^\s*(?:[-*•]|\d+[.)])\s+/gm) || []).length;
        var headings = (t.match(/^\s*#{1,3}\s+|^\s*[A-Z][A-Za-z ]{3,40}:\s*$/gm) || []).length;
        return structured >= 2 || headings >= 1 || t.length > 900;
    }

    function safeFileName(title) {
        var base = String(title || 'Document').replace(/[^\p{L}\p{N} _-]/gu, '').trim().replace(/\s+/g, '_');
        return (base || 'Document').slice(0, 80);
    }

    /** POST the sanitized document and trigger a browser download. */
    function exportDocument(doc, format, opts) {
        var o = opts || {};
        var fmt = FORMATS.indexOf(format) >= 0 ? format : 'pdf';
        // Only fall back to the global fetch when the caller did not supply one.
        var doFetch = ('fetchImpl' in o) ? o.fetchImpl : (typeof fetch === 'function' ? fetch : null);
        if (typeof doFetch !== 'function') return Promise.reject(new Error('Downloads are not supported in this browser.'));

        var clean = sanitizeDocument(doc);
        var headers = { 'Content-Type': 'application/json' };
        var token = o.csrfToken || pageCsrfToken();
        if (token) headers['X-CSRFToken'] = token;

        return doFetch('/documents/api/export/' + fmt, {
            method: 'POST',
            headers: headers,
            credentials: 'same-origin',
            body: JSON.stringify({ document: clean, language: o.language || 'en' })
        }).then(function (res) {
            if (!res.ok) {
                return res.json().catch(function () { return {}; }).then(function (d) {
                    throw new Error(d.error || 'Could not generate the document.');
                });
            }
            return res.blob().then(function (blob) {
                // Filename comes from the sanitized title, never the raw input.
                var name = safeFileName(clean.title) + '.' + fmt;
                if (o.download !== false) triggerDownload(blob, name);
                return { blob: blob, filename: name };
            });
        });
    }

    function triggerDownload(blob, filename) {
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1000);
    }

    /* =========================== Preview UI ============================ */

    var state = { doc: null, lang: 'en', csrf: '' };

    function el(tag, cls, text) {
        var n = document.createElement(tag);
        if (cls) n.className = cls;
        if (text !== undefined) n.textContent = text;
        return n;
    }

    function labelled(labelText, input, id) {
        var wrap = el('div', 'mb-3');
        var lab = el('label', 'form-label fw-semibold small', labelText);
        lab.setAttribute('for', id);
        input.id = id;
        wrap.appendChild(lab);
        wrap.appendChild(input);
        return wrap;
    }

    function renderEditor() {
        var host = document.getElementById('doc-editor-sections');
        if (!host || !state.doc) return;
        host.innerHTML = '';
        state.doc.sections.forEach(function (sec, idx) {
            var card = el('div', 'doc-section card-custom p-3 mb-3');
            var head = el('div', 'd-flex justify-content-between align-items-center mb-2');
            head.appendChild(el('h3', 'h6 fw-bold mb-0', 'Section ' + (idx + 1)));
            var rm = el('button', 'btn btn-sm btn-outline-danger', 'Remove');
            rm.type = 'button';
            rm.setAttribute('aria-label', 'Remove section ' + (idx + 1));
            rm.addEventListener('click', function () { syncFromForm(); state.doc.sections.splice(idx, 1); renderEditor(); });
            head.appendChild(rm);
            card.appendChild(head);

            var h = el('input', 'form-control'); h.type = 'text'; h.maxLength = LIMITS.heading; h.value = sec.heading || '';
            h.setAttribute('data-field', 'heading'); h.setAttribute('data-idx', idx);
            card.appendChild(labelled('Heading', h, 'doc-sec-h-' + idx));

            var b = el('textarea', 'form-control'); b.rows = 5; b.maxLength = LIMITS.body; b.value = sec.body || '';
            b.setAttribute('data-field', 'body'); b.setAttribute('data-idx', idx);
            card.appendChild(labelled('Text', b, 'doc-sec-b-' + idx));

            var bl = el('textarea', 'form-control'); bl.rows = 3; bl.value = (sec.bullets || []).join('\n');
            bl.setAttribute('data-field', 'bullets'); bl.setAttribute('data-idx', idx);
            card.appendChild(labelled('Bullet points (one per line)', bl, 'doc-sec-l-' + idx));

            host.appendChild(card);
        });
        var add = el('button', 'btn btn-outline-navy btn-sm', '+ Add section');
        add.type = 'button';
        add.addEventListener('click', function () {
            syncFromForm();
            state.doc.sections.push({ heading: 'New section', body: '', bullets: [], table: null });
            renderEditor();
        });
        host.appendChild(add);
    }

    /** Read the form back into state.doc (keeps edits across re-renders). */
    function syncFromForm() {
        if (!state.doc) return;
        var t = document.getElementById('doc-title');
        if (t) state.doc.title = t.value;
        var fields = document.querySelectorAll('#doc-editor-sections [data-field]');
        fields.forEach(function (f) {
            var idx = +f.getAttribute('data-idx');
            var sec = state.doc.sections[idx];
            if (!sec) return;
            var field = f.getAttribute('data-field');
            if (field === 'heading') sec.heading = f.value;
            if (field === 'body') sec.body = f.value;
            if (field === 'bullets') sec.bullets = f.value.split('\n').map(function (s) { return s.trim(); }).filter(Boolean);
        });
    }

    function openPreview(doc, opts) {
        state.doc = sanitizeDocument(doc);
        state.lang = (opts && opts.language) || 'en';
        state.csrf = (opts && opts.csrfToken) || pageCsrfToken() || state.csrf;
        var modalEl = document.getElementById('doc-preview-modal');
        if (!modalEl) return null;
        var title = document.getElementById('doc-title');
        if (title) title.value = state.doc.title;
        renderEditor();
        var modal = window.bootstrap ? bootstrap.Modal.getOrCreateInstance(modalEl) : null;
        if (modal) modal.show();
        return modal;
    }

    function handleDownload(format) {
        syncFromForm();
        var btns = document.querySelectorAll('[data-doc-format]');
        btns.forEach(function (b) { b.disabled = true; });
        exportDocument(state.doc, format, { csrfToken: state.csrf, language: state.lang })
            .then(function (res) {
                if (window.LEUI) window.LEUI.showToast('Your ' + format.toUpperCase() + ' is ready: ' + res.filename, { type: 'success' });
            })
            .catch(function (err) {
                if (window.LEUI) window.LEUI.showToast(err.message || 'Download failed.', { type: 'danger' });
            })
            .then(function () { btns.forEach(function (b) { b.disabled = false; }); });
    }

    function initPreview() {
        var modalEl = document.getElementById('doc-preview-modal');
        if (!modalEl) return;
        var title = document.getElementById('doc-title');
        if (title) title.addEventListener('input', function () { if (state.doc) state.doc.title = title.value; });
        document.querySelectorAll('[data-doc-format]').forEach(function (b) {
            b.addEventListener('click', function () { handleDownload(b.getAttribute('data-doc-format')); });
        });
        var addBtn = document.getElementById('doc-add-section');
        if (addBtn) addBtn.addEventListener('click', function () { syncFromForm(); state.doc.sections.push({ heading: 'New section', body: '', bullets: [], table: null }); renderEditor(); });
        var tplSel = document.getElementById('doc-template');
        if (tplSel) tplSel.addEventListener('change', function () {
            syncFromForm();
            var tpl = TEMPLATES[tplSel.value];
            if (!tpl || !state.doc) return;
            state.doc.template = tpl.id;
            var keep = state.doc.sections;
            state.doc.sections = keep.length ? keep : tpl.sections.map(function (s) { return { heading: s.heading, body: '', bullets: [], table: null }; });
            renderEditor();
        });
        // Generate page: "Preview & edit" opens the modal pre-filled from the draft.
        var openBtn = document.querySelector('[data-open-doc-preview]');
        if (openBtn) openBtn.addEventListener('click', function () {
            var editor = document.getElementById('draft-editor-textarea');
            var titleInput = document.querySelector('#save-doc-form input[name="title"]');
            var doc = buildDocument({
                title: titleInput ? titleInput.value : 'Legal Draft',
                content: editor ? editor.value : '',
                template: 'report'
            });
            openPreview(doc, { language: document.documentElement.getAttribute('lang') || 'en' });
        });

        // Expose the "Generate document" action to other modules.
        window.LEDocsUI = { open: openPreview };
    }

    return {
        TEMPLATES: TEMPLATES,
        LIMITS: LIMITS,
        FORMATS: FORMATS,
        clampText: clampText,
        inlineToPlain: inlineToPlain,
        inlineToHtml: inlineToHtml,
        parseMarkdownBlocks: parseMarkdownBlocks,
        markdownToSafeHtml: markdownToSafeHtml,
        hydrateMarkdown: hydrateMarkdown,
        escapeHtml: escapeHtml,
        sanitizeDocument: sanitizeDocument,
        buildDocument: buildDocument,
        shouldOfferDocument: shouldOfferDocument,
        safeFileName: safeFileName,
        exportDocument: exportDocument,
        openPreview: openPreview,
        initPreview: initPreview
    };
});
