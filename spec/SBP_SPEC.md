# 严格语义书籍规范（SBP）v0.7

> 状态：工作草案。设计理由见 [RATIONALE](RATIONALE.md)；转换、检查与构建工具见 [PIPELINE](PIPELINE.md)。检查工具 `tools/sbp_lint.py` 的 `--list-rules` 输出与第 10 节一致；词表与规则表的机读版本是 `vocab.json`（`--dump-vocab` 输出）。
>
> 本规范只规定内容的语义结构。视觉表现由主题负责（参考主题见 [templates/sbp-theme](../templates/sbp-theme/README.md)），打包由构建器负责（第 11 节）。
>
> 用词：**必须**（MUST）、**应当**（SHOULD）、**可以**（MAY）按 RFC 2119 解释。

## 1. 一致性对象与源目录

SBP 规定两个对象，两者按第 11 节的规则确定地互相转换：

| 对象 | 内容 | 用途 |
| --- | --- | --- |
| SBP 源 | 一个目录：`book.toml`、内容文档、图片（1.1） | 编辑、转换、版本管理 |
| SBP EPUB | 由 SBP 源按第 11 节构建的 EPUB 3 文件（11.2） | 分发、阅读、交换 |

- 一致性按模块声明（第 10 节）。核心规则对两个对象都适用；`zh`、`a11y`、`anchors` 是可选模块，写在 `book.toml` 的 `[sbp] modules` 中。
- SBP EPUB 必须能还原成构建它的 SBP 源：去掉构建器生成的内容（11.2）后，内容文档与源文件逐节点相同。检查工具先还原 EPUB，再用同一套规则检查，所以一份 EPUB 是否符合 SBP 可以由任何人验证，不依赖制作者的工具。
- SBP 源本身不是 EPUB，它没有 OPF 和导航文档。说“某书符合 SBP”时，指它的 SBP 源或 SBP EPUB 通过核心规则，并写明版本和模块，例如“SBP 0.7 核心 + zh”。

### 1.1 源目录

一本书的 SBP 源是一个目录，构建器只从这个目录读取内容：

```
source/
  book.toml        书目元数据、阅读顺序、模块声明、权利声明、转换复核
  corrections.toml 文字修正与结构修正记录（有修正时必须提供）
  *.xhtml          内容文档，每个文档一个顶层 section
  images/          图片原文件
```

- 源目录不放导航文档、OPF、样式表和脚本。导航由标题生成，页码表由 `pagebreak` 生成，样式由主题提供。
- 文件名必须匹配 `^[a-z0-9][a-z0-9-]*\.xhtml$`。`index`、`nav`、`toc`、`cover` 是构建器保留名，内容文档不得使用（书末索引用 `book-index.xhtml`）。
- 图片文件名必须在不区分大小写时唯一。
- 对原文文字的每一处修正（转码乱字、缺字、OCR 泄漏等）必须记入 `corrections.toml`，见第 9 节。

## 2. book.toml

```toml
[sbp]
version = "0.7"
modules = ["zh"]               # 声明符合的可选模块：zh、a11y、anchors（第 10 节）；只符合核心时写 []

[book]
title = "书名"
language = "zh-CN"             # BCP 47
creators = [{ name = "作者", role = "aut" }]   # role 用 MARC relator 代码
publisher = "出版社"            # 建议
identifier = "urn:isbn:..."    # 建议：有 ISBN 时必须写 urn:isbn
source = "来源说明"             # 原件、译写方式等
date = "2024-10"               # 建议：本版出版时间；自译稿写译稿完成年
original_date = "2021"         # 可选：译作或重排本的原书出版年
original_title = "..."         # 可选：译作的原书名
edition = "第4版"              # 可选：版次，按原书写法
series = "音频技术与录音艺术译丛"  # 可选：丛书名，按封面或版权页
series_index = "1"             # 可选：丛书中的序号
category = "Arts / Music"      # 建议：取自 categories.tsv，写“大类”或“大类 / 小类”
subjects = ["混音", "录音工程"]  # 可选：自由主题词
description = "一到三句的内容简介"  # 建议：讲书的内容，不写制作说明
cover = "cover.jpg"            # 建议：源目录根下的封面图（jpg/png）；sbp_from_epub 自动从原件提取，其他来源用 tools/sbp_cover.py
privacy = "public-domain"      # 0.6 及以前的写法，见 2.1；新书写 [rights]
extensions = { "x-mix-keypoint" = "原书用竖线标出的要点句" }   # 本书使用的 x- 扩展类名及含义

spine = ["title.xhtml", "ch1.xhtml"]   # 阅读顺序

[[lint.allow]]                 # 可选：经人工确认的例外
rule = "SBP-CTL-001"
file = "ch3.xhtml"
reason = "原书正文讨论“返回正文”按钮"

[rights]                       # 可选：权利声明（2.1）
status = "public-domain"
distribution = "public"
tdm = "allowed"
```

`[sbp] level` 是 0.6 及以前的写法：`level = 2` 等同 `modules = ["zh"]`，`level = 3` 等同 `modules = ["zh", "a11y"]`。

`[conversion]` 由转换器写入（`dropped_class_kinds`、`unreviewed`、`input`、`input_sha256`），含义见 9.1 和 9.5。

书目字段写进 EPUB 的 OPF：`category` 与 `subjects` 写成 `dc:subject`（`category` 在前），`description` 写成 `dc:description`，`series` 同时写成 EPUB 3 的 `belongs-to-collection` 和 Calibre 的 `calibre:series`，`edition` 写成 `schema:bookEdition`，`cover` 写成 `properties="cover-image"` 的清单项和 `<meta name="cover">`。书籍网站和 Calibre 按这些字段自动识别书目；缺少时它们会改用文件名或按 ISBN 联网抓取，结果不一定准确。HTML 首页显示封面、版次、丛书和简介。

### 2.1 权利声明 `[rights]`

一本书能不能公开分发、能不能用于文本与数据挖掘（包括训练和检索），应当随书以机读方式声明。

