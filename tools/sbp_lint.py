"""Lint an SBP (Semantic Book Profile) source directory or an SBP EPUB. Spec: spec/SBP_SPEC.md.

Usage:
  python tools/sbp_lint.py <source_dir | book.epub> [--modules zh,a11y,anchors] [--json out.json] [--max-show 5]
  python tools/sbp_lint.py --list-rules
  python tools/sbp_lint.py --dump-vocab

An EPUB is first turned back into its SBP source (source_from_epub, spec 11.2) and then checked by the same rules.
Modules default to book.toml [sbp] modules. Exit code 1 when any error remains (after book.toml lint.allow).
"""
import argparse
import json
import posixpath
import re
import sys
import tempfile
import tomllib
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from lxml import etree

XH = 'http://www.w3.org/1999/xhtml'
EP = 'http://www.idpf.org/2007/ops'
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'
EP_TYPE = f'{{{EP}}}type'
FOREIGN_NS = ('http://www.w3.org/1998/Math/MathML', 'http://www.w3.org/2000/svg')

SPEC_VERSION = '0.7'
MODULES = ('zh', 'a11y', 'anchors')  # optional modules; every other rule belongs to 'core'
OPF_NS = 'http://www.idpf.org/2007/opf'
SBP_PREFIX = 'https://ubik42.github.io/semantic-book-profile/ns#'  # OPF prefix "sbp:"

# id: (module, severity, message) — keep in sync with SBP_SPEC.md section 10.
RULES = {
    'SBP-PKG-001': ('core', 'error', 'book.toml 缺失或缺少必填字段'),
    'SBP-PKG-002': ('core', 'error', 'spine 中的文件不存在'),
    'SBP-PKG-003': ('core', 'error', '文件名不符合命名规则或使用保留名；图片文件名只有大小写不同'),
    'SBP-PKG-004': ('core', 'error', '图片引用的文件不存在'),
    'SBP-PKG-005': ('core', 'warning', 'images/ 中有未被引用的文件'),
    'SBP-PKG-006': ('core', 'warning', '源目录中有 spine 之外的内容文档'),
    'SBP-PKG-007': ('core', 'error', 'corrections.toml 格式不符：每条修正需要 original、corrected、basis'),
    'SBP-PKG-008': ('core', 'warning', '书目元数据不全：缺少 publisher、date、identifier、description、category 或 cover'),
    'SBP-PKG-009': ('core', 'error', '书目元数据无效：cover 文件不存在或格式不符，category 不在分类表中'),
    'SBP-PKG-010': ('core', 'error', '[rights] 或 [sbp] modules 的值无效'),
    'SBP-DOC-001': ('core', 'error', 'XML 不良构'),
    'SBP-DOC-002': ('core', 'error', '根元素、命名空间或 lang 不符合要求'),
    'SBP-DOC-003': ('core', 'error', 'head 含有 meta、title 以外的元素'),
    'SBP-DOC-004': ('core', 'error', 'body 不是恰好一个顶层 section'),
    'SBP-DOC-005': ('core', 'error', '顶层 section 缺少文档类型或类型不在词表中'),
    'SBP-ELM-001': ('core', 'error', '元素不在白名单中，或 svg 不在 figure 内'),
    'SBP-ELM-002': ('core', 'error', '使用 style 属性'),
    'SBP-ELM-003': ('core', 'error', '属性不在白名单中'),
    'SBP-ELM-004': ('core', 'error', '类名不在 SBP 词表中，也不是 x- 扩展'),
    'SBP-ELM-005': ('core', 'error', '无语义的 div/span 包装'),
    'SBP-ELM-006': ('core', 'error', '源文件中出现 role 或 aria-*'),
    'SBP-ELM-007': ('core', 'warning', '空段落或只有空白的块元素'),
    'SBP-ELM-008': ('core', 'error', 'br 出现在允许位置之外'),
    'SBP-ELM-009': ('core', 'error', 'epub:type 值不在词表中或用在错误的元素上'),
    'SBP-ELM-010': ('core', 'error', '源文件中出现构建器专用的类名或 id（sbp-autospace、sbp-latin、sbp-h<数字>）'),
    'SBP-ELM-011': ('core', 'error', '只能包含行内内容的元素（p、h1–h4、dt、caption）中嵌套了块元素'),
    'SBP-ELM-012': ('core', 'error', 'class 属性为空'),
    'SBP-ELM-013': ('core', 'error', '空元素（hr、br、img）含有文字或子元素'),
    'SBP-STR-001': ('core', 'error', 'section 的第一个元素不是标题'),
    'SBP-STR-002': ('core', 'error', '标题级别与 section 嵌套深度不一致'),
    'SBP-STR-003': ('core', 'error', '一个 section 有多个自己的标题'),
    'SBP-STR-004': ('core', 'error', 'id 重复'),
    'SBP-STR-005': ('core', 'error', '内部链接指向不存在的文档或锚点'),
    'SBP-STR-006': ('core', 'warning', 'aside 没有 epub:type'),
    'SBP-STR-007': ('core', 'warning', '文档标题重复（含编号）'),
    'SBP-FIG-001': ('core', 'error', 'img 缺少 alt 属性'),
    'SBP-FIG-002': ('core', 'error', 'figcaption 多于一个或位置错误'),
    'SBP-FIG-003': ('core', 'error', 'caption 不是 table 的第一个子元素'),
    'SBP-FIG-004': ('core', 'warning', 'figure 中没有图片、表格、公式或代码'),
    'SBP-FIG-005': ('core', 'warning', 'alt 是占位文字、书眉或页码，没有说明图的内容'),
    'SBP-LIST-001': ('core', 'warning', 'ol 的条目文字开头又写了标号（编号重复）'),
    'SBP-LIST-002': ('core', 'warning', '连续三个以上段落以顺序标号开头，疑似未写成列表'),
    'SBP-LIST-003': ('core', 'error', 'ol 或 ul 的直接子元素不是 li，或 li 不在 ol/ul 中（XHTML 内容模型不允许）'),
    'SBP-NOTE-001': ('core', 'error', '注号不是 a，或指向的不是注释'),
    'SBP-NOTE-002': ('core', 'error', '注释没有被任何注号引用'),
    'SBP-NOTE-003': ('core', 'error', '注释中有指回正文的链接'),
    'SBP-NOTE-004': ('core', 'error', '尾注不在 endnotes 文档的 ol > li 中'),
    'SBP-CTL-001': ('core', 'error', '正文中出现制作控件文字'),
    'SBP-CTL-002': ('core', 'error', 'pagebreak 不为空，或缺少 id/title'),
    'SBP-CTL-003': ('core', 'error', '链接指向原件页面（PDF 页码等）'),
    'SBP-CTL-004': ('core', 'error', 'pagebreak 的 title 不是印刷页码'),
    'SBP-CTL-005': ('core', 'error', 'alt 或 title 中含有制作信息（PDF 页码、原页等）'),
    'SBP-SRC-001': ('core', 'warning', '转换时删除了未经复核的出版社 class（book.toml [conversion]）'),
    'SBP-SRC-002': ('core', 'error', '正文中有 OCR 或程序的原始数据（如 {\'bbox\': …}）'),
    'SBP-SRC-003': ('core', 'warning', '段落疑似在原书换页处被切断'),
    'SBP-SRC-004': ('core', 'warning', '位置由转换器推断（sbp-inferred），需要人工复核'),
    'SBP-SRC-005': ('core', 'warning', '[conversion] 没有记录原件的 input_sha256'),
    'SBP-ZH-001': ('zh', 'error', '中文与西文、数字之间或中文标点两侧有空格'),
    'SBP-ZH-002': ('zh', 'warning', '中文语境中使用半角标点'),
    'SBP-ZH-003': ('zh', 'warning', '中文语境中使用直引号'),
    'SBP-ZH-004': ('zh', 'warning', '省略号、破折号写法不规范'),
    'SBP-ZH-005': ('zh', 'warning', '文字中间有孤立的全角空格（可能是转码缺字或注号残留）'),
    'SBP-ZH-006': ('zh', 'warning', '成对括号宽度不一致（一半全角、一半半角）'),
    'SBP-A11Y-001': ('a11y', 'warning', '图片的 alt 为空，且不在带图注的 figure 内：需确认是装饰图'),
    'SBP-A11Y-002': ('a11y', 'error', '表格没有 th 表头单元格'),
    'SBP-ANC-001': ('anchors', 'error', '可寻址元素（标题、段落、列表项、图、表、注释等）缺少 id'),
    'SBP-EPUB-001': ('core', 'error', 'EPUB 中没有 SBP 声明：缺少 META-INF/sbp/book.toml 或 OPF 的 sbp:version'),
    'SBP-EPUB-002': ('core', 'error', 'OPF 的阅读顺序与 book.toml 的 spine 不一致'),
    'SBP-EPUB-003': ('core', 'error', 'EPUB 含有脚本或远程资源'),
    'SBP-EPUB-004': ('core', 'error', 'role 与 epub:type 不一致（role 只能按 11.1 的映射表生成）'),
}

