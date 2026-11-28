# SBP 设计理由

> 本文说明 SBP 为什么这样设计，以及每个决定的理由。规则本身见 [SBP_SPEC](SBP_SPEC.md)。

---

## 0. 元信息

- 名称：暂定 Semantic Book Profile（SBP）。中文名待定。
- 版本规则：语义化版本。规则 ID 一经发布不复用。
- 基础标准：EPUB 3.4（W3C CR，2026）、EPUB Accessibility 1.2、DPUB-ARIA 1.1、W3C clreq（中文排版需求）。
- 许可：规范文本 CC BY 4.0；工具代码 MIT。
- 用词：MUST / SHOULD / MAY 按 RFC 2119 解释。每条规则带 ID，例如 `SBP-NOTE-003`。

## 1. 动机与范围

1.1 问题陈述
- 出版社导出链路产生无语义的 class 和 span（例：某出版社技术书 EPUB 的章标题是 `h1.red > span.float-right.font3.black > span.chnum`，章名前还有三个用来撑空行的 `span.line-break`）。
- 阅读器 CSS 支持碎片化，制作方只写最保守的样式。
- epubcheck 只证明文件合法，不证明语义正确或排版可读。
- AI 能识别结构，但输出不稳定；没有目标规范，就无法验证 AI 的清洗结果。

1.2 目标
- 一本书的语义可以被程序完整读出：每段文字都有明确的内容角色。
- 同一源文件输出 EPUB 和 HTML 阅读版，两者语义一致。
- 中文排版规则可检查。

1.3 非目标
- 固定版式（画册、乐谱、漫画）。这类书在附录中只给降级建议。
- DRM、商店分发、元数据交换（ONIX）。
- 规定唯一的视觉风格。

## 2. 设计原则

1. **语义与表现分离**：内容文档只写语义；所有视觉决定在主题 CSS 中。
2. **单一源**：规范 HTML 是源格式；EPUB 和 HTML 阅读版都是构建产物。
3. **可机器检查**：每条 MUST 规则都有对应的 lint 检查；无法自动检查的规则标为“人工/视觉复核”。
4. **AI 生成、程序验证**：AI 负责结构识别和角色分类，确定性程序负责序列化和检查。
5. **优雅降级**：阅读器不支持某项特性时，内容仍可正常阅读（例：弹出注释退化为尾注）。
6. **可追溯**：每个内容单元可以回溯到原件位置（页码或原 XHTML 节点）。
7. **中文优先，多语言可扩展**：中文规则单独成层，其他语言可以加自己的排版层。

## 3. 一致性等级

| 等级 | 名称 | 要求 | 检查方式 |
| --- | --- | --- | --- |
| L0 | 合法 | epubcheck 零 fatal/error/warning | epubcheck |
| L1 | 结构 | 元素白名单、语义词表、导航、注释模型 | SBP lint |
| L2 | 排版 | 中文排版层规则 | SBP lint + 视觉复核 |
| L3 | 无障碍 | EPUB Accessibility 1.2 + WCAG 2.2 AA | DAISY Ace + 人工 |

一本书声明自己达到的最高等级，写入 OPF 元数据。

## 4. 包结构

- 源文件序列化：XHTML 语法的 HTML5（polyglot）。同一份文件既能被 XML 解析器读取，也是合法的 HTML5；EPUB 直接打包，HTML 阅读版直接套外壳。理由见 14.1。
- 目录布局：`OEBPS/text/`、`styles/`、`images/`、`fonts/` 的固定位置。
- 文件命名：小写 ASCII、连字符；禁止只靠大小写区分的文件名（来源：Windows 上 `Index.html` 与 `index.html` 冲突的实际案例）。
- 一章一个内容文档；超长章节的拆分规则。
- OPF 必填元数据：书名、作者、语言、出版信息、来源说明、SBP 版本与等级、无障碍元数据。
- 导航文档：层级来源（印刷目录优先，原生书签核对）、每个链接必须指向存在的锚点。
- `page-list`：保留原书页码锚点，正文不可见。