| 字段 | 取值 | 含义 |
| --- | --- | --- |
| `status` | `public-domain` `copyrighted` `licensed` | 作品的版权状态 |
| `license` | SPDX 标识或网址 | 许可协议；`status = "licensed"` 时必须写 |
| `holder` | 文字 | 权利人 |
| `distribution` | `public` `personal` | `personal` 的书只供个人使用，不得公开发布 |
| `tdm` | `reserved` `allowed` | 是否保留文本与数据挖掘的权利；不写表示没有声明 |
| `tdm_policy` | 网址 | 权利人的挖掘许可政策 |

- 构建器把 `status`、`holder`、`license` 写成 `dc:rights`；`tdm` 按 W3C TDMRep 写成 OPF 的 `tdm:reservation`（`reserved` 为 `1`，`allowed` 为 `0`），`tdm_policy` 写成 `tdm:policy`。
- 字段或取值不在上表中时，lint 报 SBP-PKG-010。
- `[book] privacy` 与 `[rights]` 的对应：`personal` 等同 `distribution = "personal"`；`public-domain` 等同 `status = "public-domain"` 加 `distribution = "public"`。两者都写时以 `[rights]` 为准。
- SBP 只记录声明。声明是否属实由写声明的人负责，声明也不代替许可协议。

## 3. 内容文档

- 序列化：XHTML 语法的 HTML5，UTF-8，无 BOM。根元素 `html` 位于 XHTML 命名空间，带 `lang`（或 `xml:lang`），声明 `epub` 命名空间。
- `head` 只含 `meta charset` 和 `title`。
- `body` 只含一个顶层 `section`，其 `epub:type` 取自 4.1 的文档类型。`body` 可以带 `frontmatter`、`bodymatter`、`backmatter`。
- 源文件不写 `role` 和 `aria-*`。构建器按 `epub:type` 生成对应的 DPUB-ARIA 角色（11.1）。

### 3.1 元素白名单

| 类别 | 元素 |
| --- | --- |
| 结构 | `section` `header` `h1` `h2` `h3` `h4` `aside` |
| 块 | `p` `blockquote` `figure` `figcaption` `ul` `ol` `li` `dl` `dt` `dd` `pre` `hr` `address` `table` `caption` `colgroup` `col` `thead` `tbody` `tfoot` `tr` `th` `td` `div` |
| 行内 | `a` `b` `i` `em` `strong` `cite` `q` `abbr` `dfn` `code` `kbd` `samp` `var` `sub` `sup` `small` `s` `mark` `time` `bdi` `span` `br` `img` `ruby` `rt` `rp` |
| 外部词表 | `math`（MathML 子树整体允许）、`svg`（只能在 `figure` 内） |

- `div` 和 `span` 必须带 SBP 类名、`epub:type`、`id` 或 `lang` 之一，无属性的包装元素不允许。
- `br` 只能出现在 `span.sbp-line` 之间、`address` 内和表格单元格内。
- 内容模型按 HTML：`p`、`h1`–`h4`、`dt`、`caption` 只能包含行内元素，不得嵌套块元素（例如 `p` 内的 `p`、`ul`、`table`）。
- `class` 属性不得为空。

### 3.2 属性白名单

- 全局：`id`、`class`、`lang`、`xml:lang`、`epub:type`、`dir`、`title`。
- `a`：`href`。`img`：`src`、`alt`、`width`、`height`。`th`/`td`：`colspan`、`rowspan`、`scope`、`headers`。`ol`：`start`、`reversed`、`type`。`li`：`value`。`time`：`datetime`。`blockquote`/`q`：`cite`。`col`/`colgroup`：`span`。
- 禁止 `style`。

## 4. 语义词表

### 4.1 `epub:type`

| 位置 | 允许值 |
| --- | --- |
| 顶层 `section`（文档类型） | `titlepage` `halftitlepage` `copyright-page` `dedication` `epigraph` `foreword` `preface` `introduction` `prologue` `acknowledgments` `contributors` `part` `chapter` `conclusion` `epilogue` `afterword` `appendix` `glossary` `bibliography` `endnotes` `index` `colophon` |
| 嵌套 `section` | `subchapter` `example` `practice` `practices` `learning-objectives` `summary` 或不写 |
| `body` | `frontmatter` `bodymatter` `backmatter` |
| `aside` | `sidebar` `tip` `notice` `pullquote` `footnote` `example` |
| `div` | `example` `practice` |
| `li`（只在 `endnotes` 文档的 `ol` 内） | `endnote` |
| `blockquote` | `epigraph` `pullquote` |
| `a` | `noteref` |
| `span` | `pagebreak` `subtitle` `credit` |
| `p` | `subtitle` `credit` |
| 索引（只在 `index` 文档内） | `index-entry-list` `index-entry` `index-term` `index-locator` `index-locator-range` `index-locator-list` `index-xref-preferred` `index-xref-related` `index-group` `index-headnotes` |

有标准词时必须用 `epub:type`，不得用类名替代。`practice`、`practices`、`learning-objectives` 来自 EDUPUB 词表，用于教材的练习、章末习题和学习目标。

### 4.2 SBP 类名

只有 EPUB 词表中没有对应词时才使用类名。

| 类名 | 用法 |
| --- | --- |
| `sbp-num` | 标题、图注、表题中的编号（`第1章`、`8A`、`1.2`） |
| `sbp-label` | 图注、表题开头的标签整体（`图 1.1`） |
| `sbp-byline` | 章首或专栏中的作者行 |
| `sbp-affiliation` | 作者单位、职务 |
| `sbp-verse` / `sbp-line` | 诗：`div.sbp-verse` > 每节一个 `p` > 每行一个 `span.sbp-line`，行间 `br` |
| `sbp-indent-1`～`3` | 诗行的缩进层级（格律的一部分），与 `sbp-line` 同用 |
| `sbp-drama` / `sbp-speech` / `sbp-speaker` / `sbp-direction` | 剧本：说话人、台词、舞台说明 |
| `sbp-original` | 按原文保留、不译的段落或文档（例：英文版权页） |
| `sbp-keypoint` | 原书特别标出的要点句（竖线、色块等标记） |
| `sbp-terms` | 页边术语框：`aside.sbp-terms` 内用 `dl` 列出术语与释义 |
| `sbp-signature` | 信件、序言末尾的落款 |
| `sbp-inferred` | 位置或结构由转换器推断、原书没有直接证据（见 9.3） |
| `sbp-verbatim` | 原样保留区：按原书字符保留，不做第 8 节的规范化（见 8.1） |
| `sbp-labeled` | `ul`/`ol` 的条目标号是原书文字（不规则标号），写在每个 `li` 开头的 `span.sbp-num` 中，主题不再生成列表符号（见 6.1） |

