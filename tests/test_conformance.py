"""Run the SBP conformance cases (tests/conformance/cases.toml) against tools/sbp_lint.py.

    python -m unittest discover -s tests

The base is examples/minimal/source. Every rule in sbp_lint.RULES needs at least one case.
"""
import shutil
import sys
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import sbp_build as B  # noqa: E402
import sbp_lint as L  # noqa: E402
import sbp_text as T  # noqa: E402

BASE = ROOT / 'examples' / 'minimal' / 'source'
CASES = tomllib.loads((ROOT / 'tests' / 'conformance' / 'cases.toml').read_text(encoding='utf-8'))


def apply_text(text, step, where):
    if step['op'] == 'replace':
        assert text.count(step['find']) == 1, f"{where}: find 出现 {text.count(step['find'])} 次：{step['find']}"
        return text.replace(step['find'], step['with'])
    if step['op'] == 'append':
        i = text.rindex('</section>')
        return text[:i] + step['xml'] + text[i:]
    raise ValueError(step['op'])


def canonical(path):
    """Canonical XML (C14N 2.0) of a document; the DOCTYPE and the XML declaration do not count."""
    return etree.canonicalize(from_file=str(path))


def rules_of(path):
    return {f['rule'] for f in L.Linter(path).run()}


class Conformance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def build(self):
        meta, book, docs = B.load(BASE)
        return B.build_epub(BASE, meta, book, docs, self.dir / 'base.epub')[0]

    def test_base_has_no_findings(self):
        self.assertEqual(L.Linter(BASE).run(), [])

    def test_every_rule_has_a_case(self):
        covered = {c['rule'] for c in CASES['case']} | {c['rule'] for c in CASES['epub_case']}
        self.assertEqual(sorted(set(L.RULES) - covered), [])
        self.assertEqual(sorted(covered - set(L.RULES)), [])

    def test_source_cases(self):
        for n, case in enumerate(CASES['case']):
            with self.subTest(rule=case['rule'], note=case['note']):
                src = self.dir / f'case{n}'
                shutil.copytree(BASE, src)
                for step in case['step']:
                    f = src / step['file']
                    if step['op'] == 'write':
                        f.parent.mkdir(parents=True, exist_ok=True)
                        f.write_text(step['text'], encoding='utf-8', newline='\n')
                    elif step['op'] == 'delete':
                        f.unlink()
                    else:
                        f.write_text(apply_text(f.read_text(encoding='utf-8'), step, case['note']),
                                     encoding='utf-8', newline='\n')
                self.assertIn(case['rule'], rules_of(src))

    def test_epub_is_clean_and_round_trips(self):
        epub = self.build()
        self.assertEqual(L.Linter(epub).run(), [])
        back = self.dir / 'back'
        back.mkdir()
        self.assertEqual(L.source_from_epub(epub, back), [])
        self.assertEqual((back / 'book.toml').read_bytes(), (BASE / 'book.toml').read_bytes())
        for name in tomllib.loads((BASE / 'book.toml').read_text(encoding='utf-8'))['book']['spine']:
            self.assertEqual(canonical(back / name), canonical(BASE / name), name)
        for img in (BASE / 'images').iterdir():
            self.assertEqual((back / 'images' / img.name).read_bytes(), img.read_bytes())
        self.assertEqual(list(T.units(back)), list(T.units(BASE)))

    def test_schemas_accept_the_example(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest('jsonschema 未安装')
        import json
        schemas = ROOT / 'spec' / 'schema'
        for f in schemas.glob('*.schema.json'):
            jsonschema.Draft202012Validator.check_schema(json.loads(f.read_text(encoding='utf-8')))
        book = jsonschema.Draft202012Validator(json.loads((schemas / 'book.schema.json').read_text(encoding='utf-8')))
        data = tomllib.loads((BASE / 'book.toml').read_text(encoding='utf-8'))
        self.assertEqual([e.message for e in book.iter_errors(data)], [])
        data['rights']['tdm'] = 'maybe'
        self.assertTrue(list(book.iter_errors(data)))

    def test_vocab_matches_the_linter(self):
        import json
        self.assertEqual(json.loads((ROOT / 'spec' / 'vocab.json').read_text(encoding='utf-8')), L.vocab())

    def test_rule_table_matches_the_linter(self):
        spec = (ROOT / 'spec' / 'SBP_SPEC.md').read_text(encoding='utf-8')
        for rule, (module, severity, message) in L.RULES.items():
            self.assertIn(f'| <a id="{rule}"></a>{rule} | {module} | {severity} | {message} |', spec)

    def test_epub_cases(self):
        base = self.build()
        for n, case in enumerate(CASES['epub_case']):
            with self.subTest(rule=case['rule'], note=case['note']):
                out = self.dir / f'case{n}.epub'
                steps = {s['file']: s for s in case['step']}
                with zipfile.ZipFile(base) as zin, zipfile.ZipFile(out, 'w') as zout:
                    for item in zin.infolist():
                        data, step = zin.read(item.filename), steps.get(item.filename)
                        if step and step['op'] == 'delete':
                            continue
                        if step:
                            data = apply_text(data.decode('utf-8'), step, case['note']).encode('utf-8')
                        zout.writestr(item, data)
                self.assertIn(case['rule'], rules_of(out))


if __name__ == '__main__':
    unittest.main()
