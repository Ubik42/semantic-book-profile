# SBP 转换、检查与构建

本文件说明把一本书变成 SBP 源、检查它、再构建成 HTML 阅读版和 EPUB 的工具链。内容规则见 [SBP_SPEC](SBP_SPEC.md)；参考主题见 [templates/sbp-theme](../templates/sbp-theme/README.md)。

## 流程

```
原件（任意 EPUB 2/3；PDF 先用 OCR 或提取工具转成 XHTML/EPUB）
  → 转换：sbp_from_epub.py                                    work/<id>/source/
  → 检查：sbp_lint.py（error 必须为 0）                           work/<id>/review/sbp/lint.json
  → 构建：sbp_build.py --check                                 work/<id>/exports/sbp-html/、<id>.epub
```


转换分两层，分工固定：

| 层 | 由谁决定 | 内容 |
| --- | --- | --- |
| 书的映射表 `maps/<id>.sbp-map.toml` | AI（或人）阅读源文件与渲染后判断 | 每种出版社标记的真实角色、需要删除的制作遗留、文字修正、篇目类型与顺序 |
| 通用转换 `tools/sbp_convert.py` | 确定性程序 | 词表过滤、分节与拆章、标题级别、注释推断、页码锚点、中文标点与间距、链接与图片 |

映射表里的每条规则写 `note`，说明判断依据。映射表不改写正文措辞；文字修正（`[[replace]]`）只用于转码乱字、OCR 泄漏等有证据的错误，并注明对照来源。

## 命令

| 任务 | 命令 |
| --- | --- |
| 任意 EPUB → SBP | `python tools/sbp_from_epub.py <book.epub> --id <id>`（映射表默认 `maps/<id>.sbp-map.toml`） |
| 检查 | `python tools/sbp_lint.py <work/<id>/source 或 book.epub> [--modules zh,a11y,anchors] [--json out.json]`；模块默认取 `book.toml` 的声明；`--list-rules` 输出规则表，`--dump-vocab` 输出机读词表 |
| 规范文本与内容单元 | `python tools/sbp_text.py <work/<id>/source 或 book.epub> [--format jsonl\|text] [--out FILE]`（SBP 第 12 节） |
| 锚点 | `python tools/sbp_anchors.py assign work/<id>/source` 给没有 `id` 的可寻址元素分配 `id`，并在 `book.toml` 声明 `anchors`；`python tools/sbp_anchors.py diff <旧版> <新版>` 检查已发布的 `id` 是否保留（SBP 5.1） |
| 文字覆盖（EPUB 输入） | `python tools/sbp_coverage.py <input.epub> work/<id>/source [--changes]` |
| 单独构建 | `python tools/sbp_build.py work/<id>/source --format html\|epub\|both [--front front.html] --check` |

`sbp_from_epub.py` 先把原件复制到 `work/<id>/sources/` 并写 sha256；归档中已有同名而内容不同的文件时停止（SBP 9.5）。重新转换时从归档读取原件，不从成品目录读取。`--check` 调用 epubcheck（环境变量 `SBP_EPUBCHECK` 指向 `epubcheck.jar`，`SBP_JAVA` 指向 java，默认用 PATH 中的 java）；EPUB 必须 0 fatal、0 error、0 warning。


## 映射表格式