- `code` 可以使用 HTML 通行的 `language-<语言>` 类名（例 `language-python`），表示代码语言。

- 书籍专属扩展类名必须以 `x-<书名缩写>-` 开头，并在 book.toml 的 `extensions` 中说明含义。
- `sbp-autospace`、`sbp-latin` 是构建器专用类名，`sbp-h<数字>` 是构建器专用 `id`，源文件中不得出现（SBP-ELM-010）。

## 5. 结构

- 每个 `section` 的第一个元素子节点必须是标题，或是包含标题的 `header`。`copyright-page`、`dedication`、`epigraph`、`colophon`、`halftitlepage` 可以没有标题。
- 标题级别必须等于 `section` 的嵌套深度：顶层 `section` 用 `h1`，下一层用 `h2`，依此类推，最深 `h4`。
- 一个 `section` 只有一个自己的标题。`aside`、`figure`、`blockquote`、`table` 内的标题不计入文档大纲，也不进入导航。
- `id` 在文档内唯一；所有内部链接必须指向存在的文档和锚点。
- `header` 内可以有 `p.sbp-byline`、`p.sbp-affiliation`、`p[epub:type=subtitle]`。
- 各文档的完整标题（含编号）应当互不相同，否则目录中无法区分。

### 5.1 锚点（模块 `anchors`）

程序引用书中的一段文字（批注、引文出处、检索结果）时，需要一个不随版本变化的地址。SBP 的地址是“文档文件名 + `id`”，写成 `ch3.xhtml#u4f2a91c0`。

- 声明 `anchors` 模块的书，下列元素必须带 `id`（SBP-ANC-001）：`h1`–`h4`、`p`、`li`、`dt`、`dd`、`pre`、`figure`、`table`、`aside`。表格内部的元素除外，表格整体是一个可寻址单位。
- `id` 是不透明的标识，不表示顺序或位置，规范不规定它的格式。`sbp_anchors.py assign` 取元素规范文本（12.1）的 SHA-1 前 8 位生成（例 `u4f2a91c0`），同一原件重新转换时得到相同的 `id`。
- 一本书发布后：
  - 已有的 `id` 必须继续指向同一内容。修订文字（改错字、改标点）时保留原 `id`。
  - 删除内容时，它的 `id` 不得再分配给别的内容。
  - 新增内容使用新的 `id`。
  - 文档文件名是地址的一部分，不得改名。
- 以上四条无法从单个版本判断，由发布者在发布新版前检查：`sbp_anchors.py diff <旧版> <新版>` 列出消失的 `id` 和改指别的内容的 `id`，有这两种情况时命令失败。
- 没有声明 `anchors` 的书，注释和页码锚点仍然有 `id`；构建器为没有 `id` 的标题生成 `sbp-h<数字>`，这种 `id` 随内容增删而变化，不能当作稳定地址。
- 与 W3C EPUB Annotations 1.0（工作草案）的关系（资料性）：批注目标可以用 `FragmentSelector` 以 `id` 定位到元素。需要定位到元素内的字符范围时，SBP 约定字符位置按该元素的规范文本（12.1）计算；这是 SBP 的约定，交换双方需要事先确认。

## 6. 图、表、公式、代码

- `img` 必须有 `alt` 属性。`alt` 必须说明图的内容，或者为空：
  - 图在 `figure` 内且 `figcaption` 已说明图的内容时，`alt` 可以为空，也可以补充图注没有说的内容。
  - 纯装饰图用空 `alt`。
  - 不得使用占位文字（“原书插图”“图片”“谱例、公式或记号”“image”）、书眉、页码或附近正文的 OCR 文字（SBP-FIG-005）。没有图注的内容图，由人或 AI 看图后写说明，并记入结构修正（9.2）。
  - `alt` 和 `title` 中不得写制作信息（“原书第 32 页”“PDF 第 71 页”）。
- `figure` 最多一个 `figcaption`，且必须是第一个或最后一个子元素。
- `table` 的 `caption` 必须是第一个子元素；表头单元格用 `th`。
- 公式用 MathML；行间公式必须写 `display="block"`，不得靠外层类名显示成独立一行。转换失败时在 `code` 中保留 LaTeX 原文。
- 代码块用 `pre` > `code`，保留原样字符。正文中夹写的代码（命令、函数调用、坐标）用行内 `code`，第 8 节的标点规则不作用于 `code`。

### 6.1 列表

- 原书标号规则、连续（`1. 2. 3.`、`a. b. c.`、`i. ii.`、`（1）（2）`）时，必须用 `ol` 表示，标号由列表生成：`type` 取 `1`、`a`、`A`、`i`、`I`，不从 1 开始时写 `start`，中途跳号时写 `li` 的 `value`。`li` 的文字中不得再写标号（SBP-LIST-001）。
- 原书标号不规则或带文字（“第一，”“甲、”“步骤 A：”），或标号是内容的一部分时，用 `ul.sbp-labeled` 或 `ol.sbp-labeled`，标号写在每个 `li` 开头的 `span.sbp-num` 中。
- 无标号的条目（`·`、`•`、`-`）用 `ul`，不保留符号字符。
- 分级条目用嵌套列表：子列表放在上一级 `li` 内。
- 连续三个以上以顺序标号开头的段落，应当写成列表（SBP-LIST-002）；原书确实是带编号的正文段落（例如编号定理、逐条论述）时，写入 `[[lint.allow]]` 并说明。

### 6.2 无障碍（模块 `a11y`）

目标是 EPUB Accessibility 1.2 与 WCAG 2.2 AA。核心规则已经规定标题层级、阅读顺序、语言标注、图注和表题的结构；`a11y` 模块另外要求：

- 内容图必须有文字替代：`alt` 非空，或者图在带 `figcaption` 的 `figure` 内。其余 `alt` 为空的图片按装饰图处理，lint 逐个列出（SBP-A11Y-001），确认是装饰图后写入 `[[lint.allow]]`。
- 每个 `table` 至少有一个 `th`（SBP-A11Y-002）。
- 打包后的 EPUB 用 DAISY Ace 检查，没有 serious 及以上级别的问题。

