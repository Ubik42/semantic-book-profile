# 更新日志（Changelog）

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。规范的详细修订见 [`spec/SBP_SPEC.md` 第 13 节](spec/SBP_SPEC.md#13-修订记录)。

## [未发布]

规范 v0.7：面向交换与机器读取。

- 两个一致性对象：SBP 源与 SBP EPUB。EPUB 携带 `sbp:version`、`sbp:modules` 和 `META-INF/sbp/` 下的 `book.toml`、`corrections.toml`，可以还原成源；`sbp_lint.py` 直接检查 EPUB。
- 一致性等级改为核心加模块：`zh`（原 L2）、`a11y`（原 L3）、`anchors`（新）。`book.toml` 写 `[sbp] modules`，旧的 `level` 仍然可读。
- 新增锚点模块与 `tools/sbp_anchors.py`（`assign`、`diff`）。
- 新增规范文本与内容单元（规范第 12 节）与 `tools/sbp_text.py`，输出 JSON Lines。
- 新增权利声明 `[rights]`，构建器写 `dc:rights` 与 TDMRep 的 `tdm:reservation`、`tdm:policy`。
- `epub:type` 到 DPUB-ARIA 的映射表写进规范（11.1），新增 `notice` → `doc-notice`；词表、映射与规则表的机读版本 `spec/vocab.json`。
- 无障碍元数据按内容推出：`accessibilityHazard` 依据白名单与图片格式，`accessModeSufficient` 依据是否声明 `a11y`。
- 新增 8 条规则（SBP-PKG-010、SBP-A11Y-001/002、SBP-ANC-001、SBP-EPUB-001～004），共 69 条；规则表每行有同名锚点；说明严重程度与“必须”“应当”的对应。
- 新增最小示例书 `examples/minimal`（源、EPUB、内容单元）和一致性样例 `tests/conformance/cases.toml`（每条规则至少一个样例）。
- 新增 `book.toml`、`corrections.toml`、映射表的 JSON Schema（`spec/schema/`）。
- RATIONALE、README、贡献指南与规范、工具的现状对齐。

此前未发布的改动：

- 主题与阅读器：目录折叠箭头与标题同行；正文在目录栏右侧剩余宽度居中；首页封面与书目信息并排；章名下短色条、部名居中；中文正文段首缩进两字；题词与题记文档样式；`em` 与 `i` 同规则，纯西文斜体用西文字体。
- 构建器与转换器：没有标题的文档用类型的中文名（版权信息、献词、题记等）作标题。
- README 以“AI 时代的电子书格式”为主题重写，补特性、安装与试点结果。
- 新增贡献指南、行为准则、安全策略、引用信息（`CITATION.cff`）与 issue/PR 模板。
- 转换器：源和映射表都未给文档类型时，按标题整行识别常见书前书后文档（版权信息、序、前言、引言、后记、致谢、撰稿人、术语表、参考文献、索引、附录等，含英文）。
- 主题：`h1` 中的章号补右边距。
- 规范 v0.6.2：原书注号按章（或章内专栏）分组时，endnotes 文档按组分节，`h2` 用所属章标题，列表序号与注号一致；SBP-LIST-003 同时检查 `li` 不在 `ol`/`ul` 中。
- 转换器：尾注文档单独命名 `endnotes.xhtml`，按连续的注释组分节；以注号为文字的回链删除并把 id 移到注释；表题标签与标题在同一段落时拆分；映射条件 `contains` 可写 `标签.原 class`。
- 构建器与主题：HTML 中纯西文的 `i` 恢复斜体；表题标签与图注标签同样式。

## [0.6.1] - 2026-12-04

- 规范 v0.6.1：书目元数据（`edition`、`series`、`category`、`subjects`、`cover`、`original_date` 等），构建器写入 OPF 与 HTML 首页；新增 SBP-PKG-008、009，共 60 条规则。
- v0.6：原样保留区（`sbp-verbatim`）、列表规则（`sbp-labeled`）、`alt` 规则、结构修正记录与原件不可变规则、内容模型与空 `class` 检查。
- 新增封面工具 `sbp_cover.py` 与分类表 `spec/categories.tsv`。
- 映射规则新增 `contains` 匹配条件。
- 转换器：场景分隔整理（`tidy_breaks`）、`join_br`，重转时保留来源记录；识别 MathML 形式的注号；映射表可记录复核例外（`[[lint_allow]]`）。
- 主题：西文书西文字体优先，窄屏左对齐。
- 移除两本古登堡示范书与映射表。

## [0.5] - 2026-11-28

- 根据 8 本书的试点结果修订：转换复核、修正记录（`corrections.toml`）、推断标记（`sbp-inferred`）、来源遗留检查与尾注模型；共 51 条规则。

## [0.4] - 2026-11-28

- 首次公开：规范、工具链（转换、检查、构建）、参考主题。

[未发布]: https://github.com/Ubik42/semantic-book-profile/compare/v0.6.1...HEAD
[0.6.1]: https://github.com/Ubik42/semantic-book-profile/compare/v0.5...v0.6.1
[0.5]: https://github.com/Ubik42/semantic-book-profile/compare/v0.4...v0.5
[0.4]: https://github.com/Ubik42/semantic-book-profile/releases/tag/v0.4
