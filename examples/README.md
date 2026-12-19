# 示例

## minimal：最小示例书

一本为演示规范而写的两章小书（原创内容，CC BY 4.0），声明核心加 `zh`、`a11y`、`anchors` 三个模块，lint 结果是 0 error、0 warning。它同时是一致性样例（[`tests/conformance/cases.toml`](../tests/conformance/cases.toml)）的基准。

| 路径 | 内容 |
| --- | --- |
| [`minimal/source/`](minimal/source/) | SBP 源：`book.toml`、5 个内容文档、封面和一张图 |
| [`minimal/sbp-example.epub`](minimal/sbp-example.epub) | 由源构建的 SBP EPUB，epubcheck 0 fatal、0 error、0 warning |
| [`minimal/units.jsonl`](minimal/units.jsonl) | 内容单元（规范第 12 节），每行一个 |

重新生成：

```bash
python tools/sbp_lint.py examples/minimal/source
python tools/sbp_build.py examples/minimal/source --format epub --epub examples/minimal/sbp-example.epub --check
python tools/sbp_lint.py examples/minimal/sbp-example.epub
python tools/sbp_text.py examples/minimal/sbp-example.epub --out examples/minimal/units.jsonl
```

源文件中用到的结构：书名页与版权页、章与节、题词、脚注与尾注、页码锚点、有序列表、表格、图与图注、诗行、代码、提示框、术语表、带 `lang` 的外文片段。