声明 `a11y` 的书，构建器把 `accessModeSufficient` 写成 `textual`；没有声明而有图片的书写成 `textual,visual`。

## 7. 注释与页码

- 注号：`a[epub:type=noteref]`，`href` 指向本文档或 `endnotes` 文档中的注释。
- 脚注：`aside[epub:type=footnote]`，放在注号所在段落附近。
- 尾注：集中在 `section[epub:type=endnotes]` 文档中，写成 `ol > li[epub:type=endnote]`。`aside[epub:type=endnote]` 不再使用（对应的 DPUB 角色 `doc-endnote` 已废弃）。原书注号按章（或按章内专栏）各自从 1 起编时，每组注释写成 endnotes 文档内的一个 `section`，以所属章的标题（含章号）为 `h2`，专栏的注释在 `h2` 后接专栏标题；每组一个 `ol`，使列表序号与注号一致。
- 每条注释至少被一个注号引用。原书注号丢失、只能推断位置时，注号加 `sbp-inferred`（9.3）。
- 注释内容可以以原注号开头（纯文本、`sup` 或 `span.sbp-num`），不得有指回正文的链接。
- 页码锚点：空的 `span[epub:type=pagebreak]`，带 `id` 和 `title`，正文中不可见。`title` 只能是印刷页码（`37`、`xv`、`A-3`）；扫描件的 PDF 页序不是页码，不得写成 `pagebreak`，需要保留链接目标时写成普通的 `span[id]`。
- 正文不得出现制作控件：“本页注”“返回正文”“回到正文”“返回注号”“原页对照”等文字链接、指向原件页面的链接、批量包裹图片或段落的跳转链接。

## 8. 中文排版层（模块 `zh`）

只对 `lang` 为 `zh*` 的文本检查，原样保留区（8.1）除外；`code`、`pre`、`kbd`、`samp`、`a[href]` 的网址文字除外。中文段落中的外文片段（例如歌名 *Hey Ya!*、品牌名 `Yahoo!`）用带 `lang` 的 `span` 或 `cite` 标出，按其语言的规则处理，不必列入例外。

- 中文与西文、数字之间不写空格；中文标点前后不写空格。间距由构建器按目标生成。
- 中文语境中使用全角标点：`，；：？！（）`。
- 引号使用 `“”‘’`（或按书统一为 `「」『』`），不用直引号。
- 省略号用 `……`，破折号用 `——`。
- 不把斜体作为中文的唯一强调手段；`em`/`i` 的中文显示方式由主题决定（着重号、换字体或加粗）。
- 文字中间不得有孤立的全角空格；全角空格常常是转码缺字或注号残留的痕迹（ZH-005）。
- 索引中页码之间的分隔是内容，写成全角逗号 `，`；条目与第一个页码之间的间距由主题生成。
- 成对的括号、引号必须使用同一宽度（不得出现 `（0,6,0)`，SBP-ZH-006）。
- 中文语境中，`code` 之外的代码片段（`cgTkDynChain；`、`acos（dot）`）应当改为行内 `code` 并恢复半角标点。代码与行文中的名称无法由程序可靠区分，由转换映射表标出（`code_pattern`），lint 不检查。

### 8.1 原样保留区

下列内容是书目数据或原书的特意写法，按原书字符保留，转换器不做标点、空格、省略号的规范化，lint 不做第 8 节的检查：

- `copyright-page` 文档全文（含 CIP 数据、版次印次、“版权所有 翻版必究”等行内间隔）；
- 带 `sbp-verbatim` 类名的元素及其内容（例如其他文档中引用的 CIP 数据、原书题字、手写体复制件的转写）。

原样保留区仍然适用第 1–7 节和第 9 节：文字修正同样记录，制作控件同样禁止。

## 9. 来源遗留与转换复核

9.1 转换复核
- 转换器删除出版社的 class 时，必须把删除的种类写入 `book.toml` 的 `[conversion]`：`dropped_class_kinds`（种类数）和 `unreviewed`（尚未复核的种类）。
- 每一种被删除的 class 都必须由人或 AI 判断：只控制外观的，列入转换映射表的复核清单；有语义的，写映射规则转成 SBP 语义。`unreviewed` 不为空时 lint 报 SBP-SRC-001。
- 理由：lint 只能检查留下来的内容，看不到被删掉的语义。0 error 只证明“剩下的都合规”，不证明“没有丢东西”。

9.2 修正记录 `corrections.toml`

```toml
[[correction]]
original = "我因為耳朵已經諾南熳帕耍\u3000昧心，"   # 原文，或匹配原文的正则
corrected = "我因為耳朵已經喤喤的響著了，用了心，"
basis = "社戲：转码乱字，对照维基文库《社戲》"     # 依据：对照来源或判断理由
count = 1                                        # 实际修正次数（可选）
kind = "regex"                                   # text | regex（可选）
```

- 修正记录随 SBP 源一起分发，读者不需要转换工具也能知道哪些字被改过。
- 删除非公版内容（例如编者注释）、删除注号残留也是修正，同样记录。

结构修正：原件结构有误、需要补回或改写结构时（OCR 丢失的标题、并在一起的两个元素、看图后重写的图片说明），写成 `kind = "structure"` 的记录：

```toml
[[correction]]
kind = "structure"
action = "insert"                 # insert | split | wrap | alt | merge | type
target = "002-part.xhtml#p0012"    # 输出文档与锚点（转换器写入）
corrected = "第一篇　导言"           # 补回或改写后的内容
basis = "原书 PDF 第 12 页篇名页"   # 对照来源
```

- 结构修正必须写 `basis`：对照的原书页，或看图判断（`alt`）。
- 映射表中的 `[[insert]]`、`split_at`、`set_alt` 由转换器自动写成结构修正记录。

9.3 推断
- 原书证据不足、由转换器推断的位置或结构（例如 OCR 丢失注号后，注号放在前一段末尾），必须加 `sbp-inferred`，lint 以 SBP-SRC-004 列出供复核。复核确认后可以去掉该类名。

