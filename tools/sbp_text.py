"""Canonical text and content units of an SBP source or SBP EPUB. Spec: spec/SBP_SPEC.md section 12.

Usage:
  python tools/sbp_text.py <source_dir | book.epub> [--format jsonl|text] [--out FILE]

jsonl: one content unit per line: doc, id, kind, text, context, headings, page, lang (and level, src, notes,
inferred where they apply). text: the same units as plain paragraphs, headings marked with #.
The output is the same for a source directory and for the EPUB built from it.
"""
import argparse
import json
import re
import sys
import tempfile
import tomllib
import unicodedata
from pathlib import Path

from lxml import etree

import sbp_lint as L

MATHML = 'http://www.w3.org/1998/Math/MathML'
KIND = {'h1': 'heading', 'h2': 'heading', 'h3': 'heading', 'h4': 'heading', 'p': 'paragraph', 'address': 'paragraph',
        'li': 'list-item', 'dt': 'term', 'dd': 'definition', 'pre': 'code', 'figcaption': 'caption',
        'caption': 'caption', 'table': 'table', 'img': 'image'}
BLOCKS = L.STRUCT | L.BLOCK
BR = '\x00'  # stands for <br> until whitespace is folded
CONTEXT_TAGS = {'blockquote', 'figure', 'ol', 'ul', 'dl'}


def classes(el):
    return (el.get('class') or '').split()


def _collect(el, deep):
    parts = []

    def walk(e):
        if not isinstance(e.tag, str):
            return
        tag = L.local(e)
        if L.ns(e) == MATHML:
            parts.append(e.get('alttext') or ''.join(e.itertext()))
        elif L.ns(e) in L.FOREIGN_NS:
            pass
        elif tag == 'br':
            parts.append(BR)
        elif tag == 'img':
            parts.append(e.get('alt') or '')
        elif tag in ('rt', 'rp') or {'noteref', 'pagebreak'} & set(L.types(e)) or 'sbp-autospace' in classes(e):
            pass
        elif tag in BLOCKS:
            if deep:
                parts.append(' ')
                inner(e)
                parts.append(' ')
        else:
            inner(e)
            if {'sbp-num', 'sbp-label'} & set(classes(e)):
                parts.append(' ')  # the theme draws this gap; the text keeps the boundary

    def inner(e):
        parts.append(e.text or '')
        for c in e:
            walk(c)
            parts.append(c.tail or '')

    inner(el)
    return ''.join(parts)


def normalize(text, verbatim=False):
    text = unicodedata.normalize('NFC', text)
    if verbatim:
        return text.replace(BR, '\n').strip('\n')
    return '\n'.join(s for s in (re.sub(r'\s+', ' ', line).strip() for line in text.split(BR)) if s)


def canonical_text(el, deep=False):
    """Text of one element (spec 12.1). deep=False leaves out nested block elements: they are units of their own."""
    tag = L.local(el)
    if tag == 'img':
        return normalize(el.get('alt') or '')
    if tag == 'table':
        rows = []
        for tr in el.iter(f'{{{L.XH}}}tr'):
            rows.append('\t'.join(normalize(_collect(c, True)).replace('\n', ' ') for c in tr
                                  if L.local(c) in ('th', 'td')))
        return '\n'.join(rows)
    return normalize(_collect(el, deep), verbatim=tag == 'pre')


def context_of(el):
    out = []
    for a in reversed(list(el.iterancestors())):
        tag = L.local(a)
        if tag in ('body', 'html'):
            continue
        label = next(iter(L.types(a)), None) or next((c for c in classes(a) if c.startswith(('sbp-', 'x-'))), None) \
            or (tag if tag in CONTEXT_TAGS else None)
        if label and label != 'sbp-inferred':
            out.append(label)
    return out


def headings_of(el):
    out = []
    for a in reversed(list(el.iterancestors(f'{{{L.XH}}}section'))):
        h = L.Linter.own_heading(a)
        if h is not None and h is not el:
            out.append(canonical_text(h))
    return out


def unit_of(el):
    """The nearest enclosing element that forms a content unit."""
    return next((a for a in el.iterancestors() if L.local(a) in KIND and L.local(a) != 'img'), None)


def leading_page(el):
    """Page label when the unit opens with a page marker and no text before it."""
    if (el.text or '').strip() or not len(el):
        return None
    first = el[0]
    return first.get('title') if isinstance(first.tag, str) and 'pagebreak' in L.types(first) else None


def units(src):
    """Yield the content units of a source directory in reading order."""
    meta = tomllib.loads((Path(src) / 'book.toml').read_text(encoding='utf-8'))
    page = None
    for name in meta.get('book', {}).get('spine', []):
        root = etree.parse(str(Path(src) / name)).getroot()
        body = root.find(f'{{{L.XH}}}body')
        for el in (body.iter() if body is not None else ()):
            if not isinstance(el.tag, str) or L.ns(el) in L.FOREIGN_NS:
                continue
            tag = L.local(el)
            if 'pagebreak' in L.types(el):
                page = el.get('title') or page
                continue
            kind = KIND.get(tag)
            if not kind or any(L.local(a) == 'table' for a in el.iterancestors()):
                continue
            if tag == 'img' and any(L.local(a) in KIND and L.local(a) != 'img' for a in el.iterancestors()):
                continue  # an inline image: its alt is part of the surrounding unit
            text = canonical_text(el)
            if not text and tag != 'img':
                continue
            u = {'doc': name, 'id': el.get('id'), 'kind': kind, 'text': text, 'context': context_of(el),
                 'headings': headings_of(el), 'page': leading_page(el) or page, 'lang': L.Linter.lang(el)}
            if kind == 'heading':
                u['level'] = L.HEADINGS[tag]
            if tag == 'img':
                u['src'] = el.get('src')
            notes = [a.get('href') for a in el.iter(f'{{{L.XH}}}a') if 'noteref' in L.types(a) and unit_of(a) is el]
            if notes:
                u['notes'] = notes
            if any('sbp-inferred' in classes(x) for x in [el, *el.iterancestors(), *el.iterdescendants()]
                   if isinstance(x.tag, str)):
                u['inferred'] = True
            yield u


def open_source(path, stack):
    """A source directory as is; an SBP EPUB unpacked into a temporary directory kept alive by `stack`."""
    path = Path(path)
    if path.is_dir():
        return path
    tmp = tempfile.TemporaryDirectory()
    stack.append(tmp)
    L.source_from_epub(path, tmp.name)
    return Path(tmp.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', type=Path, help='SBP source directory or SBP EPUB')
    ap.add_argument('--format', choices=('jsonl', 'text'), default='jsonl')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    stack = []
    src = open_source(a.source, stack)
    if not (src / 'book.toml').exists():
        print('不是 SBP 源目录，也不是带 META-INF/sbp/book.toml 的 SBP EPUB', file=sys.stderr)
        return 1
    lines = []
    for u in units(src):
        if a.format == 'jsonl':
            lines.append(json.dumps(u, ensure_ascii=False))
        elif u['text']:
            lines.append(('#' * u['level'] + ' ' if u['kind'] == 'heading' else '') + u['text'] + '\n')
    out = '\n'.join(lines) + '\n'
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(out, encoding='utf-8', newline='\n')
    else:
        sys.stdout.reconfigure(encoding='utf-8', newline='\n')
        sys.stdout.write(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