STRUCT = {'section', 'header', 'h1', 'h2', 'h3', 'h4', 'aside'}
BLOCK = {'p', 'blockquote', 'figure', 'figcaption', 'ul', 'ol', 'li', 'dl', 'dt', 'dd', 'pre', 'hr', 'address',
         'table', 'caption', 'colgroup', 'col', 'thead', 'tbody', 'tfoot', 'tr', 'th', 'td', 'div'}
INLINE = {'a', 'b', 'i', 'em', 'strong', 'cite', 'q', 'abbr', 'dfn', 'code', 'kbd', 'samp', 'var', 'sub', 'sup',
          'small', 's', 'mark', 'time', 'bdi', 'span', 'br', 'img', 'ruby', 'rt', 'rp'}
BODY_ELEMENTS = STRUCT | BLOCK | INLINE
HEADINGS = {'h1': 1, 'h2': 2, 'h3': 3, 'h4': 4}
GLOBAL_ATTRS = {'id', 'class', 'lang', XML_LANG, EP_TYPE, 'dir', 'title'}
ELEMENT_ATTRS = {
    'a': {'href'}, 'img': {'src', 'alt', 'width', 'height'}, 'th': {'colspan', 'rowspan', 'scope', 'headers'},
    'td': {'colspan', 'rowspan', 'headers'}, 'ol': {'start', 'reversed', 'type'}, 'li': {'value'},
    'time': {'datetime'}, 'blockquote': {'cite'}, 'q': {'cite'}, 'col': {'span'}, 'colgroup': {'span'},
}
SBP_CLASSES = {'sbp-num', 'sbp-label', 'sbp-byline', 'sbp-affiliation', 'sbp-verse', 'sbp-line', 'sbp-drama',
               'sbp-speech', 'sbp-speaker', 'sbp-direction', 'sbp-original',
               'sbp-indent-1', 'sbp-indent-2', 'sbp-indent-3', 'sbp-keypoint', 'sbp-terms', 'sbp-signature', 'sbp-inferred',
               'sbp-verbatim', 'sbp-labeled'}
BUILDER_CLASSES = {'sbp-autospace', 'sbp-latin'}  # written by the builder only (spec 11)
BUILDER_ID = re.compile(r'^sbp-h\d+$')
ADDRESSABLE = {'h1', 'h2', 'h3', 'h4', 'p', 'li', 'dt', 'dd', 'pre', 'figure', 'table', 'aside'}  # anchors module
RIGHTS = {'status': {'public-domain', 'copyrighted', 'licensed'}, 'distribution': {'public', 'personal'},
          'tdm': {'reserved', 'allowed'}, 'license': None, 'holder': None, 'tdm_policy': None}
# epub:type -> DPUB-ARIA role (spec 11.1). doc-endnote and doc-biblioentry are deprecated and never written.
DPUB_ROLE = {'chapter': 'doc-chapter', 'introduction': 'doc-introduction', 'acknowledgments': 'doc-acknowledgments',
             'glossary': 'doc-glossary', 'index': 'doc-index', 'footnote': 'doc-footnote',
             'noteref': 'doc-noteref', 'pagebreak': 'doc-pagebreak', 'subtitle': 'doc-subtitle',
             'credit': 'doc-credit', 'epigraph': 'doc-epigraph', 'part': 'doc-part', 'preface': 'doc-preface',
             'foreword': 'doc-foreword', 'appendix': 'doc-appendix', 'bibliography': 'doc-bibliography',
             'endnotes': 'doc-endnotes', 'afterword': 'doc-afterword', 'epilogue': 'doc-epilogue',
             'prologue': 'doc-prologue', 'conclusion': 'doc-conclusion', 'tip': 'doc-tip', 'example': 'doc-example',
             'pullquote': 'doc-pullquote', 'colophon': 'doc-colophon', 'dedication': 'doc-dedication',
             'notice': 'doc-notice'}