9.4 来源遗留
- 正文中不得有 OCR 或程序的原始数据（`{'bbox': …, 'content': …}` 等，SBP-SRC-002）。
- 在原书换页处被切断的段落必须合并。lint 用启发式检查（段落在句中结束、后面紧跟页码锚点和下一段），报出的是疑似违反（SBP-SRC-003，warning），逐处复核。

9.5 原件不可变
- 转换的输入必须是归档在任务目录 `sources/` 中的原件，并记录 sha256（`[conversion] input`、`input_sha256`）。
- 交付目录（成品 EPUB、阅读版链接目录）中的文件不得作为输入：成品由 SBP 源构建，用成品重新转换会丢失原件中的信息，并可能覆盖归档。
- 归档中已有同名而内容不同的文件时，转换器必须停止，不得覆盖。

## 10. 一致性模块与规则表

| 模块 | 范围 | 外部检查 |
| --- | --- | --- |
| 核心（`core`） | 第 1–7 节、第 9 节、第 11 节 | 打包后 epubcheck 0 fatal、0 error、0 warning |
| `zh` | 第 8 节：中文排版层 | — |
| `a11y` | 6.2 节：无障碍 | DAISY Ace |
| `anchors` | 5.1 节：锚点 | 发布新版前 `sbp_anchors.py diff` |

- 模块互相独立。英文书可以声明核心加 `a11y`，不涉及 `zh`。其他语言的排版层以新模块加入，模块名用该语言的 BCP 47 主标签。
- 0.6 及以前的等级与模块的对应：L0、L1 是核心；L2 是核心加 `zh`；L3 是核心加 `zh` 和 `a11y`。

严重程度与规范用词的对应：

- `error`：程序能确定判断的“必须”。有 error 时所在模块不通过。
- `warning`：两种情况。一种是“应当”；另一种是程序只能用启发式发现的“必须”（例如跨页断段 SBP-SRC-003、占位 `alt` SBP-FIG-005），报出的是疑似违反，由人或 AI 复核，确认是例外时写入 `[[lint.allow]]`。warning 不影响通过。
- `info`：只作提示。
- 没有对应规则的“必须”由人工复核，条文中会写明（例如 5.1 的发布后稳定性）。

规则 ID 一经发布不复用，也不改变含义。SBP-EPUB-* 只在检查 EPUB 时出现。每条规则在本页有同名锚点（例 `#SBP-NOTE-003`）。