## 5. 内容文档：语义词表

5.1 元素白名单
- 列出允许的 HTML 元素；`div` 和 `span` 只在有语义属性时允许。
- 禁止内联 `style`；禁止出版社遗留的表现型 class。
- class 只能取自 SBP 词表（例 `sbp-epigraph`），或带书名前缀的扩展词（例 `x-adler-score`）。

5.2 内容角色表（草案）

| 角色 | 标记 | `epub:type` | DPUB-ARIA |
| --- | --- | --- | --- |
| 部 / 章 / 节 | `section` + `h1`–`h4` | `part` / `chapter` / `subchapter` | `doc-part` / `doc-chapter` |
| 章首题词 | `blockquote` | `epigraph` | `doc-epigraph` |
| 引文 | `blockquote` + `cite` | — | — |
| 诗 / 韵文 | `div.sbp-verse` > 每节一个 `p` > 每行一个 `span.sbp-line`，行间 `br` | — | — |
| 小说对话 | 普通 `p`，不加标记 | — | — |
| 剧本台词 | `div.sbp-drama` > `p.sbp-speech` > `b.sbp-speaker` + 台词；舞台说明 `p.sbp-direction` | — | — |
| 专栏、提示、定义 | `aside` | `sidebar` / `tip` | `doc-tip` |
| 例题与解答 | `section.sbp-example` | — | `doc-example` |
| 图与图注 | `figure` + `figcaption` | — | — |
| 表与表题 | `table` + `caption` | — | — |
| 公式 | MathML；失败时保留 LaTeX 原文 | — | — |
| 代码 | `pre` + `code` | — | — |
| 注号 / 注释 | `a` + `aside` | `noteref` / `footnote` / `endnote` | `doc-noteref` / `doc-footnote` |
| 术语表 | `dl` | `glossary` | `doc-glossary` |
| 索引 | 嵌套 `ul` | `index` | `doc-index` |
| 版权、前言、后记 | `section` | `copyright-page` / `preface` / `afterword` | 对应角色 |

5.3 编号
- 章节号、图号、表号用独立元素标出（例 `span.sbp-num`），便于目录和交叉引用生成。
- 步骤号、题号、注号不算标题编号。

5.4 禁止项（来自实际制作中反复出现的问题）
- 制作页号、源页跳转、“本页注”“返回正文”等制作控件。
- 批量把图片或段落包成链接。
- 把制作说明分散到正文。

## 6. 注释模型

- 注号保留原形态（数字、符号、圈码）。
- 弹出注释：`noteref` + `footnote`；阅读器不支持时，注释作为章末尾注正常显示。
- 禁止可见的反向链接。
- 注释跨章引用、一注多引的处理规则。

## 7. 中文排版层（L2）

- 标点：符合 GB/T 15834；全角标点；引号形态（`“”` 或 `「」`，按书统一）。
- 数字：符合 GB/T 15835。
- 中西文间距：源文件中禁止手动插入空格。构建时按目标处理：HTML 阅读版使用 CSS `text-autospace`；EPUB 默认由构建器在中西文边界插入 `span.sbp-autospace`（主题给它定宽度），因为多数 EPUB 阅读器的排版引擎较旧。理由见 14.2。
- 标点挤压：`text-spacing-trim`；行首行尾禁则。
- 强调：着重号用 `text-emphasis`，禁止把中文斜体作为唯一强调手段。
- 注音：`ruby` / `rt` / `rp`。
- 直排：`writing-mode: vertical-rl` 的适用条件与降级。
- 字体：正文、标题、引文、辅助说明的字体类别建议；授权检查；回退字体栈。
- 参考：W3C clreq。

## 8. 表现层：主题契约