ROLE_ON = {'aside': {'doc-footnote', 'doc-tip', 'doc-pullquote', 'doc-example', 'doc-notice'},
           'a': {'doc-noteref'}, 'span': {'doc-pagebreak', 'doc-subtitle', 'doc-credit'},
           'p': {'doc-subtitle', 'doc-credit'}, 'blockquote': {'doc-epigraph', 'doc-pullquote'},
           'div': {'doc-example'}}
SECTION_NO_ROLE = {'titlepage', 'halftitlepage', 'copyright-page', 'contributors'}
SECTION_ROLE_EXCLUDED = {'doc-footnote', 'doc-noteref', 'doc-pagebreak'}
CODE_LANG = re.compile(r'^language-[a-z0-9+#-]+$')
# title of a document that has no heading of its own (<title>, TOC, pager)
DOC_TYPE_TITLES = {
    'copyright-page': '版权信息', 'dedication': '献词', 'epigraph': '题记', 'foreword': '序', 'preface': '前言',
    'introduction': '引言', 'prologue': '序章', 'epilogue': '尾声', 'afterword': '后记', 'acknowledgments': '致谢',
    'contributors': '作者简介', 'glossary': '术语表', 'bibliography': '参考文献', 'index': '索引',
    'endnotes': '注释', 'appendix': '附录', 'titlepage': '书名页', 'halftitlepage': '书名页', 'colophon': '版本说明',
    'part': '部', 'chapter': '章',
}

NESTED_SECTION_TYPES = {'subchapter', 'example', 'practice', 'practices', 'learning-objectives', 'summary'}
DOC_TYPES = {'titlepage', 'halftitlepage', 'copyright-page', 'dedication', 'epigraph', 'foreword', 'preface',
             'introduction', 'prologue', 'acknowledgments', 'contributors', 'part', 'chapter', 'conclusion',
             'epilogue', 'afterword', 'appendix', 'glossary', 'bibliography', 'endnotes', 'index', 'colophon'}
HEADINGLESS_OK = {'copyright-page', 'dedication', 'epigraph', 'colophon', 'halftitlepage'}
INDEX_TYPES = {'index-entry-list', 'index-entry', 'index-term', 'index-locator', 'index-locator-range',
               'index-locator-list', 'index-xref-preferred', 'index-xref-related', 'index-group', 'index-headnotes'}
TYPES_BY_TAG = {
    'body': {'frontmatter', 'bodymatter', 'backmatter'},
    'aside': {'sidebar', 'tip', 'notice', 'pullquote', 'footnote', 'example'},
    'div': {'example', 'practice'}, 'blockquote': {'epigraph', 'pullquote'}, 'a': {'noteref'},
    'span': {'pagebreak', 'subtitle', 'credit'}, 'p': {'subtitle', 'credit'},
}
NOTE_TYPES = {'footnote', 'endnote'}
NAME_RE = re.compile(r'^[a-z0-9][a-z0-9-]*\.xhtml$')
RESERVED = {'index', 'nav', 'toc', 'cover'}
PRODUCTION_INFO = re.compile(r'PDF\s*第?\s*\d+\s*页|原PDF|原页|源页|source page', re.I)
PAGE_LABEL = re.compile(r'^(?:[0-9]+[a-z]?|[ivxlcdm]+|[A-Z]{0,2}-?[0-9]+)$', re.I)
OCR_LEAK = re.compile(r"\{'(?:bbox|content|type|block_type)'\s*:|\{\"(?:bbox|content)\"\s*:")
IDEO_SPACE = re.compile(rf'(?<=[^\s\u3000])\u3000+(?=[^\s\u3000])')
SENTENCE_END = re.compile(r'[。！？…”’」』）)\].!?:：;；—\-]$')
CONTROL_WORDS = ('本页注', '返回正文', '回到正文', '返回注号', '原页对照', '返回原文', '↩')
HAN = r'㐀-䶿一-鿿豈-﫿'
ZH_PUNCT = r'　-〿！-／：-＠［-｀｛-･“”‘’—…·'
ZH001 = re.compile(rf'(?<=[{HAN}{ZH_PUNCT}])[ \t]+(?=\S)|(?<=\S)[ \t]+(?=[{HAN}{ZH_PUNCT}])')
ZH002 = re.compile(rf'(?<=[{HAN}])[,;:?!()]|[,;:?!(](?=[{HAN}])')
ZH003 = re.compile(rf'(?<=[{HAN}])["\']|["\'](?=[{HAN}])')
ZH004 = re.compile(r'\.\.\.|。。。|(?<!-)--(?!-)')
TEXT_EXCLUDE = {'code', 'kbd', 'samp', 'pre'}
INLINE_ONLY = {'p', 'h1', 'h2', 'h3', 'h4', 'dt', 'caption'}
ALT_PLACEHOLDER = re.compile(r'^\s*(?:原书|本书)?(?:插图|图片|图像|配图|示意图|谱例|公式|记号|图|或|、|\s)+\s*$'
                             r'|^\s*(?:image|img|figure|picture|illustration|photo)\s*\d*\s*$', re.I)
ALT_FOLIO = re.compile(r'^\s*\d{1,4}\s+\S|\S\s+\d{1,4}\s*$')
LIST_LABEL = re.compile(r'^\s*(?:[（(]\s*(\d+|[a-zA-Z])\s*[）)]|(\d+|[a-zA-Z]|[ivxIVX]+)\s*[.．、)）](?!\d))')
ZH006 = re.compile(r'（[^（）()]*\)|\([^（）()]*）')  # a bracket pair with mixed widths
TEXT_BLOCKS = {'p', 'li', 'dt', 'dd', 'h1', 'h2', 'h3', 'h4', 'figcaption', 'caption', 'td', 'th', 'address'}


def local(el):
    return etree.QName(el).localname if isinstance(el.tag, str) else None


def ns(el):
    return etree.QName(el).namespace if isinstance(el.tag, str) else None


def types(el):
    return (el.get(EP_TYPE) or '').split()


def expected_role(el):
    """The DPUB-ARIA role the builder writes for this element (spec 11.1), or None."""
    tag = local(el)
    for t in types(el):
        role = DPUB_ROLE.get(t)
        if not role:
            continue
        if tag == 'section':
            if t not in SECTION_NO_ROLE and role not in SECTION_ROLE_EXCLUDED:
                return role
        elif role in ROLE_ON.get(tag, ()):
            return role
    return None


def modules_from_level(level):
    """[sbp] level of SBP 0.6 and earlier: 2 meant the Chinese layer, 3 added accessibility."""
    return (['zh'] if level >= 2 else []) + (['a11y'] if level >= 3 else [])


