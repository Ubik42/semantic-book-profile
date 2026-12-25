# Semantic Book Profile（SBP）· 严格语义书籍规范

**在 AI 时代，电子书需要更进一步的格式。** SBP 是建立在 EPUB 3 之上的严格规范：每段文字都必须写明自己的角色（章、节、注释、图注、诗行……），70 条编号规则由 `sbp-lint` 自动检查。AI 负责把杂乱的电子书判断成这种结构，程序负责验证和构建。同一份 SBP 源同时生成 HTML 阅读版和通过 epubcheck 的 EPUB；这份 EPUB 自带 SBP 声明，任何人都可以用同一套规则检查它，并从中取出带角色、章节路径、页码和稳定地址的内容单元。中文优先，规则可扩展到其他语言。

> **English summary:** SBP is a strict, machine-checkable profile on top of EPUB 3 for reflowable books. It defines two conformance targets (a source directory and the EPUB built from it, which round-trips back to the source), 70 numbered rules checked by `sbp-lint`, optional modules (CJK typography per GB/T 15834 and W3C clreq, accessibility, stable anchors), canonical text extraction into content units for retrieval and citation, machine-readable rights and TDM reservation metadata (W3C TDMRep), and an AI-assisted conversion pipeline: an AI decides what each publisher class *means* and writes it down as a reviewable map file; deterministic code does everything else. A language-neutral conformance suite (`tests/conformance/cases.toml`) and vocabulary (`spec/vocab.json`) let other implementations verify themselves.

## 为什么 AI 时代需要更进一步的电子书格式

EPUB 只规定怎么打包、阅读器能不能打开，不规定每段文字是什么。epubcheck 通过只说明文件合法，不说明结构正确。于是大量“合法”的 EPUB 用红色段落冒充标题，用 `<span class="calibre12">` 和成串的 `br` 排版，正文里夹着 OCR 残留和扫描页码。

人读这样的书已经很吃力；程序和 AI 读它，只能看到一堆没有角色的文字：分不清正文和注释，分不清标题和强调。

另一方面，AI 已经能可靠地识别书的结构，但它的输出不稳定，没有目标格式就无法验证。SBP 给出这个目标：

- **对读书的程序**：一本书可以切成内容单元，每个单元带角色、章节路径、印刷页码和地址；从 SBP 源和 SBP EPUB 取到的是同一份文字。
- **对整理书的 AI**：AI 的判断写成可审阅的映射表，结果由规则检查，0 error 才能构建。
- **对交换书的系统**：EPUB 自带 SBP 声明、修正记录和权利声明，收到的一方不需要制作方的工具就能验证。

## 特性

- **两个一致性对象**：SBP 源（目录）与 SBP EPUB。EPUB 去掉构建器生成的节点后与源逐节点相同，`sbp-lint` 可以直接检查 EPUB。
- **70 条编号规则**：每条规则有固定 ID（如 `SBP-NOTE-003`）和一致性样例；规则表与词表有机读版本 [`spec/vocab.json`](spec/vocab.json)。
- **核心加模块**：核心规定元素与属性白名单、`epub:type` 与 `sbp-*` 语义词表、标题层级、注释模型，禁止制作控件和无语义样式；`zh`（中文排版）、`a11y`（无障碍）、`anchors`（稳定锚点）三个模块各自独立声明。
- **规范文本与内容单元**：`sbp_text.py` 把一本书输出成 JSON Lines，供检索、摘要和引用定位使用。
- **稳定锚点**：段落级 `id`，发布后不改指别的内容；`sbp_anchors.py diff` 检查两个版本之间的锚点。
- **权利声明**：版权状态、许可、是否保留文本与数据挖掘的权利，按 W3C TDMRep 写进 EPUB。
- **AI 辅助转换**：AI 只决定“这个 class 是什么”，写进 `maps/<id>.sbp-map.toml`；合并跨页断段、拆分 `br`、归位图注等动作由确定性程序完成。
- **可追溯的修正**：文字修正写入 `corrections.toml` 并随 EPUB 分发，推断出的位置用 `sbp-inferred` 标出，转换时删掉的 class 逐种复核。
- **单一源，两种产物**：HTML 阅读版与 EPUB 语义一致；视觉交给可替换的主题。

## 安装与快速开始（Installation & Quick Start）

