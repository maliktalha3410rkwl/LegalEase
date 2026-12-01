/* ==========================================================================
   LegalEase PK - Shared UI helpers
   - Theme toggle (light/dark, persisted in localStorage)
   - Toast notifications (accessible; respects reduced motion via CSS)
   No external dependencies. Safe to load on every page.
   ========================================================================== */
(function (global) {
    'use strict';

    var THEME_KEY = 'le-theme';

    function currentTheme() {
        var attr = document.documentElement.getAttribute('data-theme');
        if (attr === 'light' || attr === 'dark') return attr;
        return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        var icon = document.getElementById('theme-toggle-icon');
        if (icon) icon.className = theme === 'dark' ? 'bi bi-sun' : 'bi bi-moon-stars';
        var btn = document.getElementById('theme-toggle');
        if (btn) btn.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
    }

    function initThemeToggle() {
        applyTheme(currentTheme());
        var btn = document.getElementById('theme-toggle');
        if (!btn) return;
        btn.addEventListener('click', function () {
            var next = currentTheme() === 'dark' ? 'light' : 'dark';
            try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* private mode */ }
            applyTheme(next);
        });
    }

    /* ---------- Toasts ---------- */
    var ICONS = {
        success: 'bi-check-circle-fill',
        danger: 'bi-exclamation-octagon-fill',
        warning: 'bi-exclamation-triangle-fill',
        info: 'bi-info-circle-fill'
    };

    function escapeText(s) {
        var d = document.createElement('div');
        d.textContent = s == null ? '' : String(s);
        return d.textContent;
    }

    /**
     * showToast(message, { type: 'success'|'danger'|'warning'|'info', duration: ms })
     * Message is inserted as text (never HTML) to prevent injection.
     */
    function showToast(message, options) {
        var opts = options || {};
        var type = ICONS[opts.type] ? opts.type : 'info';
        var duration = typeof opts.duration === 'number' ? opts.duration : 4500;
        var container = document.getElementById('toast-container');
        if (!container) return null;

        var toast = document.createElement('div');
        toast.className = 'toast-custom toast-' + type;
        toast.setAttribute('role', type === 'danger' ? 'alert' : 'status');

        var icon = document.createElement('i');
        icon.className = 'bi ' + ICONS[type] + ' toast-icon';
        icon.setAttribute('aria-hidden', 'true');

        var text = document.createElement('div');
        text.className = 'toast-text';
        text.textContent = escapeText(message);

        var close = document.createElement('button');
        close.type = 'button';
        close.className = 'toast-close';
        close.setAttribute('aria-label', 'Dismiss notification');
        close.innerHTML = '<i class="bi bi-x-lg" aria-hidden="true"></i>';

        toast.appendChild(icon);
        toast.appendChild(text);
        toast.appendChild(close);
        container.appendChild(toast);

        requestAnimationFrame(function () { toast.classList.add('toast-visible'); });

        var timer = null;
        function dismiss() {
            if (timer) clearTimeout(timer);
            toast.classList.remove('toast-visible');
            toast.classList.add('toast-leaving');
            setTimeout(function () { toast.remove(); }, 250);
        }
        close.addEventListener('click', dismiss);
        if (duration > 0) timer = setTimeout(dismiss, duration);
        return { dismiss: dismiss, element: toast };
    }

    global.LEUI = {
        applyTheme: applyTheme,
        currentTheme: currentTheme,
        showToast: showToast,
        escapeText: escapeText
    };

    document.addEventListener('DOMContentLoaded', initThemeToggle);
})(window);