# ---------- SBP EPUB -> SBP source (inverse of the builder, spec 11.2) ----------
def _drop_keep_text(el, text=''):
    parent, prev = el.getparent(), el.getprevious()
    text += el.tail or ''
    if prev is not None:
        prev.tail = (prev.tail or '') + text
    else:
        parent.text = (parent.text or '') + text
    parent.remove(el)


def strip_builder_nodes(root, name='', notes=None):
    """Remove what the builder added to a content document: style links, spacing spans, roles, heading ids."""
    head = root.find(f'{{{XH}}}head')
    if head is not None:
        for link in head.findall(f'{{{XH}}}link'):
            if (link.get('rel') or '').lower() == 'stylesheet':
                head.remove(link)
    for el in list(root.iter(f'{{{XH}}}span')):
        cls = (el.get('class') or '').split()
        if 'sbp-autospace' in cls:
            _drop_keep_text(el)
        elif 'sbp-latin' in cls and not len(el):
            _drop_keep_text(el, el.text or '')
    body = root.find(f'{{{XH}}}body')
    for el in (body.iter() if body is not None else ()):
        if not isinstance(el.tag, str) or ns(el) in FOREIGN_NS:
            continue
        role, want = el.attrib.pop('role', None), expected_role(el)
        if role != want and notes is not None and el is not body:
            notes.append(('SBP-EPUB-004', name, f'{local(el)}[{el.get(EP_TYPE) or ""}] role={role}，应为 {want}'))
        if 'pagebreak' in types(el):
            el.attrib.pop('aria-label', None)
        if local(el) in HEADINGS and BUILDER_ID.match(el.get('id') or ''):
            del el.attrib['id']
    return root


def source_from_epub(epub, dest):
    """Rebuild the SBP source directory of an SBP EPUB in dest. Returns [(rule, file, detail)] found on the way."""
    notes = []
    epub, dest = Path(epub), Path(dest)

    def safe(href):
        return bool(href) and not posixpath.isabs(href) and '..' not in href.split('/') and ':' not in href

    with zipfile.ZipFile(epub) as z:
        names = set(z.namelist())
        try:
            cont = etree.fromstring(z.read('META-INF/container.xml'))
            opf_path = cont.find('.//{urn:oasis:names:tc:opendocument:xmlns:container}rootfile').get('full-path')
            opf = etree.fromstring(z.read(opf_path))
        except (KeyError, AttributeError, etree.XMLSyntaxError) as e:
            return [('SBP-EPUB-001', epub.name, f'无法读取包文档：{e}')]
        base = posixpath.dirname(opf_path)
        opf_name = posixpath.basename(opf_path)

        def member(href):
            return posixpath.normpath(posixpath.join(base, href))

        for f in ('book.toml', 'corrections.toml'):
            if f'META-INF/sbp/{f}' in names:
                (dest / f).write_bytes(z.read(f'META-INF/sbp/{f}'))
        if not (dest / 'book.toml').exists():
            return [('SBP-EPUB-001', 'META-INF/sbp/book.toml', '文件不存在')]
        try:
            book = tomllib.loads((dest / 'book.toml').read_text(encoding='utf-8')).get('book', {})
        except tomllib.TOMLDecodeError as e:
            return [('SBP-EPUB-001', 'META-INF/sbp/book.toml', str(e))]
        if not any(m.get('property') == 'sbp:version' for m in opf.iter(f'{{{OPF_NS}}}meta')) \
                or SBP_PREFIX not in (opf.get('prefix') or ''):
            notes.append(('SBP-EPUB-001', opf_name, '缺少 sbp:version 或 sbp 前缀声明'))
        items = {i.get('id'): i for i in opf.iter(f'{{{OPF_NS}}}item')}
        for i in items.values():
            href = i.get('href') or ''
            if {'scripted', 'remote-resources'} & set((i.get('properties') or '').split()) \
                    or re.match(r'^[a-z][a-z0-9+.-]*:', href, re.I):
                notes.append(('SBP-EPUB-003', href, i.get('properties') or '远程资源'))
        spine = [items[r.get('idref')].get('href') for r in opf.iter(f'{{{OPF_NS}}}itemref') if r.get('idref') in items]
        if spine != list(book.get('spine', [])):
            notes.append(('SBP-EPUB-002', opf_name, f'OPF {len(spine)} 个文档，book.toml {len(book.get("spine", []))} 个'))
        for href in spine:
            if not safe(href) or member(href) not in names:
                continue  # SBP-PKG-002 reports the missing document
            raw = z.read(member(href))
            out = dest / href
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                root = strip_builder_nodes(etree.fromstring(raw), href, notes)
                out.write_bytes(etree.tostring(root, xml_declaration=True, encoding='utf-8'))
            except etree.XMLSyntaxError:
                out.write_bytes(raw)  # SBP-DOC-001 reports it
        img_base = member('images') + '/'
        for n in names:
            rel = n[len(img_base):]
            if n.startswith(img_base) and rel and not n.endswith('/') and safe(rel):
                out = dest / 'images' / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(z.read(n))
        cover = book.get('cover')
        if cover and safe(cover):
            packed = member('cover' + Path(cover).suffix.lower())
            if packed in names:
                (dest / cover).write_bytes(z.read(packed))
    return notes