| 规则 | 模块 | 严重程度 | 内容 |
| --- | --- | --- | --- |
| <a id="SBP-PKG-001"></a>SBP-PKG-001 | core | error | book.toml 缺失或缺少必填字段 |
| <a id="SBP-PKG-002"></a>SBP-PKG-002 | core | error | spine 中的文件不存在 |
| <a id="SBP-PKG-003"></a>SBP-PKG-003 | core | error | 文件名不符合命名规则或使用保留名；图片文件名只有大小写不同 |
| <a id="SBP-PKG-004"></a>SBP-PKG-004 | core | error | 图片引用的文件不存在 |
| <a id="SBP-PKG-005"></a>SBP-PKG-005 | core | warning | images/ 中有未被引用的文件 |
| <a id="SBP-PKG-006"></a>SBP-PKG-006 | core | warning | 源目录中有 spine 之外的内容文档 |
| <a id="SBP-PKG-007"></a>SBP-PKG-007 | core | error | corrections.toml 格式不符：每条修正需要 original、corrected、basis |
| <a id="SBP-PKG-008"></a>SBP-PKG-008 | core | warning | 书目元数据不全：缺少 publisher、date、identifier、description、category 或 cover |
| <a id="SBP-PKG-009"></a>SBP-PKG-009 | core | error | 书目元数据无效：cover 文件不存在或格式不符，category 不在分类表中 |
| <a id="SBP-PKG-010"></a>SBP-PKG-010 | core | error | [rights] 或 [sbp] modules 的值无效 |
| <a id="SBP-DOC-001"></a>SBP-DOC-001 | core | error | XML 不良构 |
| <a id="SBP-DOC-002"></a>SBP-DOC-002 | core | error | 根元素、命名空间或 lang 不符合要求 |
| <a id="SBP-DOC-003"></a>SBP-DOC-003 | core | error | head 含有 meta、title 以外的元素 |
| <a id="SBP-DOC-004"></a>SBP-DOC-004 | core | error | body 不是恰好一个顶层 section |
| <a id="SBP-DOC-005"></a>SBP-DOC-005 | core | error | 顶层 section 缺少文档类型或类型不在词表中 |
| <a id="SBP-ELM-001"></a>SBP-ELM-001 | core | error | 元素不在白名单中，或 svg 不在 figure 内 |
| <a id="SBP-ELM-002"></a>SBP-ELM-002 | core | error | 使用 style 属性 |
| <a id="SBP-ELM-003"></a>SBP-ELM-003 | core | error | 属性不在白名单中 |
| <a id="SBP-ELM-004"></a>SBP-ELM-004 | core | error | 类名不在 SBP 词表中，也不是 x- 扩展 |
| <a id="SBP-ELM-005"></a>SBP-ELM-005 | core | error | 无语义的 div/span 包装 |
| <a id="SBP-ELM-006"></a>SBP-ELM-006 | core | error | 源文件中出现 role 或 aria-* |
| <a id="SBP-ELM-007"></a>SBP-ELM-007 | core | warning | 空段落或只有空白的块元素 |
| <a id="SBP-ELM-008"></a>SBP-ELM-008 | core | error | br 出现在允许位置之外 |
| <a id="SBP-ELM-009"></a>SBP-ELM-009 | core | error | epub:type 值不在词表中或用在错误的元素上 |
| <a id="SBP-ELM-010"></a>SBP-ELM-010 | core | error | 源文件中出现构建器专用的类名或 id（sbp-autospace、sbp-latin、sbp-h<数字>） |
| <a id="SBP-ELM-011"></a>SBP-ELM-011 | core | error | 只能包含行内内容的元素（p、h1–h4、dt、caption）中嵌套了块元素 |
| <a id="SBP-ELM-012"></a>SBP-ELM-012 | core | error | class 属性为空 |
| <a id="SBP-ELM-013"></a>SBP-ELM-013 | core | error | 空元素（hr、br、img）含有文字或子元素 |
| <a id="SBP-STR-001"></a>SBP-STR-001 | core | error | section 的第一个元素不是标题 |
| <a id="SBP-STR-002"></a>SBP-STR-002 | core | error | 标题级别与 section 嵌套深度不一致 |
| <a id="SBP-STR-003"></a>SBP-STR-003 | core | error | 一个 section 有多个自己的标题 |
| <a id="SBP-STR-004"></a>SBP-STR-004 | core | error | id 重复 |
| <a id="SBP-STR-005"></a>SBP-STR-005 | core | error | 内部链接指向不存在的文档或锚点 |
| <a id="SBP-STR-006"></a>SBP-STR-006 | core | warning | aside 没有 epub:type |
| <a id="SBP-STR-007"></a>SBP-STR-007 | core | warning | 文档标题重复（含编号） |
| <a id="SBP-FIG-001"></a>SBP-FIG-001 | core | error | img 缺少 alt 属性 |
| <a id="SBP-FIG-002"></a>SBP-FIG-002 | core | error | figcaption 多于一个或位置错误 |
| <a id="SBP-FIG-003"></a>SBP-FIG-003 | core | error | caption 不是 table 的第一个子元素 |
| <a id="SBP-FIG-004"></a>SBP-FIG-004 | core | warning | figure 中没有图片、表格、公式或代码 |
| <a id="SBP-FIG-005"></a>SBP-FIG-005 | core | warning | alt 是占位文字、书眉或页码，没有说明图的内容 |
| <a id="SBP-LIST-001"></a>SBP-LIST-001 | core | warning | ol 的条目文字开头又写了标号（编号重复） |
| <a id="SBP-LIST-002"></a>SBP-LIST-002 | core | warning | 连续三个以上段落以顺序标号开头，疑似未写成列表 |
| <a id="SBP-LIST-003"></a>SBP-LIST-003 | core | error | ol 或 ul 的直接子元素不是 li，或 li 不在 ol/ul 中（XHTML 内容模型不允许） |
| <a id="SBP-NOTE-001"></a>SBP-NOTE-001 | core | error | 注号不是 a，或指向的不是注释 |
| <a id="SBP-NOTE-002"></a>SBP-NOTE-002 | core | error | 注释没有被任何注号引用 |
| <a id="SBP-NOTE-003"></a>SBP-NOTE-003 | core | error | 注释中有指回正文的链接 |
| <a id="SBP-NOTE-004"></a>SBP-NOTE-004 | core | error | 尾注不在 endnotes 文档的 ol > li 中 |
| <a id="SBP-CTL-001"></a>SBP-CTL-001 | core | error | 正文中出现制作控件文字 |
| <a id="SBP-CTL-002"></a>SBP-CTL-002 | core | error | pagebreak 不为空，或缺少 id/title |
| <a id="SBP-CTL-003"></a>SBP-CTL-003 | core | error | 链接指向原件页面（PDF 页码等） |
| <a id="SBP-CTL-004"></a>SBP-CTL-004 | core | error | pagebreak 的 title 不是印刷页码 |
| <a id="SBP-CTL-005"></a>SBP-CTL-005 | core | error | alt 或 title 中含有制作信息（PDF 页码、原页等） |
| <a id="SBP-SRC-001"></a>SBP-SRC-001 | core | warning | 转换时删除了未经复核的出版社 class（book.toml [conversion]） |
| <a id="SBP-SRC-002"></a>SBP-SRC-002 | core | error | 正文中有 OCR 或程序的原始数据（如 {'bbox': …}） |
| <a id="SBP-SRC-003"></a>SBP-SRC-003 | core | warning | 段落疑似在原书换页处被切断 |
| <a id="SBP-SRC-004"></a>SBP-SRC-004 | core | warning | 位置由转换器推断（sbp-inferred），需要人工复核 |
| <a id="SBP-SRC-005"></a>SBP-SRC-005 | core | warning | [conversion] 没有记录原件的 input_sha256 |
| <a id="SBP-ZH-001"></a>SBP-ZH-001 | zh | error | 中文与西文、数字之间或中文标点两侧有空格 |
| <a id="SBP-ZH-002"></a>SBP-ZH-002 | zh | warning | 中文语境中使用半角标点 |
| <a id="SBP-ZH-003"></a>SBP-ZH-003 | zh | warning | 中文语境中使用直引号 |
| <a id="SBP-ZH-004"></a>SBP-ZH-004 | zh | warning | 省略号、破折号写法不规范 |
| <a id="SBP-ZH-005"></a>SBP-ZH-005 | zh | warning | 文字中间有孤立的全角空格（可能是转码缺字或注号残留） |
| <a id="SBP-ZH-006"></a>SBP-ZH-006 | zh | warning | 成对括号宽度不一致（一半全角、一半半角） |
| <a id="SBP-A11Y-001"></a>SBP-A11Y-001 | a11y | warning | 图片的 alt 为空，且不在带图注的 figure 内：需确认是装饰图 |
| <a id="SBP-A11Y-002"></a>SBP-A11Y-002 | a11y | error | 表格没有 th 表头单元格 |
| <a id="SBP-ANC-001"></a>SBP-ANC-001 | anchors | error | 可寻址元素（标题、段落、列表项、图、表、注释等）缺少 id |
| <a id="SBP-EPUB-001"></a>SBP-EPUB-001 | core | error | EPUB 中没有 SBP 声明：缺少 META-INF/sbp/book.toml 或 OPF 的 sbp:version |
| <a id="SBP-EPUB-002"></a>SBP-EPUB-002 | core | error | OPF 的阅读顺序与 book.toml 的 spine 不一致 |
| <a id="SBP-EPUB-003"></a>SBP-EPUB-003 | core | error | EPUB 含有脚本或远程资源 |
| <a id="SBP-EPUB-004"></a>SBP-EPUB-004 | core | error | role 与 epub:type 不一致（role 只能按 11.1 的映射表生成） |

## 11. 构建：从 SBP 源到 SBP EPUB

下列内容由构建器根据源文件生成，源文件不得手写，以保证单一来源：