```toml
include = ["shared/gutenberg.sbp-map.toml"]   # 共用规则（相对映射表所在目录），先于本书规则执行

[book]          # 覆盖或补充 OPF 元数据，写入 book.toml
title = "吶喊"
privacy = "public-domain"
extensions = { "x-mix-keypoint" = "要点句" }

[options]
split_br = true          # 含 br 的段落：≥3 个短行转列表，否则每行一段
bullets_to_list = true   # 以 · • - 开头的连续段落转 ul
numbered_to_list = true  # 连续编号段落（1. 2. 3.、（1）（2）、(a)(b)，依次加一）转 ol；在 split_br 之后执行，分页锚点放进前一条目；拆掉外层 div 后再执行一次（各项原在不同 div 时）
merge_split_paragraphs = true   # 默认开启：合并在原书换页处切断的段落（分页记号或 page_gap 记号两侧；中间的页下注移到合并后的段落之后）
replace_after_cleanup = true   # OCR 文本：中文空格与标点清理之后再执行一次 [[replace]]（校读片段按清理后的文字写成；替换结果不能再次匹配自身）
merge_unfinished = true  # OCR 文本：没有记号时，句中结束的普通段落（20 字以上）也与下一段合并
code_pattern = '[A-Za-z_]\w*\([^()\s]*\)'   # 正文中以纯文字写出的代码：包成 code，标点保持半角
page_refs = true         # 默认开启：正文“见第 N 页”“第 N、M 页”“第 N–M 页”链接到印刷页码锚点 page-N（书中有该锚点时）；标题、链接内文字和属性不处理，“第1册第N页”这类指向别卷的不链接；链接数记入 convert-report 的 page_ref_links

[review]                 # 复核清单：这些被删除的出版社 class 只控制外观（fnmatch 通配）
drop_ok = ["p.paraindent1", "ul.disc", "h1.*"]
note = "判断依据"

[reflow]                 # 硬换行纯文本：每行一个元素时重排成段落
line_tags = ["p", "h4", "h5"]
start_style = "margin-top"
standalone = '^(篇名|一|二)$'

[[lint_allow]]           # 复核后确认的例外，写入 book.toml 的 [[lint.allow]]
rule = "SBP-SRC-004"
file = "014-chapter.xhtml"
reason = "已对照原书第 482 页：原书有注无号"

[[replace]]              # 文字替换，在结构判断之前执行；必须写 note
pattern = '冬冬\?\s*諾南歟'
with = "冬冬喤喤的響"
note = "社戲：转码乱字，对照维基文库"

[[rule]]                 # 元素规则：按文档顺序，每个元素取第一条匹配的规则
tag = "aside"
class = "audio-box"      # 整串精确匹配出版社原 class
set_type = "sidebar"
set_class = "x-mix-audio"
note = "音频示例框"

[[insert]]               # 补回原件缺失的元素（OCR 丢失的标题）；必须写 basis，自动记为结构修正
file = "EPUB/text/front.xhtml"
after = "pdf-0007"        # 或 before：源文件中的元素 id；into：插为该元素（例如 section）的第一个子元素；into = ":body" 指源文件 body 本身（元素都没有 id 时，如 Calibre 产物）
# before_text = '和光中学'   # 代替 before：元素没有 id 时，插在文字完整匹配此正则的第一个段落或标题之前（可加 file 限定）
tag = "h1"
text = "中文版序"
basis = "原书 PDF 第 7 页页首标题图"
# html = '''<blockquote>…</blockquote>'''   # 代替 tag/text：插入一段块级片段（原书只以图片呈现的文字的译文）

[[doc]]                  # 文档规则：拆章之后执行
heading = '^第[一二三]部分'
type = "part"
keep_empty = true
```

`[[doc]] heading` 匹配的是规整后的标题文字：全角空格已换成半角空格，标题后可能带换行，正则里用 `\s` 和 `\s*$`。同名篇目（同题作文、同名词牌）用 `file` + `title` 给目录标题加区分（如作者名）。

源文件和 `[[doc]]` 规则都没有给出文档类型时，`sbp_convert.py` 按标题整行识别常见书前书后文档（`DEFAULT_DOC_HEADINGS`：版权信息、献词、序、前言、引言、后记、尾声、楔子、致谢与图片来源、撰稿人与作者简介、术语表、参考文献、索引、附录，及对应英文），其余默认 `chapter`。映射表只需为这张表以外的标题写 `[[doc]]` 规则。

元素规则默认只执行第一条匹配的规则。规则写 `continue = true` 时，后面匹配的规则继续执行（例如先改类名、再并入列表）。`merge_into_previous` 把续段并入上一段后，上一段会再匹配一次规则（例如并回释义后再 `split_term`）。

元素规则的匹配字段与动作：

| 匹配 | 含义 |
| --- | --- |
| `tag`、`class`、`id` | 元素名；出版社原 class 整串；id |
| `class_re` | 出版社原 class 的正则（同一角色有多个变体 class 时，如引文首行、中间行、末行各用一个 class；配合 `wrap_run` 把它们包进同一个容器） |
| `src` | 图片 `src` 的正则（不分大小写），用于同一 class 下不同的小图 |
| `parent` | 父元素 `tag` 或 `tag.class串`（按原 class 匹配） |
| `file` | 源文件路径 glob |
| `only_child`、`contains`、`not_contains` | 只含某个子元素；含有某种后代（`contains` 可写 `标签.原 class`，如 `li.Biblio`）；不含某种后代 |
| `text` | 元素文字的正则 |
| `attr` | 源属性的正则表（每项整值匹配），用于没有 class、靠 `height`、`align`、`size` 区分角色的 MOBI 转出文件，例如 `attr = { height = "6pt", align = "center" }` |
| `contains_attr` | 某个后代元素的源属性符合正则表（每项部分匹配），用于样式全写在内联 `style` 里的网页导出（得到 APP）：例如图注段落 `contains_attr = { style = "FZFangSong.*text-align:center" }` |