class Linter:
    def __init__(self, src, modules=None, level=None):
        if isinstance(modules, int):  # Linter(src, level) of SBP 0.6
            modules, level = None, modules
        self.src = Path(src)
        self.modules = list(modules) if modules is not None else (modules_from_level(level) if level is not None else None)
        self.findings = []
        self.allow = []

    def add(self, rule, file, el=None, detail=''):
        module, sev, msg = RULES[rule]
        if module != 'core' and self.modules is not None and module not in self.modules:
            return
        for a in self.allow:
            if a.get('rule') == rule and a.get('file') in (None, file):
                return
        f = {'rule': rule, 'severity': sev, 'module': module, 'message': msg, 'file': file}
        if el is not None:
            f['line'] = el.sourceline
            f['path'] = el.getroottree().getpath(el)
        if detail:
            f['detail'] = detail[:160]
        self.findings.append(f)

    # ---------- package ----------
    def run(self):
        if not self.src.is_file():
            return self._run([])
        with tempfile.TemporaryDirectory() as tmp:  # an SBP EPUB: check the source it carries
            epub_notes = source_from_epub(self.src, tmp)
            self.src = Path(tmp)
            return self._run(epub_notes)

    def _run(self, epub_notes):
        meta_path = self.src / 'book.toml'
        if not meta_path.exists():
            for rule, file, detail in epub_notes:
                self.add(rule, file, detail=detail)
            if not epub_notes:
                self.add('SBP-PKG-001', 'book.toml', detail='文件不存在')
            return self.findings
        meta = tomllib.loads(meta_path.read_text(encoding='utf-8'))
        self.allow = meta.get('lint', {}).get('allow', [])
        sbp = meta.get('sbp', {})
        declared = sbp['modules'] if isinstance(sbp.get('modules'), list) else modules_from_level(int(sbp.get('level', 1)))
        if self.modules is None:
            self.modules = [m for m in declared if m in MODULES]
        for m in declared:
            if m not in MODULES:
                self.add('SBP-PKG-010', 'book.toml', detail=f'sbp.modules 中的 {m}')
        for rule, file, detail in epub_notes:
            self.add(rule, file, detail=detail)
        self.check_rights(meta.get('rights'))
        book = meta.get('book', {})
        for key in ('title', 'language', 'creators', 'spine'):
            if not book.get(key):
                self.add('SBP-PKG-001', 'book.toml', detail=f'缺少 book.{key}')
        if not sbp.get('version'):
            self.add('SBP-PKG-001', 'book.toml', detail='缺少 sbp.version')
        self.check_bibliographic(book)
        spine = book.get('spine', [])
        docs = {}
        for name in spine:
            if not NAME_RE.match(name) or name.rsplit('.', 1)[0] in RESERVED:
                self.add('SBP-PKG-003', name, detail=name)
            p = self.src / name
            if not p.exists():
                self.add('SBP-PKG-002', name)
                continue
            try:
                docs[name] = etree.parse(str(p))
            except etree.XMLSyntaxError as e:
                self.add('SBP-DOC-001', name, detail=str(e))
        for p in self.src.glob('*.xhtml'):
            if p.name not in spine:
                self.add('SBP-PKG-006', p.name)
        corr = self.src / 'corrections.toml'
        if corr.exists():
            try:
                items = tomllib.loads(corr.read_text(encoding='utf-8')).get('correction', [])
                for k, c in enumerate(items, 1):
                    need = ('action', 'target', 'basis') if c.get('kind') == 'structure' else ('original', 'corrected', 'basis')
                    if not all(c.get(f) is not None for f in need):
                        self.add('SBP-PKG-007', 'corrections.toml', detail=f'第 {k} 条缺少字段')
            except tomllib.TOMLDecodeError as e:
                self.add('SBP-PKG-007', 'corrections.toml', detail=str(e))
        for k in meta.get('conversion', {}).get('unreviewed', []):
            self.add('SBP-SRC-001', 'book.toml', detail=k)
        if 'conversion' in meta and not meta['conversion'].get('input_sha256'):
            self.add('SBP-SRC-005', 'book.toml')
        self.book_title = book.get('title', '')
        self.docs = docs
        self.ids = {n: {el.get('id') for el in t.iter() if isinstance(el.tag, str) and el.get('id')}
                    for n, t in docs.items()}
        self.doc_type = {}
        self.used_images = set()
        self.noterefs = defaultdict(set)   # (file, id) of note -> referencing files
        self.notes = {}
        for name, tree in docs.items():
            self.check_doc(name, tree)
        for name, tree in docs.items():
            self.check_links(name, tree)
        seen_titles = defaultdict(list)
        for name, tree in docs.items():
            top = tree.find(f'{{{XH}}}body/{{{XH}}}section')
            h = self.own_heading(top) if top is not None else None
            if h is not None:
                seen_titles[' '.join(h.xpath('string()').split())].append(name)
        for t, names in seen_titles.items():
            if t and len(names) > 1:
                self.add('SBP-STR-007', names[1], detail=f'{t}：{", ".join(names[:4])}')
        for key, el in self.notes.items():
            if key not in self.noterefs:
                self.add('SBP-NOTE-002', key[0], el, detail=key[1])
        img_dir = self.src / 'images'
        if img_dir.exists():
            seen = Counter(p.name.lower() for p in img_dir.rglob('*') if p.is_file())
            for n, c in seen.items():
                if c > 1:
                    self.add('SBP-PKG-003', 'images/', detail=f'大小写冲突：{n}')
            for p in img_dir.rglob('*'):
                if p.is_file() and p.resolve() not in self.used_images:
                    self.add('SBP-PKG-005', p.relative_to(self.src).as_posix())
        return self.findings

    def check_rights(self, rights):
        if rights is None:
            return
        if not isinstance(rights, dict):
            self.add('SBP-PKG-010', 'book.toml', detail='[rights] 不是表')
            return
        for k, v in rights.items():
            if k not in RIGHTS:
                self.add('SBP-PKG-010', 'book.toml', detail=f'rights.{k} 不是规定的字段')
            elif RIGHTS[k] is not None and v not in RIGHTS[k]:
                self.add('SBP-PKG-010', 'book.toml', detail=f'rights.{k} = {v}')
        if rights.get('status') == 'licensed' and not rights.get('license'):
            self.add('SBP-PKG-010', 'book.toml', detail='rights.status = licensed 时需要 rights.license')
        if rights.get('tdm_policy') and not re.match(r'^https?://\S+$', str(rights['tdm_policy'])):
            self.add('SBP-PKG-010', 'book.toml', detail='rights.tdm_policy 不是 http(s) 网址')

    def check_bibliographic(self, book):
        missing = [k for k in ('publisher', 'date', 'identifier', 'description', 'category', 'cover') if not book.get(k)]
        if missing:
            self.add('SBP-PKG-008', 'book.toml', detail='缺少 ' + '、'.join(missing))
        cover = book.get('cover')
        if cover and (not (self.src / cover).is_file() or Path(cover).suffix.lower() not in ('.jpg', '.jpeg', '.png')):
            self.add('SBP-PKG-009', 'book.toml', detail=f'cover = {cover}')
        cat = book.get('category')
        tsv = Path(__file__).resolve().parents[1] / 'spec' / 'categories.tsv'
        if cat and tsv.is_file():
            names = set()
            for line in tsv.read_text(encoding='utf-8').splitlines()[1:]:
                _, top, sub = line.split('	')
                names.add(f'{top} / {sub}' if sub else top)
            if cat not in names:
                self.add('SBP-PKG-009', 'book.toml', detail=f'category = {cat}')

    # ---------- document ----------
    def check_doc(self, name, tree):
        root = tree.getroot()
        if local(root) != 'html' or ns(root) != XH or not (root.get('lang') or root.get(XML_LANG)):
            self.add('SBP-DOC-002', name, root)
        head = root.find(f'{{{XH}}}head')
        body = root.find(f'{{{XH}}}body')
        if head is not None:
            for el in head:
                if isinstance(el.tag, str) and local(el) not in ('meta', 'title'):
                    self.add('SBP-DOC-003', name, el, detail=local(el))
        if body is None:
            self.add('SBP-DOC-004', name, root)
            return
        kids = [c for c in body if isinstance(c.tag, str)]
        top = kids[0] if len(kids) == 1 and local(kids[0]) == 'section' else None
        if top is None:
            self.add('SBP-DOC-004', name, body, detail=' '.join(local(c) for c in kids))
        dtype = [t for t in types(top) if t in DOC_TYPES] if top is not None else []
        if top is not None and not dtype:
            self.add('SBP-DOC-005', name, top, detail=top.get(EP_TYPE) or '')
        self.doc_type[name] = dtype[0] if dtype else None
        for t in types(body):
            if t not in TYPES_BY_TAG['body']:
                self.add('SBP-ELM-009', name, body, detail=t)
        seen_ids = Counter()
        for el in body.iter():
            if not isinstance(el.tag, str) or el is body:
                continue
            if ns(el) in FOREIGN_NS:
                continue  # MathML / SVG subtrees are checked by epubcheck
            tag = local(el)
            if el.get('id'):
                seen_ids[el.get('id')] += 1
            self.check_element(name, el, tag, top)
        for i, c in seen_ids.items():
            if c > 1:
                self.add('SBP-STR-004', name, detail=i)
        for sec in body.iter(f'{{{XH}}}section'):
            self.check_section(name, sec)
        self.check_label_runs(name, body)
        for h in body.iter(*(f'{{{XH}}}{t}' for t in HEADINGS)):
            owner = next((a for a in h.iterancestors() if local(a) in
                          ('section', 'aside', 'figure', 'blockquote', 'table', 'li', 'dd')), None)
            if owner is not None and local(owner) == 'section' and h is not self.own_heading(owner):
                self.add('SBP-STR-003', name, h, detail=h.xpath('string()').strip())
        self.check_text(name, body)

    def check_element(self, name, el, tag, top):
        if tag not in BODY_ELEMENTS and tag not in ('math', 'svg'):
            self.add('SBP-ELM-001', name, el, detail=tag)
        if tag == 'svg' and not any(local(a) == 'figure' for a in el.iterancestors()):
            self.add('SBP-ELM-001', name, el, detail='svg 不在 figure 内')
        allowed = GLOBAL_ATTRS | ELEMENT_ATTRS.get(tag, set())
        for attr in el.attrib:
            if attr == 'style':
                self.add('SBP-ELM-002', name, el)
            elif attr == 'role' or attr.startswith('aria-'):
                self.add('SBP-ELM-006', name, el, detail=attr)
            elif attr not in allowed:
                self.add('SBP-ELM-003', name, el, detail=f'{tag}@{etree.QName(attr).localname}')
        if 'class' in el.attrib and not el.get('class').strip():
            self.add('SBP-ELM-012', name, el)
        if tag in ('hr', 'br', 'img') and ((el.text or '').strip() or len(el)):
            self.add('SBP-ELM-013', name, el, detail=(el.text or '').strip()[:20])
        if tag in INLINE_ONLY:
            for d in el.iterdescendants():
                if isinstance(d.tag, str) and ns(d) == XH and local(d) in (BLOCK | STRUCT):
                    self.add('SBP-ELM-011', name, el, detail=f'{tag} > {local(d)}')
                    break
        if tag in ('ol', 'ul'):
            for c in el:
                if isinstance(c.tag, str) and local(c) not in ('li', 'script', 'template'):
                    self.add('SBP-LIST-003', name, c, detail=f'{tag} > {local(c)}')
                    break
        if tag == 'li' and (el.getparent() is None or local(el.getparent()) not in ('ol', 'ul', 'menu')):
            self.add('SBP-LIST-003', name, el, detail=f'{local(el.getparent()) if el.getparent() is not None else "?"} > li')
        if tag == 'li' and el.getparent() is not None and local(el.getparent()) == 'ol' \
                and 'sbp-labeled' not in (el.getparent().get('class') or '').split() \
                and 'endnotes' != self.doc_type.get(name) and LIST_LABEL.match(el.text or ''):
            self.add('SBP-LIST-001', name, el, detail=(el.text or '')[:30])
        if BUILDER_ID.match(el.get('id') or ''):
            self.add('SBP-ELM-010', name, el, detail='id=' + el.get('id'))
        if tag in ADDRESSABLE and not el.get('id') and not any(local(a) == 'table' for a in el.iterancestors()):
            self.add('SBP-ANC-001', name, el, detail=f'{tag}：' + ' '.join(el.xpath('string()').split())[:30])
        for c in (el.get('class') or '').split():
            if c in BUILDER_CLASSES:
                self.add('SBP-ELM-010', name, el, detail=c)
            elif c not in SBP_CLASSES and not c.startswith('x-') and not (tag == 'code' and CODE_LANG.match(c)):
                self.add('SBP-ELM-004', name, el, detail=c)
        if 'sbp-inferred' in (el.get('class') or '').split():
            self.add('SBP-SRC-004', name, el, detail=el.xpath('string()').strip())
        if tag in ('div', 'span') and not (el.get('class') or el.get(EP_TYPE) or el.get('id')
                                            or el.get('lang') or el.get(XML_LANG)):
            self.add('SBP-ELM-005', name, el)
        if tag in ('p', 'li', 'dt', 'dd', 'h1', 'h2', 'h3', 'h4', 'figcaption') and \
                not el.xpath('string()').strip() and not el.xpath('.//*[local-name()="img" or local-name()="math"]'):
            self.add('SBP-ELM-007', name, el)
        if tag == 'br' and not any(local(a) in ('address', 'td', 'th') or 'sbp-verse' in (a.get('class') or '')
                                   for a in el.iterancestors()):
            self.add('SBP-ELM-008', name, el)
        for t in types(el):
            self.check_type(name, el, tag, t, top)
        if tag == 'span' and 'pagebreak' in types(el):
            if len(el) or (el.text or '').strip() or not el.get('id') or not el.get('title'):
                self.add('SBP-CTL-002', name, el)
            elif not PAGE_LABEL.match(el.get('title')):
                self.add('SBP-CTL-004', name, el, detail=el.get('title'))
        for attr in ('alt', 'title'):
            v = el.get(attr)
            if v and PRODUCTION_INFO.search(v) and not (tag == 'span' and 'pagebreak' in types(el)):
                self.add('SBP-CTL-005', name, el, detail=f'{attr}={v}')
        if tag == 'aside' and not types(el):
            self.add('SBP-STR-006', name, el)
        if tag == 'img':
            alt = el.get('alt')
            if alt is None:
                self.add('SBP-FIG-001', name, el, detail=el.get('src') or '')
            elif alt.strip() and (ALT_PLACEHOLDER.match(alt) or (self.book_title and self.book_title[:6] in alt
                                                                 and ALT_FOLIO.search(alt))):
                self.add('SBP-FIG-005', name, el, detail=f'{alt}（{el.get("src") or ""}）')
            if alt is not None and not alt.strip():
                fig = next((a for a in el.iterancestors() if local(a) == 'figure'), None)
                if fig is None or not any(local(c) == 'figcaption' for c in fig):
                    self.add('SBP-A11Y-001', name, el, detail=el.get('src') or '')
            src = el.get('src')
            if src:
                p = (self.src / name).parent.joinpath(src).resolve()
                if not p.exists():
                    self.add('SBP-PKG-004', name, el, detail=src)
                self.used_images.add(p)
        if tag == 'figure':
            caps = [c for c in el if local(c) == 'figcaption']
            kids = [c for c in el if isinstance(c.tag, str)]
            if len(caps) > 1 or (caps and caps[0] is not kids[0] and caps[0] is not kids[-1]):
                self.add('SBP-FIG-002', name, el)
            if not el.xpath('.//*[local-name()="img" or local-name()="svg" or local-name()="math" '
                            'or local-name()="table" or local-name()="pre"]'):
                self.add('SBP-FIG-004', name, el)
        if tag == 'table':
            kids = [c for c in el if isinstance(c.tag, str)]
            caps = [c for c in kids if local(c) == 'caption']
            if caps and caps[0] is not kids[0]:
                self.add('SBP-FIG-003', name, el)
            if not el.xpath('.//*[local-name()="th"]'):
                self.add('SBP-A11Y-002', name, el)
        if tag in ('aside', 'li') and set(types(el)) & NOTE_TYPES and el.get('id'):
            self.notes[(name, el.get('id'))] = el
        if 'endnote' in types(el) and not (tag == 'li' and self.doc_type.get(name) == 'endnotes'
                                            and any(local(a) == 'ol' for a in el.iterancestors())):
            self.add('SBP-NOTE-004', name, el, detail=f'{tag}[endnote]')

    def check_type(self, name, el, tag, t, top):
        if self.doc_type.get(name) == 'index' and t in INDEX_TYPES:
            return
        if tag == 'section':
            ok = (t in DOC_TYPES) if el is top else t in NESTED_SECTION_TYPES
        elif tag == 'li':
            ok = t == 'endnote'
        else:
            ok = t in TYPES_BY_TAG.get(tag, set())
        if not ok:
            self.add('SBP-ELM-009', name, el, detail=f'{tag}[{t}]')

    @staticmethod
    def own_heading(sec):
        kids = [c for c in sec if isinstance(c.tag, str)]
        if not kids:
            return None
        first = kids[0]
        if local(first) in HEADINGS:
            return first
        if local(first) == 'header':
            return next((c for c in first if local(c) in HEADINGS), None)
        return None

    def check_section(self, name, sec):
        depth = 1 + sum(1 for a in sec.iterancestors() if local(a) == 'section')
        h = self.own_heading(sec)
        if h is None:
            stype = set(types(sec))
            if not (stype & HEADINGLESS_OK):
                self.add('SBP-STR-001', name, sec)
            return
        if HEADINGS[local(h)] != depth:
            self.add('SBP-STR-002', name, h, detail=f'{local(h)} 位于第 {depth} 层')

    # ---------- links & notes ----------
    def check_links(self, name, tree):
        for a in tree.iter(f'{{{XH}}}a'):
            href = a.get('href')
            is_ref = 'noteref' in types(a)
            if not href:
                if is_ref:
                    self.add('SBP-NOTE-001', name, a)
                continue
            if re.search(r'\.pdf(#|$)|#page=', href, re.I):
                self.add('SBP-CTL-003', name, a, detail=href)
                continue
            if re.match(r'^[a-z][a-z0-9+.-]*:', href, re.I):
                continue
            file, _, frag = href.partition('#')
            file = file or name
            if file not in self.docs:
                self.add('SBP-STR-005', name, a, detail=href)
                continue
            if frag and frag not in self.ids[file]:
                self.add('SBP-STR-005', name, a, detail=href)
                continue
            target = self.docs[file].xpath(f'//*[@id="{frag}"]') if frag else []
            in_note = next((x for x in a.iterancestors() if set(types(x)) & NOTE_TYPES), None)
            if is_ref:
                if not target or not (set(types(target[0])) & NOTE_TYPES):
                    self.add('SBP-NOTE-001', name, a, detail=href)
                else:
                    self.noterefs[(file, frag)].add(name)
            elif in_note is not None and target and 'noteref' in types(target[0]):
                self.add('SBP-NOTE-003', name, a, detail=href)

    # ---------- text ----------
    def check_text(self, name, body):
        for el in body.iter():
            if not isinstance(el.tag, str):
                continue
            text = None
            if local(el) in TEXT_BLOCKS:
                text = self.inline_text(el)
                if any(w in text for w in CONTROL_WORDS):
                    self.add('SBP-CTL-001', name, el, detail=text)
                if OCR_LEAK.search(text):
                    self.add('SBP-SRC-002', name, el, detail=text)
                if local(el) == 'p':
                    self.check_split(name, el, text)
            if 'zh' not in self.modules or text is None or not self.lang(el).startswith('zh'):
                continue
            if self.doc_type.get(name) == 'copyright-page' or any(
                    'sbp-verbatim' in (a.get('class') or '').split() for a in [el, *el.iterancestors()]):
                continue  # 8.1 verbatim zone
            for rule, rx in (('SBP-ZH-001', ZH001), ('SBP-ZH-002', ZH002), ('SBP-ZH-003', ZH003),
                             ('SBP-ZH-004', ZH004), ('SBP-ZH-005', IDEO_SPACE), ('SBP-ZH-006', ZH006)):
                m = rx.search(text)
                if m:
                    s = max(0, m.start() - 12)
                    self.add(rule, name, el, detail=f'{len(rx.findall(text))} 处：…{text[s:m.end() + 12]}…')

    @staticmethod
    def label_value(text):
        m = LIST_LABEL.match(text or '')
        if not m:
            return None
        v = m.group(1) or m.group(2)
        if v.isdigit():
            return ('n', int(v))
        if len(v) == 1 and v.isalpha():
            return ('a', ord(v.lower()) - 96)
        return None

    def check_label_runs(self, name, body):
        """Three or more sibling paragraphs that start 1. 2. 3. (or a. b. c.) are probably a list."""
        for parent in body.iter():
            if not isinstance(parent.tag, str):
                continue
            run, prev = [], None
            for c in list(parent) + [None]:
                v = self.label_value(c.text) if c is not None and isinstance(c.tag, str) and local(c) == 'p' else None
                if v and prev and v[0] == prev[0] and v[1] == prev[1] + 1:
                    run.append(c)
                else:
                    if len(run) >= 3:
                        self.add('SBP-LIST-002', name, run[0], detail=f'{len(run)} 段：' + (run[0].text or '')[:24])
                    run = [c] if v and v[1] == 1 else []
                prev = v if run else None

    def check_split(self, name, el, text):
        """A paragraph that stops mid-sentence right before a page marker and a following paragraph."""
        t = text.rstrip()
        if not t or SENTENCE_END.search(t) or len(t) < 20:
            return
        last = el[-1] if len(el) and not (el[-1].tail or '').strip() else None
        nxt = el.getnext()
        marker = last is not None and 'pagebreak' in types(last)
        while nxt is not None and isinstance(nxt.tag, str) and 'pagebreak' in types(nxt):
            marker = True
            nxt = nxt.getnext()
        if marker and nxt is not None and local(nxt) == 'p':
            self.add('SBP-SRC-003', name, el, detail='…' + t[-24:])

    def inline_text(self, el):
        out = [el.text or '']
        own_lang = self.lang(el)
        for c in el:
            if isinstance(c.tag, str):
                tag = local(c)
                foreign = (c.get('lang') or c.get(XML_LANG) or own_lang)[:2] != own_lang[:2]
                if foreign or tag in TEXT_EXCLUDE or tag in TEXT_BLOCKS or tag in ('ul', 'ol', 'dl', 'table', 'blockquote', 'figure') \
                        or (tag == 'a' and (c.xpath('string()').strip().startswith(('http', 'www.')))) \
                        or ns(c) in FOREIGN_NS:
                    out.append('￼')
                else:
                    out.append(self.inline_text(c))
            out.append(c.tail or '')
        return ''.join(out)

    @staticmethod
    def lang(el):
        for a in [el, *el.iterancestors()]:
            v = a.get('lang') or a.get(XML_LANG)
            if v:
                return v.lower()
        return ''