| 内容 | 生成依据 |
| --- | --- |
| DPUB-ARIA `role` | `epub:type`，按 11.1 的映射表 |
| EPUB 导航文档（toc） | 各文档的标题；`h1` 为一级，`h2` 为二级；有 `sbp-num` 时显示在标题前 |
| 页码表（page-list） | `span[epub:type=pagebreak]` 的 `title` |
| landmarks | 第一个正文类型的文档 |
| 中西文间距 | HTML：CSS `text-autospace`；EPUB：在边界插入 `span.sbp-autospace`（内含 U+2005），并关闭 `text-autospace` 以免重复 |
| 西文撇号 | 中文文本里西文字母之间的 `’` 包成 `span.sbp-latin`，由主题指定西文字体 |
| SBP 声明 | `[sbp] version` 与 `modules`，写进 OPF（11.2） |
| 权利声明 | `[rights]`，写成 `dc:rights` 与 TDMRep 属性（2.1） |
| 无障碍元数据 | `accessMode`；`accessModeSufficient`（6.2）；`accessibilityFeature`（结构导航、目录、阅读顺序，有页码时加页码导航）；`accessibilityHazard`；`accessibilitySummary` |
| 样式表链接、图片懒加载等 | 主题与输出格式 |
| 有序列表的标号 | `ol` 的 `type`、`start`、`li@value` |

`accessibilityHazard` 的依据：元素白名单不含音频、视频和脚本，所以没有声音和运动模拟方面的风险，写 `none`。书中有 GIF、APNG 或 WebP 图片时可能含动画，改写为 `noSoundHazard`、`noMotionSimulationHazard`、`unknownFlashingHazard`。

### 11.1 `epub:type` 到 DPUB-ARIA 的映射

| `epub:type` | `role` | 写在哪些元素上 |
| --- | --- | --- |
| `acknowledgments` | `doc-acknowledgments` | `section` |
| `afterword` | `doc-afterword` | `section` |
| `appendix` | `doc-appendix` | `section` |
| `bibliography` | `doc-bibliography` | `section` |
| `chapter` | `doc-chapter` | `section` |
| `colophon` | `doc-colophon` | `section` |
| `conclusion` | `doc-conclusion` | `section` |
| `credit` | `doc-credit` | `p` `span` |
| `dedication` | `doc-dedication` | `section` |
| `endnotes` | `doc-endnotes` | `section` |
| `epigraph` | `doc-epigraph` | `section` `blockquote` |
| `epilogue` | `doc-epilogue` | `section` |
| `example` | `doc-example` | `section` `aside` `div` |
| `footnote` | `doc-footnote` | `aside` |
| `foreword` | `doc-foreword` | `section` |
| `glossary` | `doc-glossary` | `section` |
| `index` | `doc-index` | `section` |
| `introduction` | `doc-introduction` | `section` |
| `noteref` | `doc-noteref` | `a` |
| `notice` | `doc-notice` | `section`（`aside` 上不写：HTML 的 ARIA 规则不允许，EPUB 校验报 RSC-005） |
| `pagebreak` | `doc-pagebreak` | `span` |
| `part` | `doc-part` | `section` |
| `preface` | `doc-preface` | `section` |
| `prologue` | `doc-prologue` | `section` |
| `pullquote` | `doc-pullquote` | `aside` `blockquote` |
| `subtitle` | `doc-subtitle` | `p` `span` |
| `tip` | `doc-tip` | `aside` |

- 一个元素有多个 `epub:type` 值时，取第一个有对应角色的值。
- 没有对应角色、不写 `role` 的类型：`titlepage`、`halftitlepage`、`copyright-page`、`contributors`、`sidebar`、`subchapter`、`practice`、`practices`、`learning-objectives`、`summary`、`frontmatter`、`bodymatter`、`backmatter` 和全部 `index-*`。
- `endnote`（`li`）不写角色：`doc-endnote` 在 DPUB-ARIA 1.1 中已废弃，尾注所在的 `section` 写 `doc-endnotes`。
- `pagebreak` 另写 `aria-label`，值取 `title`。
- 机读版本在 `vocab.json` 的 `roles` 中。

### 11.2 SBP EPUB 的包结构与还原

- OPF 与内容文档在同一目录；内容文档沿用源文件名；图片在 `images/`；封面是 `cover.<扩展名>`；导航文档是 `nav.xhtml`。
- OPF 的 `package` 元素声明前缀 `sbp: https://ubik42.github.io/semantic-book-profile/ns#`，`metadata` 中写：

```xml
<meta property="sbp:version">0.7</meta>
<meta property="sbp:modules">core zh</meta>
```

- `META-INF/sbp/book.toml` 是源目录 `book.toml` 的原样副本；有修正记录时，`META-INF/sbp/corrections.toml` 同样随包分发。缺少声明时 lint 报 SBP-EPUB-001。
- OPF 的阅读顺序与 `book.toml` 的 `spine` 相同（SBP-EPUB-002）。
- 包内没有脚本和远程资源（SBP-EPUB-003）。样式表和字体由主题决定，不在 SBP 的检查范围内。
- 还原：从内容文档中去掉下列节点，得到的文档必须与源文件相同：
  - `head` 中的样式表 `link`；
  - `span.sbp-autospace`，连同其中的空白字符；
  - `span.sbp-latin` 的标签（保留其中的文字）；
  - 全部 `role`，以及 `pagebreak` 上的 `aria-label`；
  - 标题上形如 `sbp-h<数字>` 的 `id`。
- 还原前，每个元素的 `role` 必须等于 11.1 的映射结果（SBP-EPUB-004）。
- `sbp_lint.py book.epub` 按上述步骤还原后检查。
- `book.toml` 中有 `source` 说明和 `[conversion]`（原件文件名与 sha256）。公开分发 EPUB 之前，应当确认其中没有不该公开的信息。

## 12. 规范文本与内容单元

读书的程序（检索、摘要、引用定位）需要从一本书得到同一份文字，不论它拿到的是 SBP 源还是 SBP EPUB，也不论用什么语言实现。本节规定这份文字。参考实现是 `sbp_text.py`。

### 12.1 规范文本

一个元素的规范文本按下列步骤得到：

1. 按文档顺序连接元素内的文字，下列内容不计入：
   - 构建器生成的 `span.sbp-autospace`（整个去掉）；`span.sbp-latin` 只去掉标签；
   - 注号 `a[epub:type=noteref]` 和页码锚点 `span[epub:type=pagebreak]`；
   - 注音的 `rt`、`rp`；
   - 嵌套的块元素，它们是独立的内容单元（12.2）。