- 主题只能通过 SBP 词表中的语义选择器写样式。
- 主题必须提供：浅色 / 深色（可选护眼），用 CSS 自定义属性定义颜色。
- 相邻标题层级至少在字号、字重、字形、间距、位置中有两项可见差异（迁移自现行标准）。
- 阅读器覆盖字体、字号、行距后，层级仍然可辨。
- 与 Readium CSS 的关系：说明哪些属性交给阅读器，哪些由主题负责。
- 提供一个参考主题（`templates/sbp-theme/`，配合 `templates/html-book/` 阅读器外壳）。

## 9. 规范化流水线

```
原件（杂乱 EPUB / PDF / HTML）
  → 解包与提取（确定性）
  → 结构识别与角色分类（AI）
  → 序列化为 SBP HTML（确定性）
  → lint（确定性）→ 不通过则回到 AI 修正
  → 视觉复核（AI 视觉 + 人工抽查）
  → 构建 EPUB / HTML 阅读版
```

- AI 的职责边界：只决定结构和角色，不改写正文文字。
- 每个修改记录来源节点和理由，形成可审阅的 diff。
- 模型无关：流水线只规定输入输出格式，不绑定某个模型。

## 10. 检查工具（`sbp-lint`）

- 规则 ID、等级、严重程度、自动修复能力的字段定义。
- 输出格式：人类可读报告 + JSON（供 AI 读取并自我修正）。
- 组合：epubcheck（L0）+ sbp-lint（L1/L2）+ Ace（L3）。

## 11. 评测方法（论文部分）

- 数据集：一批来源杂乱的中文 EPUB（公版书），人工标注标准答案。
- 指标：标题层级准确率、内容角色分类 F1、注释配对准确率、epubcheck / Ace 通过率、多阅读器渲染一致性。
- 基线：Calibre 直接转换；纯规则清洗；LLM 清洗 + lint 回路。
- 消融：去掉 lint 回路、去掉视觉复核后的差异。
- 候选发表渠道：ACM DocEng；先发 arXiv。

## 12. 相关工作

- Standard Ebooks Manual of Style 与 `se` 工具链：最接近的先例，英文公版书，Chicago 体例。
- EPUB 3.4、EPUB Accessibility 1.2、DAISY Ace。
- DPUB-ARIA、EPUB Structural Semantics Vocabulary。
- W3C clreq；Readium CSS。
- TEI（学术文本编码，粒度更细，面向研究而非阅读）。
- bindery-cli、allmark 等确定性清洗工具。

## 13. 推广路线

- 仓库结构：`spec/`、`lint/`、`themes/`、`pipeline/`、`examples/`。
- 示范书：只用公版书，展示清洗前后对比。
- 社区：中文电子书读者社区；W3C Publishing Maintenance WG 的 GitHub issue（CJK 语义与样式问题）；EPUB 3.5 的讨论。

## 14. 决策记录

14.1 源文件序列化：XHTML 语法的 HTML5
- EPUB 内容文档必须是 XHTML。源文件直接用 XHTML 语法，打包时不需要转换，也不会在转换中引入差异。
- 浏览器可以直接打开同一文件，HTML 阅读版不需要第二种源格式。
- lint 可以用 lxml 等 XML 工具严格解析；格式错误在源头暴露，不被 HTML 解析器的容错掩盖。

14.2 中西文间距：源文件不写空格，构建时按目标处理
- 空格是表现，不是语义。写进源文件会让同一本书无法换排版策略，也会干扰检索和 AI 处理。
- 浏览器端已有 `text-autospace`；EPUB 阅读器的引擎普遍落后，所以 EPUB 构建时用可由主题控制宽度的 `span` 兜底。阅读器支持情况在实现阶段实测后更新本条。

14.3 文学结构
- 诗：参照 Standard Ebooks 的做法，节用 `p`，行用 `span`，保证窄屏换行时行界仍可辨认。
- 小说对话不单独标记：对话在中文小说中是普通段落，额外标记只增加 AI 误判的机会。
- 剧本：说话人与台词分开标记，便于主题做悬挂缩进或表格式排版。