| 动作 | 含义 |
| --- | --- |
| `rename`、`set_class`、`set_type` | 改元素名、SBP 类名、`epub:type`（`""` 表示删除） |
| `unwrap`、`drop`、`drop_until` | 去掉外层；删除；删除到文字匹配某正则的兄弟元素为止 |
| `page_gap` | 页间空行或不带页码的页眉：改为临时记号，两侧被页切开的段落合并后删除 |
| `flatten` | 只保留纯文本 |
| `set_attr` | 写属性（表），例如被正文隔开的单项 `ol` 续号：`set_attr = { start = 2 }` |
| `anchor_from`、`anchor_prefix` | 词条段：取其中某元素（`span[@lang='en']`）的文字生成锚点 `id`（前缀加小写连字符形式）；全书同名只设第一个 |
| `link_title` | 交叉引用：把元素改成 `a`，`href` 指向 `#` + 前缀 + `title` 的锚点形式（与 `anchor_from` 配对），删去 `title`；目标不存在时链接去掉、保留文字 |
| `sub`、`sub_prefix`、`sub_suffix` | 元素内文字替换；裁掉开头或结尾 |
| `split_br` | 按 br 拆成多段 |
| `break_before` | 在元素前插入场景分隔 `hr`（原书只用段前留白表示分隔时；前面已是 `hr` 或章标题时不插） |
| `as_text` | 把元素换成给定文字（代表字符的小图，例如问卷前的方框换成“☐ ”） |
| `split_term` | “术语：释义”拆成 `dl`（值是分隔符集合） |
| `merge_into_previous` | 并入上一段（原书换页切断的段落），中间的页码锚点移到上一段末尾 |
| `figure_caption_next` | 与下一个指定元素合成 `figure`/`figcaption` |
| `caption_for_next` | 图前的标签段（“例1-1”）：并为后面 `figure` 的 `figcaption`；后面是只含图片的段落时先包成 `figure`。值是允许的后随元素名；`caption_skip` 列出中间可以跳过的元素（`tag.原class`，例如光盘标记） |
| `split_at`、`split_rest` | 一个源元素含两个元素的内容：在正则第一次匹配处切开，后半段按 `split_rest` 生成（`tag`、`class`、`type`、`wrap`、`wrap_type`；`place = "after_parent"` 放到外层容器之后；`take_next = N` 把后随的 N 个元素收进新容器） |
| `wrap`、`wrap_type`、`wrap_class`、`wrap_next` | 把本元素和后随的 `wrap_next` 个元素包进新容器（例如没有外层的题词与出处 → `blockquote[epigraph]`）。加 `wrap_run = true` 时改为：连续被本规则匹配的兄弟元素共用一个容器（例如多段信件、字条、引文） |
| `list_level`、`list`、`list_marker` | 平铺的条目段落：按层级（1、2……）组成嵌套列表，`list` 为 `ol`（默认）或 `ul`。`ol` 的标号规则、连续时由列表生成（`type`、`start`、`li@value`），并从文字中删去；不规则时保留在 `span.sbp-num` 中，列表加 `sbp-labeled`。`list_marker` 是自定义标号正则。紧跟在一个列表之后的第 2 级条目嵌套到该列表的最后一项 |
| `list_continue` | 条目下的续行：并入前一个条目 |
| `index_level` | 平铺的索引段落：1 为主条目，2 为子条目……；连续的条目段落组成嵌套的 `ul[index-entry-list] > li[index-entry]` |
| `set_alt` | 图片说明：看图后写的 `alt`（作用于本元素或其中的图片） |
| `figure_from_previous` | 作为图注，收入前面的 `figure`，或与前面的图片段落合成 `figure` |
| `table_caption` | 与下一段表名合成后续表格的 `caption`；表后没有表格时，作为前一个表格的 `caption` |
| `math_display_block` | 元素内的 MathML 改为 `display="block"`（行间公式） |
| `section_type` | 标题所在的 `section` 设为该类型（例 `practices`） |
| `note_from_marker` | 以 ①、* 等标号开头的页下注：改为 `aside[footnote]`，在前文中找到同一标号并链接（标号可以是文字，也可以是只含该标号的 MathML 公式，即 OCR 写成的 `$^{①}$`）；找不到时注号放在前一段末尾，加 `sbp-inferred` |