2. `br` 记为换行符 U+000A；`img` 记为它的 `alt`；`math` 记为 `alttext` 属性，没有该属性时记为其中的文字；`svg` 不产生文字。编号和标签（`sbp-num`、`sbp-label`）之后记一个空格，与后面的文字分开（`第1章 每段文字的角色`）。
3. `pre` 的文字原样保留，只去掉首尾的换行。其他元素：`br` 分出的每一行中，连续的空白（含源文件里的换行）折叠为一个空格，去掉行首行尾的空白，去掉空行。
4. 结果做 Unicode NFC 规范化。

`table` 的规范文本：每个 `tr` 一行，单元格之间用制表符 U+0009 分隔；单元格内的块元素之间用一个空格分隔。

### 12.2 内容单元

一本书按阅读顺序（`spine` 的顺序，文档内按文档顺序）切成内容单元。下列元素各成一个单元；规范文本为空的单元不输出，图片除外。

| 元素 | `kind` |
| --- | --- |
| `h1`–`h4` | `heading` |
| `p`、`address` | `paragraph` |
| `li` | `list-item` |
| `dt` / `dd` | `term` / `definition` |
| `pre` | `code` |
| `figcaption`、`caption` | `caption` |
| `table` | `table` |
| `img` | `image`；行内图片不单独成单元，它的 `alt` 属于所在单元 |

表格整体是一个单元，内部不再切分。

每个单元带下列字段：

| 字段 | 内容 |
| --- | --- |
| `doc` | 文档文件名 |
| `id` | 元素的 `id`，没有时为 `null`；`doc` 与 `id` 合起来就是 5.1 的地址 |
| `kind` | 见上表 |
| `text` | 规范文本（12.1） |
| `context` | 祖先容器的角色，由外到内。每个祖先取 `epub:type` 的第一个值；没有时取它的 SBP 类名或扩展类名；两者都没有的 `blockquote`、`figure`、`ol`、`ul`、`dl` 取元素名 |
| `headings` | 所在各级 `section` 的标题，由外到内 |
| `page` | 单元开始处的印刷页码，即此前最近一个 `pagebreak` 的 `title`，跨文档延续；此前没有页码锚点时为 `null` |
| `lang` | 生效的语言标签，小写 |
| `level` | 标题级别，只用于 `heading` |
| `src` | 图片路径，只用于 `image` |
| `notes` | 单元内各注号指向的注释地址，没有注号时不写 |
| `inferred` | 单元内有 `sbp-inferred` 标记时为 `true`，否则不写 |

- 交换格式是 JSON Lines：每行一个单元，UTF-8。
- 用法示例：去掉 `context` 中含 `footnote`、`endnotes` 的单元，得到不含注释的正文；按 `headings` 聚合，得到按章节的切分；`doc`、`id` 和 `page` 构成一条引文的出处。

## 13. 修订记录

- v0.7（2026-12-19）：面向交换与机器读取的修订。规定两个一致性对象：SBP 源与 SBP EPUB，EPUB 携带 SBP 声明和修正记录，可以还原成源并用同一套规则检查（第 1 节、11.2）；一致性等级改为核心加模块 `zh`、`a11y`、`anchors`（第 10 节）；新增锚点（5.1）、无障碍模块（6.2）、权利声明 `[rights]`（2.1）、`epub:type` 到 DPUB-ARIA 的映射表（11.1，新增 `notice` → `doc-notice`）、规范文本与内容单元（第 12 节）；说明严重程度与“必须”“应当”的对应；`accessibilityHazard` 与 `accessModeSufficient` 改为按内容推出；`sbp-latin` 与 `sbp-h<数字>` 列为构建器专用。新增 8 条规则：SBP-PKG-010、SBP-A11Y-001/002、SBP-ANC-001、SBP-EPUB-001～004，共 69 条（0.6.1、0.6.2 记载的 60 条少计了 1 条，实际是 61 条）。
- v0.7.1（2026-12-24）：新增 SBP-ELM-013（hr、br、img 含文字或子元素：XHTML 能解析，EPUB 校验报 RSC-005），共 70 条。11.1 映射表更正：`notice` 的 `doc-notice` 只写在 `section` 上，`aside` 不写。

- v0.6.2（2026-12-15）：根据《关卡设计的建筑学方法》修订。尾注按原书注号分组（第 7 节）；SBP-LIST-003 同时检查 li 不在 ol/ul 中的情况（规则数不变）。
- v0.6.1（2026-11-29）：书目元数据。book.toml 增加 `edition`、`series`、`series_index`、`category`、`subjects`、`description`、`cover`、`original_date`；`date` 明确为本版出版时间；构建器写入 OPF 与 HTML 首页；新增 SBP-PKG-008、009（共 60 条）。
- v0.6（2026-11-29）：根据 14 本书的转换结果修订。新增原样保留区（8.1，`sbp-verbatim`，`copyright-page` 全文）；新增列表规则（6.1，`sbp-labeled`）；`alt` 不得用占位文字和书眉，有图注时可以为空；新增结构修正记录（9.2 `kind = "structure"`）和原件不可变规则（9.5）；成对括号同宽，`code` 外的代码片段改为 `code`；内容模型与空 `class` 检查；新增 7 条规则（共 58 条）。
- v0.5（2026-11-28）：根据 8 本书的试用结果修订。新增第 9 节（转换复核、修正记录、推断、来源遗留）；尾注改为 `endnotes` 文档内的 `ol > li`；`pagebreak` 只写印刷页码；`alt`/`title` 不得含制作信息；行间公式写 `display="block"`；词表增加 `practice`、`practices`、`learning-objectives`、`summary`、`sbp-keypoint`、`sbp-terms`、`sbp-signature`、`sbp-inferred` 与 `code` 的 `language-*`；中文规则跳过标了外文 `lang` 的片段；新增 10 条规则（共 51 条）。
- v0.4（2026-11-28）：增加 `sbp-indent-1`～`3`；book.toml 增加 `date`、`original_title`、`privacy`、`extensions`；新增第 10 节；“↩”计入制作控件（SBP-CTL-001）。
- v0.3（2026-11-28）：首个编号规则版本，41 条规则。

