# Semantic Book Profile（SBP）· 严格语义书籍规范

SBP 是 EPUB 3 的一个严格子集，外加一套可机器检查的规则和一条 AI 辅助的规范化流水线。它只规定书的**语义结构**：每段文字是什么角色（章、节、专栏、注释、图注、诗行……）；视觉表现交给可替换的主题，打包交给构建器。中文优先，规则可扩展到其他语言。

> English summary: SBP is a strict profile of EPUB 3 for reflowable books, with numbered, machine-checkable rules (`sbp-lint`), a CJK typography layer (GB/T 15834, clreq), and a conversion pipeline in which an AI decides what each publisher class *means* (written down as a reviewable map file) while deterministic code does everything else. One SBP source builds both an HTML reading edition and an EPUB that passes epubcheck with zero warnings.

## 为什么要有它

很多本地 EPUB 的样式和结构都很差：出版社导出的 `<span class="calibre12">`、OCR 留下的页码和半角标点、用 `br` 撑出来的空行、被换页切成两段的段落。EPUB 格式本身的上限很高，问题出在制作链路和缺少约束：epubcheck 只证明文件合法，不证明语义正确。

AI 已经能可靠地识别结构，但它的输出不稳定。SBP 提供一个**可验证的目标格式**：AI 负责判断，规则负责检查，判断结果写成可审阅的映射表。

## 组成

| 目录 | 内容 |
| --- | --- |
| [`spec/SBP_SPEC.md`](spec/SBP_SPEC.md) | 规范 v0.6.1：源目录、元素与属性白名单、`epub:type` 与 `sbp-*` 词表、结构、注释、中文排版层、来源遗留与转换复核、原样保留区、书目元数据、60 条编号规则 |
| [`spec/RATIONALE.md`](spec/RATIONALE.md) | 设计理由、决策记录、相关工作、试点结果 |
| [`spec/PIPELINE.md`](spec/PIPELINE.md) | 转换、检查、构建工具与映射表格式 |
| [`tools/`](tools/) | `sbp_lint.py` 检查；`sbp_from_epub.py` 转换；`sbp_build.py` 构建 HTML 与 EPUB；`sbp_convert.py` 转换库 |
| [`templates/`](templates/) | 参考主题与 HTML 阅读器外壳 |
| [`maps/`](maps/) | 映射表：古登堡共用规则与两本示范书 |
| [`examples/`](examples/) | 公版示范书《吶喊》与 *Frankenstein*：SBP 源、EPUB、HTML 阅读版、清洗前后对照 |

## 快速开始

需要 Python 3.11+ 和 lxml；构建时检查 EPUB 需要 Java 与 [epubcheck](https://github.com/w3c/epubcheck)。

```bash
pip install -r requirements.txt

# 1. 转换：EPUB → SBP 源（映射表默认 maps/<id>.sbp-map.toml，可以没有）
python tools/sbp_from_epub.py book.epub --id my-book

# 2. 检查：error 必须为 0
python tools/sbp_lint.py work/my-book/source

# 3. 构建：HTML 阅读版 + EPUB，并跑 epubcheck
SBP_EPUBCHECK=/path/to/epubcheck.jar python tools/sbp_build.py work/my-book/source --check
```

`python tools/sbp_lint.py --list-rules` 列出全部规则。

## 一致性等级

| 等级 | 范围 |
| --- | --- |
| L0 | XML 良构；打包后通过 epubcheck |
| L1 | 结构：白名单、语义词表、标题层级、注释模型、禁止制作控件 |
| L2 | 中文排版：全角标点、中西文之间不写空格（间距由构建器生成）、引号与省略号 |
| L3 | 无障碍：EPUB Accessibility 1.2（DAISY Ace 检查） |

## 试点结果

规范和工具在 8 本来源各异的书上试用（出版社 EPUB、古登堡纯文本与 HTML 版、OCR 自制书、MOBI 转 EPUB）。8 本全部达到 L2，EPUB 全部 epubcheck 0 warning。lint 还查出了原成品中一直没被发现的缺陷，例如一本 OCR 自制书把 `{'bbox': …, 'content': …}` 这样的 OCR 原始数据写进了正文 78 处，3 本书共有 527 处段落在原书换页处被切成两段。v0.5 根据这些结果修订：转换时删掉的 class 必须复核，文字修正随源文件记录在 `corrections.toml`，推断出的位置用 `sbp-inferred` 标出。详见 [RATIONALE 第 15 节](spec/RATIONALE.md#15-试点结果2026-11-28)。

## 相关工作

- [Standard Ebooks](https://standardebooks.org/manual) 的制作手册与 `se` 工具链：最接近的先例，面向英文公版书，体例以 Chicago Manual of Style 为准。
- W3C [EPUB 3.4](https://www.w3.org/TR/epub-34/)（2026 年候选推荐）、EPUB Accessibility 1.2、DPUB-ARIA、[clreq](https://www.w3.org/TR/clreq/)（中文排版需求）。
- DAISY Ace、epubcheck。

## 状态与参与

工作草案。欢迎通过 issue 讨论：直排、ruby、剧本等文学结构的标记；`text-autospace` 在各 EPUB 阅读器中的实际支持；更多类型来源的映射表。请只提交公版或你有权分享的书。

## 许可

- 规范与文档（`spec/`、各 README）：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 代码、主题与映射表：[MIT](LICENSE)
- `examples/` 中的书籍文本：公版