def report(findings, max_show):
    by_rule = defaultdict(list)
    for f in findings:
        by_rule[f['rule']].append(f)
    errors = sum(1 for f in findings if f['severity'] == 'error')
    warns = sum(1 for f in findings if f['severity'] == 'warning')
    for rule in sorted(by_rule):
        fs = by_rule[rule]
        print(f"{rule} [{fs[0]['severity']}] {fs[0]['message']}：{len(fs)} 处")
        for f in fs[:max_show]:
            loc = f"{f['file']}:{f.get('line', '')}"
            print(f"    {loc}  {f.get('detail', '')}")
    print(f'合计：{errors} error，{warns} warning')
    return errors


def vocab():
    """The vocabulary and rule table as data (spec/vocab.json), for other implementations."""
    def attr(a):
        return {XML_LANG: 'xml:lang', EP_TYPE: 'epub:type'}.get(a, a)

    return {
        'sbp_version': SPEC_VERSION,
        'modules': ['core', *MODULES],
        'elements': {'structure': sorted(STRUCT), 'block': sorted(BLOCK), 'inline': sorted(INLINE),
                     'foreign': ['math', 'svg']},
        'attributes': {'global': sorted(attr(a) for a in GLOBAL_ATTRS),
                       **{k: sorted(v) for k, v in sorted(ELEMENT_ATTRS.items())}},
        'epub_type': {'document': sorted(DOC_TYPES), 'section': sorted(NESTED_SECTION_TYPES),
                      **{k: sorted(v) for k, v in sorted(TYPES_BY_TAG.items())}, 'li': ['endnote'],
                      'index': sorted(INDEX_TYPES)},
        'headingless_documents': sorted(HEADINGLESS_OK),
        'classes': sorted(SBP_CLASSES),
        'builder_classes': sorted(BUILDER_CLASSES),
        'builder_id_pattern': BUILDER_ID.pattern,
        'extension_class_prefix': 'x-',
        'addressable_elements': sorted(ADDRESSABLE),
        'roles': {'by_epub_type': dict(sorted(DPUB_ROLE.items())),
                  'allowed_on': {k: sorted(v) for k, v in sorted(ROLE_ON.items())},
                  'section_without_role': sorted(SECTION_NO_ROLE)},
        'rights': {k: (sorted(v) if v else 'string') for k, v in RIGHTS.items()},
        'rules': [{'id': k, 'module': m, 'severity': sev, 'message': msg} for k, (m, sev, msg) in RULES.items()],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', nargs='?', type=Path, help='SBP source directory or SBP EPUB')
    ap.add_argument('--modules', help='comma separated: zh,a11y,anchors (default: book.toml [sbp] modules)')
    ap.add_argument('--level', type=int, help='SBP 0.6 level: 2 = zh, 3 = zh,a11y')
    ap.add_argument('--json', type=Path)
    ap.add_argument('--max-show', type=int, default=5)
    ap.add_argument('--list-rules', action='store_true')
    ap.add_argument('--dump-vocab', action='store_true')
    a = ap.parse_args()
    if a.list_rules:
        print('| 规则 | 模块 | 严重程度 | 内容 |\n| --- | --- | --- | --- |')
        for k, (module, sev, msg) in RULES.items():
            print(f'| <a id="{k}"></a>{k} | {module} | {sev} | {msg} |')
        return 0
    if a.dump_vocab:
        print(json.dumps(vocab(), ensure_ascii=False, indent=1))
        return 0
    if a.source is None:
        ap.error('需要 source 目录或 EPUB 文件')
    modules = [m for m in a.modules.split(',') if m] if a.modules is not None else None
    lint = Linter(a.source, modules, a.level)
    findings = lint.run()
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps({'source': str(a.source), 'modules': lint.modules, 'findings': findings},
                                     ensure_ascii=False, indent=1), encoding='utf-8')
    errors = report(findings, a.max_show)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
