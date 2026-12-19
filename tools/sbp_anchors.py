"""Anchors of an SBP source (spec 5.1, module `anchors`): assign ids, compare two versions.

Usage:
  python tools/sbp_anchors.py assign <source_dir>          # give every addressable element without an id one
  python tools/sbp_anchors.py diff <old> <new>             # sources or SBP EPUBs: ids removed or reused

assign never changes an existing id. A new id is "u" + the first 8 hex digits of the SHA-1 of the element's
canonical text (spec 12.1), so converting the same original again gives the same ids; a repeated text in one
document gets -2, -3 ... in reading order. It also adds "anchors" to [sbp] modules in book.toml.
diff exits with 1 when an id of the old version is gone or now names different content.
"""
import argparse
import difflib
import hashlib
import re
import sys
import tomllib
from pathlib import Path

from lxml import etree

import sbp_lint as L
import sbp_text as T


def addressable(body):
    for el in body.iter():
        if isinstance(el.tag, str) and L.ns(el) == L.XH and L.local(el) in L.ADDRESSABLE \
                and not any(L.local(a) == 'table' for a in el.iterancestors()):
            yield el


def fingerprint(el):
    text = T.canonical_text(el, deep=True)
    if not text:  # a figure with only an image, an empty cell: use what it shows
        text = ' '.join(x.get('src') or '' for x in el.iter(f'{{{L.XH}}}img')) or L.local(el)
    return hashlib.sha1(text.encode('utf-8')).hexdigest()[:8]


def assign(src):
    src = Path(src)
    meta_path = src / 'book.toml'
    meta_text = meta_path.read_text(encoding='utf-8')
    added = 0
    for name in tomllib.loads(meta_text).get('book', {}).get('spine', []):
        tree = etree.parse(str(src / name))
        body = tree.getroot().find(f'{{{L.XH}}}body')
        if body is None:
            continue
        used = {el.get('id') for el in tree.iter() if isinstance(el.tag, str) and el.get('id')}
        n = 0
        for el in addressable(body):
            if el.get('id'):
                continue
            base = new = 'u' + fingerprint(el)
            k = 1
            while new in used:
                k += 1
                new = f'{base}-{k}'
            el.set('id', new)
            used.add(new)
            n += 1
        if n:
            (src / name).write_bytes(etree.tostring(tree, xml_declaration=True, encoding='utf-8') + b'\n')
            added += n
    m = re.search(r'^modules\s*=\s*\[(.*?)\]', meta_text, re.M)
    if m and '"anchors"' not in m.group(1):
        items = [x.strip() for x in m.group(1).split(',') if x.strip()] + ['"anchors"']
        meta_path.write_text(meta_text[:m.start()] + f'modules = [{", ".join(items)}]' + meta_text[m.end():],
                             encoding='utf-8', newline='\n')
    elif not m:
        lv = re.search(r'^level\s*=\s*(\d+).*$', meta_text, re.M)  # SBP 0.6: level = N
        items = [f'"{x}"' for x in L.modules_from_level(int(lv.group(1)) if lv else 1)] + ['"anchors"']
        line = f'modules = [{", ".join(items)}]'
        if lv:
            meta_text = meta_text[:lv.start()] + line + meta_text[lv.end():]
        else:
            meta_text = re.sub(r'^\[sbp\]\s*$', '[sbp]\n' + line, meta_text, count=1, flags=re.M)
        meta_path.write_text(meta_text, encoding='utf-8', newline='\n')
    return added


def anchors(src):
    """{(doc, id): canonical text} of the addressable elements that have an id."""
    out = {}
    for name in tomllib.loads((src / 'book.toml').read_text(encoding='utf-8')).get('book', {}).get('spine', []):
        body = etree.parse(str(src / name)).getroot().find(f'{{{L.XH}}}body')
        for el in (addressable(body) if body is not None else ()):
            if el.get('id'):
                out[(name, el.get('id'))] = T.canonical_text(el, deep=True)
    return out


def diff(old, new):
    stack = []
    a, b = anchors(T.open_source(old, stack)), anchors(T.open_source(new, stack))
    by_id = {}
    for (doc, i), text in b.items():
        by_id.setdefault(i, []).append((doc, text))
    removed, reused, moved, edited = [], [], [], []
    for (doc, i), text in a.items():
        if (doc, i) in b:
            now = b[(doc, i)]
            if now != text:
                (edited if difflib.SequenceMatcher(None, text, now).ratio() >= 0.5 else reused).append((doc, i, text, now))
            continue
        same = [d for d, t in by_id.get(i, []) if t == text]
        (moved.append((doc, i, same[0])) if same else removed.append((doc, i, text)))
    for doc, i, text in removed[:20]:
        print(f'removed  {doc}#{i}  {text[:40]}')
    for doc, i, text, now in reused[:20]:
        print(f'reused   {doc}#{i}  {text[:30]}  ->  {now[:30]}')
    for doc, i, to in moved[:20]:
        print(f'moved    {doc}#{i}  ->  {to}')
    print(f'旧版 {len(a)} 个锚点；新版 {len(b)} 个；删除 {len(removed)}，改指别的内容 {len(reused)}，'
          f'移到别的文档 {len(moved)}，文字有修订 {len(edited)}，新增 {len(set(b) - set(a)) - len(moved)}')
    return 1 if removed or reused else 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('assign').add_argument('source', type=Path)
    d = sub.add_parser('diff')
    d.add_argument('old', type=Path)
    d.add_argument('new', type=Path)
    a = ap.parse_args()
    if a.cmd == 'assign':
        print(f'新增 {assign(a.source)} 个 id')
        return 0
    return diff(a.old, a.new)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
