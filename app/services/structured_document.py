"""Structured document model and exporters for LegalEase PK.

A structured document is a plain dict:

    {
        "title": str,
        "template": "report" | "summary" | ...,      # optional
        "metadata": {"Prepared for": "...", ...},     # optional key/value pairs
        "sections": [
            {"heading": str, "body": str,              # body: paragraphs separated by blank lines
             "bullets": [str, ...],                    # optional list items
             "table": {"headers": [...], "rows": [[...], ...]}}   # optional table
        ]
    }

Every string is sanitized (control characters stripped, length capped, HTML
tags removed) before it reaches an exporter. Rendering reuses the existing
PDF/DOCX generators so the house style, Urdu shaping and legal disclaimers
stay identical across the app.
"""

import re
from typing import Any, Dict, List

MAX_TITLE = 200
MAX_HEADING = 200
MAX_BODY = 20000
MAX_ITEM = 2000
MAX_SECTIONS = 60
MAX_BULLETS = 100
MAX_TABLE_ROWS = 200
MAX_TABLE_COLS = 12
MAX_CELL = 500
MAX_META_ITEMS = 30

_TAG_RE = re.compile(r'<[^>]*>')
_MD_ESCAPE_RE = re.compile(r'\\([\\`*_{}\[\]()#+\-.!|<>~])')
_MD_TABLE_SEP_RE = re.compile(r'^\s*\|?[\s:|-]*-[\s:|-]*\|?\s*$', re.M)
_CONTROL_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
# Characters the bundled PDF font cannot draw; map them to plain equivalents.
_FONT_SAFE = str.maketrans({'\u2010': '-', '\u2011': '-', '\u2012': '-', '\u00a0': ' '})


def strip_markdown(text: str) -> str:
    """Remove Markdown markers so exports contain readable text only.

    Handles escapes (\\_), bold/italic, code, links, heading and quote
    markers, and table separator rows. Table rows are kept as text lines.
    """
    text = _MD_ESCAPE_RE.sub(r'\1', text)
    text = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    text = re.sub(r'(\*\*|__)(.+?)\1', r'\2', text)
    text = re.sub(r'(?<![*\w])\*(?!\s)([^*]+?)\*(?!\*)', r'\1', text)
    text = re.sub(r'^\s{0,3}#{1,6}\s+', '', text, flags=re.M)
    text = re.sub(r'^\s*>\s?', '', text, flags=re.M)
    text = _MD_TABLE_SEP_RE.sub('', text)
    return text


def sanitize_text(value: Any, max_len: int) -> str:
    """Return safe plain text: no tags, no control chars, trimmed and capped."""
    if value is None:
        return ''
    text = str(value)
    text = _TAG_RE.sub('', text)
    text = _CONTROL_RE.sub('', text)
    text = text.translate(_FONT_SAFE)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = text.strip()
    return text[:max_len]


def _sanitize_list(items: Any, max_items: int, max_len: int) -> List[str]:
    if not isinstance(items, (list, tuple)):
        return []
    out = []
    for item in list(items)[:max_items]:
        cleaned = sanitize_text(item, max_len)
        if cleaned:
            out.append(cleaned)
    return out


def sanitize_document(raw: Any) -> Dict[str, Any]:
    """Validate and sanitize an untrusted structured document dict."""
    if not isinstance(raw, dict):
        raise ValueError('Document must be a JSON object.')

    title = sanitize_text(raw.get('title'), MAX_TITLE) or 'Untitled Document'
    template = sanitize_text(raw.get('template'), 40) or 'report'

    metadata: Dict[str, str] = {}
    meta_raw = raw.get('metadata') or {}
    if isinstance(meta_raw, dict):
        for k, v in list(meta_raw.items())[:MAX_META_ITEMS]:
            key = sanitize_text(k, 80)
            val = sanitize_text(v, MAX_ITEM)
            if key:
                metadata[key] = val

    sections_raw = raw.get('sections') or []
    if not isinstance(sections_raw, list):
        raise ValueError('"sections" must be a list.')

    sections: List[Dict[str, Any]] = []
    for sec in sections_raw[:MAX_SECTIONS]:
        if not isinstance(sec, dict):
            continue
        section: Dict[str, Any] = {
            'heading': strip_markdown(sanitize_text(sec.get('heading'), MAX_HEADING)),
            'body': strip_markdown(sanitize_text(sec.get('body'), MAX_BODY)),
            'bullets': [strip_markdown(b) for b in _sanitize_list(sec.get('bullets'), MAX_BULLETS, MAX_ITEM)],
            'table': None,
        }
        table = sec.get('table')
        if isinstance(table, dict):
            headers = _sanitize_list(table.get('headers'), MAX_TABLE_COLS, MAX_CELL)
            rows_raw = table.get('rows') or []
            rows: List[List[str]] = []
            if isinstance(rows_raw, list) and headers:
                for row in rows_raw[:MAX_TABLE_ROWS]:
                    if isinstance(row, (list, tuple)):
                        cells = [sanitize_text(c, MAX_CELL) for c in list(row)[:len(headers)]]
                        cells += [''] * (len(headers) - len(cells))
                        rows.append(cells)
            if headers:
                section['table'] = {'headers': headers, 'rows': rows}
        if section['heading'] or section['body'] or section['bullets'] or section['table']:
            sections.append(section)

    return {'title': title, 'template': template, 'metadata': metadata, 'sections': sections}