按 `file` 指定类型的文档规则在通用转换之前生效，所以索引文档里的 `index-*` 类型不会被当作越界类型删除。

文档规则的字段：`file`、`heading`（按含编号的完整标题匹配）、`index` 用于匹配；`type`、`title`、`order`、`skip`、`merge_next`（并入下一篇）、`nest`（作为小节并入上一篇，标题降一级；用于每章单独成文件的书，例如 Kindle 转出的 EPUB）、`keep_empty`（保留只有标题的文档，例如篇名页）用于设置。

## 通用转换做什么

转换报告 `review/sbp/convert-report.json` 记录每一步的计数，供复核：

- 删除：样式、脚本、`role`/`aria-*`、不在词表中的 class 与 `epub:type`、无语义包装、空段落、块级 `br`、段首全角空格缩进、只有图片的封面页与导航页。
- 结构：补 `section` 层级；拆掉无标题的包装层；顶层有多个同级标题时拆成多个文档；文件中途断开的章节并回上一篇；标题级别按嵌套深度重编；标题开头的编号包成 `span.sbp-num`。
- 注释：推断丢失的 `noteref`，删除注释里的回链，把注释 id 上移到注释容器；以注号为编号的回链（`<a id=…>1. </a>`）删去，id 移到注释上；全书的 `aside[endnote]` 集中成一个 `endnotes.xhtml` 文档（`ol > li`），原书每组连续的注释（一章或章内专栏）各成一节，以所属章标题为 `h2`，使列表序号与注号一致。
- 页码：`pagebreak` 统一为带 `title` 的空 `span`，`title` 取印刷页码（`aria-label` 中“原书 N”也算）；PDF 页序降为普通锚点，保留链接目标。正文里指向原书页码的引用（“见第 72 页”）链接到对应锚点；书中没有该页锚点的引用保持纯文字。
- 段落：合并在原书换页处切断的段落（句中结束 + 页码锚点 + 下一段）。
- 图片与图注：删除 `alt` 中的制作信息（“PDF第32页”）；有图注的图，占位 `alt`（“原书插图”）改为空；图注、表题开头的标签（“例2—1”“图 1.1”）包成 `span.sbp-label`。
- 记录：被删除的 class 种类、未复核的种类、原件文件名与 sha256 写入 `book.toml` 的 `[conversion]`；`[[replace]]` 与 `sub` 规则写为文字修正，`[[insert]]`、`split_at`、`set_alt` 写为结构修正，都在 `corrections.toml` 中随源分发。
- 中文：标点按 GB/T 15834 改为全角（修正、删空格、再修正），成对括号保持同一宽度（包括被行内元素隔开的括号）；`code` 内不改；删除中西文之间与中文标点两侧的空格。`copyright-page` 文档和 `sbp-verbatim` 元素是原样保留区，不做这些规范化。
- 链接与图片：按输出文档重写内部链接；目标被删除时去掉链接、保留文字；图片收集到 `images/` 并统一命名。

## 复核

转换后检查三件事：

1. lint：error 为 0；warning 逐类判断（例如英寸符号 `6"` 属合理例外；外文片段用 `lang` 标出）。SBP-SRC-001 列出的每一种被删除的 class 都要判断：只控制外观的列入 `[review] drop_ok`，有语义的写映射规则。SBP-SRC-004 列出的推断位置逐个对照原书。
2. 文字覆盖：源文件的每个文字块都出现在输出中，缺少的只能是映射表有意删除的内容。`sbp_coverage.py --changes` 另外列出只改了标点或空格的文字块，逐类确认是规范化而不是改坏（例如代码中的分号被改成全角）。
3. 渲染：用 `sbp_build.py` 构建后，查看章首、专栏、图注、注释、诗与表格的实际显示，宽屏与窄屏各看一遍。
