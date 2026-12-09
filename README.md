# Semantic Book Profile（SBP）· 严格语义书籍规范

**在 AI 时代，电子书需要更进一步的格式。** SBP 是 EPUB 3 的严格子集：每段文字都必须写明自己的角色（章、节、注释、图注、诗行……），60 条编号规则由 `sbp-lint` 自动检查。AI 负责把杂乱的电子书判断成这种结构，程序负责验证和构建。同一份 SBP 源同时生成 HTML 阅读版和通过 epubcheck 的 EPUB。中文优先，规则可扩展到其他语言。

> **English summary:** SBP is a strict, machine-checkable profile of EPUB 3 for reflowable books. It ships an EPUB linter (`sbp-lint`, 60 numbered rules), a CJK typography layer (GB/T 15834, W3C clreq), and an AI-assisted conversion pipeline: an AI decides what each publisher class *means* and writes it down as a reviewable map file; deterministic code does everything else. One semantic source builds both an HTML reading edition and an EPUB that passes epubcheck with zero warnings.

## 为什么 AI 时代需要更进一步的电子书格式

EPUB 只规定怎么打包、阅读器能不能打开，不规定每段文字是什么。epubcheck 通过只说明文件合法，不说明结构正确。于是大量“合法”的 EPUB 用红色段落冒充标题，用 `<span class="calibre12">` 和成串的 `br` 排版，正文里夹着 OCR 残留和扫描页码。

人读这样的书已经很吃力；程序和 AI 读它，只能看到一堆没有角色的文字：分不清正文和注释，分不清标题和强调。

另一方面，AI 已经能可靠地识别书的结构，但它的输出不稳定，没有目标格式就无法验证。SBP 给出这个目标：

- **对读书的程序**：一本书的语义可以被完整读出，每个内容单元都能回溯到原件位置。
- **对整理书的 AI**：AI 的判断写成可审阅的映射表，结果由规则检查，0 error 才能构建。

## 特性

- **EPUB 3 严格子集**：元素与属性白名单、`epub:type` 与 `sbp-*` 语义词表、标题层级、注释模型；禁止制作控件和无语义样式。
- **60 条编号规则**：`sbp-lint` 逐条检查，每条规则有固定 ID（如 `SBP-NOTE-003`）。
- **中文排版层**：全角标点按 GB/T 15834 检查；中西文之间不写空格，间距由构建器生成。
- **AI 辅助转换**：AI 只决定“这个 class 是什么”，写进 `maps/<id>.sbp-map.toml`；合并跨页断段、拆分 `br`、归位图注等动作由确定性程序完成。
- **可追溯的修正**：文字修正写入源目录的 `corrections.toml`，推断出的位置用 `sbp-inferred` 标出，转换时删掉的 class 逐种复核。
- **单一源，两种产物**：HTML 阅读版与 EPUB 语义一致；视觉交给可替换的主题。

## 安装与快速开始（Installation & Quick Start）

需要 Python 3.11+ 和 lxml；构建时检查 EPUB 需要 Java 与 [epubcheck](https://github.com/w3c/epubcheck)。

```bash
pip install -r requirements.txt
```

转换：EPUB → SBP 源（映射表默认 `maps/<id>.sbp-map.toml`，可以没有）。

```bash
python tools/sbp_from_epub.py book.epub --id my-book
```

检查：error 必须为 0。

```bash
python tools/sbp_lint.py work/my-book/source
```

构建：HTML 阅读版 + EPUB，并运行 epubcheck。

```bash
SBP_EPUBCHECK=/path/to/epubcheck.jar python tools/sbp_build.py work/my-book/source --check
```

`python tools/sbp_lint.py --list-rules` 列出全部规则。

## 试点结果（Results）

规范和工具在 8 本来源各异的书上试用：出版社 EPUB、古登堡纯文本与 HTML 版、OCR 自制书、MOBI 转 EPUB。

| 指标 | 结果 |
| --- | --- |
| lint（L2 中文排版级） | 8 本全部 0 error |
| epubcheck 5.4 | 8 本全部 0 fatal、0 error、0 warning |
| OCR 原始数据写进正文 | 1 本书 78 处（`{'bbox': …, 'content': …}`） |
| 段落在原书换页处被切断 | 3 本书共 527 处 |

这些缺陷在原成品中一直存在，人工通读时没有被发现。试点还说明 0 error 不等于语义完整，v0.5 因此加入了删除复核、修正记录和推断标记。详见 [RATIONALE 第 15 节](spec/RATIONALE.md#15-试点结果2026-11-28)。

## 一致性等级

| 等级 | 范围 |
| --- | --- |
| L0 | XML 良构；打包后通过 epubcheck |
| L1 | 结构：白名单、语义词表、标题层级、注释模型、禁止制作控件 |
| L2 | 中文排版：全角标点、中西文之间不写空格（间距由构建器生成）、引号与省略号 |
| L3 | 无障碍：EPUB Accessibility 1.2（DAISY Ace 检查） |

## 仓库结构

| 目录 | 内容 |
| --- | --- |
| [`spec/SBP_SPEC.md`](spec/SBP_SPEC.md) | 规范 v0.6.1：源目录、白名单、语义词表、结构、注释、中文排版层、来源遗留与转换复核、原样保留区、书目元数据、60 条编号规则 |
| [`spec/RATIONALE.md`](spec/RATIONALE.md) | 设计理由、决策记录、相关工作、试点结果 |
| [`spec/PIPELINE.md`](spec/PIPELINE.md) | 转换、检查、构建工具与映射表格式 |
| [`tools/`](tools/) | `sbp_lint.py` 检查；`sbp_from_epub.py` 转换；`sbp_build.py` 构建 HTML 与 EPUB；`sbp_convert.py` 转换库；`sbp_cover.py` 封面 |
| [`templates/`](templates/) | 参考主题与 HTML 阅读器外壳 |

## 相关工作

- [Standard Ebooks](https://standardebooks.org/manual) 的制作手册与 `se` 工具链：最接近的先例，面向英文公版书，体例以 Chicago Manual of Style 为准。
- W3C [EPUB 3.4](https://www.w3.org/TR/epub-34/)（2026 年候选推荐）、EPUB Accessibility 1.2、DPUB-ARIA、[clreq](https://www.w3.org/TR/clreq/)（中文排版需求）。
- DAISY Ace、epubcheck。

## 状态

工作草案，规范随试点结果修订。版本变化见 [CHANGELOG](CHANGELOG.md)，规则修订见规范第 12 节。仓库只包含公版或有权分享的内容。

## 反馈与贡献

- 缺陷与规则提议：提交 [issue](https://github.com/Ubik42/semantic-book-profile/issues/new/choose)，模板会列出需要的信息。
- 提交改动前请阅读 [贡献指南](CONTRIBUTING.md)；参与即表示同意遵守 [行为准则](CODE_OF_CONDUCT.md)。
- 安全问题按 [安全策略](SECURITY.md) 私下报告。

## 引用

学术或项目中引用 SBP，请使用仓库的 [`CITATION.cff`](CITATION.cff)（GitHub 页面右侧 “Cite this repository”）。

## 许可

- 规范与文档（`spec/`、各 README）：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 代码与主题：[MIT](LICENSE)