需要 Python 3.11+ 和 lxml；构建时检查 EPUB 需要 Java 与 [epubcheck](https://github.com/w3c/epubcheck)。

```bash
pip install -r requirements.txt
```

先看示例：一本两章的小书，源在 [`examples/minimal/source`](examples/minimal/source)。

```bash
python tools/sbp_lint.py examples/minimal/source
```

转换：EPUB → SBP 源（映射表默认 `maps/<id>.sbp-map.toml`，可以没有）。

```bash
python tools/sbp_from_epub.py book.epub --id my-book
```

检查：error 必须为 0。参数可以是源目录，也可以是 SBP EPUB。

```bash
python tools/sbp_lint.py work/my-book/source
```

构建：HTML 阅读版 + EPUB，并运行 epubcheck。

```bash
SBP_EPUBCHECK=/path/to/epubcheck.jar python tools/sbp_build.py work/my-book/source --check
```

取出内容单元（JSON Lines）：

```bash
python tools/sbp_text.py work/my-book/temp/my-book.epub --out units.jsonl
```

`python tools/sbp_lint.py --list-rules` 列出全部规则。

## 试点结果（Results）

规范和工具在 8 本来源各异的书上试用：出版社 EPUB、古登堡纯文本与 HTML 版、OCR 自制书、MOBI 转 EPUB。

| 指标 | 结果 |
| --- | --- |
| lint（核心加 `zh`） | 8 本全部 0 error |
| epubcheck 5.4 | 8 本全部 0 fatal、0 error、0 warning |
| OCR 原始数据写进正文 | 1 本书 78 处（`{'bbox': …, 'content': …}`） |
| 段落在原书换页处被切断 | 3 本书共 527 处 |

这些缺陷在原成品中一直存在，人工通读时没有被发现。试点还说明 0 error 不等于语义完整，v0.5 因此加入了删除复核、修正记录和推断标记。详见 [RATIONALE 第 15 节](spec/RATIONALE.md#15-试点结果2026-11-28)。

## 一致性模块

| 模块 | 范围 |
| --- | --- |
| 核心 | XML 良构、打包后通过 epubcheck；白名单、语义词表、标题层级、注释模型、禁止制作控件、来源遗留与转换复核、SBP EPUB 的包结构 |
| `zh` | 中文排版：全角标点、中西文之间不写空格（间距由构建器生成）、引号与省略号 |
| `a11y` | 无障碍：内容图的文字替代、表头；EPUB Accessibility 1.2（DAISY Ace 检查） |
| `anchors` | 稳定锚点：标题、段落、列表项、图、表、注释都有 `id`，发布后不改指 |

一本书写明版本和模块，例如“SBP 0.7 核心 + zh”。0.6 及以前的 L2 相当于核心加 `zh`。

## 仓库结构

| 目录 | 内容 |
| --- | --- |
| [`spec/SBP_SPEC.md`](spec/SBP_SPEC.md) | 规范 v0.7：一致性对象、源目录、白名单、语义词表、结构与锚点、注释、中文排版层、来源遗留与转换复核、模块与 70 条规则、构建与还原、规范文本与内容单元 |
| [`spec/RATIONALE.md`](spec/RATIONALE.md) | 设计理由、决策记录、相关工作、试点结果 |
| [`spec/PIPELINE.md`](spec/PIPELINE.md) | 转换、检查、构建工具与映射表格式 |
| [`spec/vocab.json`](spec/vocab.json) | 词表、角色映射与规则表的机读版本 |
| [`spec/schema/`](spec/schema/) | `book.toml`、`corrections.toml`、映射表的 JSON Schema |
| [`tools/`](tools/) | `sbp_lint.py` 检查；`sbp_from_epub.py` 转换；`sbp_build.py` 构建 HTML 与 EPUB；`sbp_text.py` 内容单元；`sbp_anchors.py` 锚点；`sbp_convert.py` 转换库；`sbp_cover.py` 封面 |
| [`examples/`](examples/) | 最小示例书：SBP 源、构建出的 EPUB、内容单元 |
| [`tests/`](tests/) | 一致性样例 [`conformance/cases.toml`](tests/conformance/cases.toml)：每条规则至少一个样例，与实现语言无关 |
| [`templates/`](templates/) | 参考主题与 HTML 阅读器外壳 |

## 相关工作

- [Standard Ebooks](https://standardebooks.org/manual) 的制作手册与 `se` 工具链：最接近的先例，面向英文公版书，体例以 Chicago Manual of Style 为准。
- W3C [EPUB 3.4](https://www.w3.org/TR/epub-34/)（2026 年候选推荐）、EPUB Accessibility 1.2、DPUB-ARIA 1.1、[clreq](https://www.w3.org/TR/clreq/)（中文排版需求）。
- W3C [TDMRep](https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/)（文本与数据挖掘权利保留协议）、[EPUB Annotations 1.0](https://www.w3.org/TR/epub-anno-10/)（工作草案）。
- DAISY Ace、epubcheck。

## 状态

工作草案，规范随试点结果修订。版本变化见 [CHANGELOG](CHANGELOG.md)，规则修订见规范第 13 节。仓库只包含公版、原创或有权分享的内容。

## 反馈与贡献

- 缺陷与规则提议：提交 [issue](https://github.com/Ubik42/semantic-book-profile/issues/new/choose)，模板会列出需要的信息。
- 提交改动前请阅读 [贡献指南](CONTRIBUTING.md)；参与即表示同意遵守 [行为准则](CODE_OF_CONDUCT.md)。
- 安全问题按 [安全策略](SECURITY.md) 私下报告。

## 引用

学术或项目中引用 SBP，请使用仓库的 [`CITATION.cff`](CITATION.cff)（GitHub 页面右侧 “Cite this repository”）。

## 许可

- 规范与文档（`spec/`、各 README、`examples/`、`tests/conformance/`）：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 代码与主题：[MIT](LICENSE)