14.4 与现有工作流的关系：SBP 作为上游
- 很多制作规范同时规定内容结构和视觉表现，两类规则混在一起，改样式时容易误改结构。
- SBP 只规定内容层（语义、结构、注释、中文排版规则）。HTML 外壳、EPUB 打包、阅读器适配属于输出层，各自另定，都从 SBP 源构建。

14.5 名称
- Semantic Book Profile（SBP），中文名“严格语义书籍规范”。

## 15. 试点结果（2026-11-28）

规范与工具在 8 本来源各异的书上试用，覆盖六类输入：出版社语义化 EPUB 及其中文译稿、古登堡计划由纯文本生成的 EPUB、古登堡 HTML 版 EPUB、扫描书经 OCR 自制的 EPUB（3 本）、普通自制 EPUB、网络来源的 MOBI 转 EPUB。其中 6 本受版权保护，只在本地处理，不公开；公开的两本见 [examples](../examples/README.md)。

- 8 本书全部达到 L2：lint 0 error；构建出的 EPUB 全部通过 epubcheck 5.4（0 fatal、0 error、0 warning）。
- 两本公版书做了文字覆盖检查：源文件的每个文字块都在输出中，缺少的只有映射表有意删除的内容（古登堡外壳、重复的半书名、非公版的编者注释）。
- AI 判断纠正了原标记的错误角色：外观像对话的 `blockquote` 实际是术语定义（→ `dl`）；红色段落实际是人名标题（→ `h3`）；标题级别跳级（h1 → h3）。
- lint 发现了原成品的缺陷：一本 OCR 自制书把 OCR 原始数据 `{'bbox': …, 'content': …}` 写进了正文 78 处；自制书普遍残留可见页码、“返回注号”和“↩”回链；一本书有 286 处段落在原书换页处被切成两段。这些缺陷在原成品中一直存在，通读时没有被发现。
- 转换器从试点中沉淀出一组通用动作（见 [PIPELINE](PIPELINE.md)）：纯文本重排、跨页段落合并、游离图注与表题归位、按 br 拆段或转列表、项目符号转列表、标题编号识别、中文全角标点修正等。

v0.5 的修订（同日，根据上述结果）：

- **0 error 不等于语义完整**：一本 OCR 自制书没写映射表也是 0 error，实际丢掉了 176 个例题标签、14 个习题节、1,893 个行间公式的“行间”属性和代码语言标记。lint 只能看到留下的内容，所以 v0.5 要求转换器把删掉的 class 种类写进 `book.toml`，逐种复核（SBP-SRC-001）。
- **修正记录随源分发**：《吶喊》的 30 多处文字修正原来只在工具的映射表中，v0.5 改为写入 SBP 源的 `corrections.toml`。
- **推断要可见**：OCR 丢掉正文注号的 9 条页下注，注号只能放在前一段末尾；v0.5 用 `sbp-inferred` 标出，lint 列出供复核。
- **页码与制作信息**：一本书的页码锚点是 PDF 页序（“PDF第29页”），476 张图的 alt 带“PDF第x页”；v0.5 规定 `pagebreak` 只写印刷页码，`alt`/`title` 不得含制作信息。
- **尾注**：DPUB-ARIA 废弃了 `doc-endnote`，尾注改为集中在 `endnotes` 文档的 `ol > li`。
- **跨页断段**：新增检查后又发现两本书有 241 处段落在换页处被切断，转换器改为自动合并。

尚未解决的问题：

1. 映射表仍需要人或 AI 逐书判断，判断质量还没有量化评测（数据集与指标见第 11 节）。
2. `text-autospace` 在主流 EPUB 阅读器中的支持程度需要实测；目前 EPUB 用 `span.sbp-autospace` 兜底。
3. 直排、ruby、剧本的规则还没有在真实书籍上试用。
4. PDF 输入要先经 OCR 或提取工具转成 XHTML，SBP 还没有自己的 PDF 前端。