def to_plain_text(doc: Dict[str, Any]) -> str:
    """Flatten a sanitized document into the plain-text body used by the
    existing PDF/DOCX renderers. Headings are upper-cased so the existing
    renderers' bold-heading heuristic picks them up."""
    lines: List[str] = []
    if doc.get('metadata'):
        for k, v in doc['metadata'].items():
            lines.append(f'{k}: {v}')
        lines.append('')
    for sec in doc.get('sections', []):
        if sec.get('heading'):
            lines.append(sec['heading'].upper())
        if sec.get('body'):
            lines.append(sec['body'])
            lines.append('')
        for item in sec.get('bullets') or []:
            lines.append(f'  - {item}')
        if sec.get('bullets'):
            lines.append('')
        table = sec.get('table')
        if table:
            lines.append(' | '.join(table['headers']))
            for row in table['rows']:
                lines.append(' | '.join(row))
            lines.append('')
    return '\n'.join(lines).strip()


def to_markdown(doc: Dict[str, Any]) -> str:
    """Render a sanitized document as Markdown."""
    out: List[str] = [f"# {_md_escape(doc['title'])}", '']
    if doc.get('metadata'):
        for k, v in doc['metadata'].items():
            out.append(f'- **{_md_escape(k)}:** {_md_escape(v)}')
        out.append('')
    for sec in doc.get('sections', []):
        if sec.get('heading'):
            out.append(f"## {_md_escape(sec['heading'])}")
            out.append('')
        if sec.get('body'):
            for para in re.split(r'\n\s*\n', sec['body']):
                if para.strip():
                    out.append(_md_escape(para.strip()))
                    out.append('')
        for item in sec.get('bullets') or []:
            out.append(f'- {_md_escape(item)}')
        if sec.get('bullets'):
            out.append('')
        table = sec.get('table')
        if table:
            headers = [_md_cell(h) for h in table['headers']]
            out.append('| ' + ' | '.join(headers) + ' |')
            out.append('|' + '|'.join(['---'] * len(headers)) + '|')
            for row in table['rows']:
                out.append('| ' + ' | '.join(_md_cell(c) for c in row) + ' |')
            out.append('')
    return '\n'.join(out).rstrip() + '\n'


def _md_escape(text: str) -> str:
    # Escape only characters that would start Markdown markup; keep ordinary punctuation readable.
    return re.sub(r'([\\`*_\[\]<>|])', r'\\\1', text)


def _md_cell(text: str) -> str:
    return _md_escape(text).replace('\n', ' ')


def export_structured(raw: Any, file_format: str, language: str = 'en'):
    """Validate, sanitize and render. Returns (buffer_or_text, mimetype, extension).

    Raises ValueError for invalid input or unsupported formats.
    """
    # Imported lazily to keep this module importable without reportlab/docx.
    from app.services.document_service import generate_docx, generate_pdf
    import io

    fmt = (file_format or '').lower()
    doc = sanitize_document(raw)
    lang = 'ur' if language == 'ur' else 'en'

    if fmt == 'md':
        return io.BytesIO(to_markdown(doc).encode('utf-8')), 'text/markdown; charset=utf-8', 'md'
    if fmt == 'pdf':
        return generate_pdf(doc['title'], to_plain_text(doc), language=lang), 'application/pdf', 'pdf'
    if fmt == 'docx':
        return (
            generate_docx(doc['title'], to_plain_text(doc), language=lang),
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'docx',
        )
    raise ValueError('Unsupported format. Use pdf, docx or md.')
