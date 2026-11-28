# 示范书

两本公版书，用本仓库的工具从古登堡计划的 EPUB 转成 SBP 源，再构建 HTML 阅读版和 EPUB。每本书的目录：

| 文件 | 内容 |
| --- | --- |
| `sbp-source/` | SBP 源：`book.toml`（含转换复核）、内容文档、图片、`corrections.toml`（有文字修正时） |
| `<id>.epub` | 构建出的 EPUB 3（epubcheck 5.4：0 fatal、0 error、0 warning） |
| `html/` | HTML 阅读版，打开 `index.html` 即可阅读 |
| `convert-report.json` | 转换报告：每一步的计数 |
| `lint.json` | lint 结果 |

映射表在 [`maps/`](../maps/)。重新生成：

```bash
python tools/sbp_from_epub.py pg27166-images-3.epub --id nahan-lu-xun
python tools/sbp_lint.py work/nahan-lu-xun/source
python tools/sbp_build.py work/nahan-lu-xun/source --check
```

## 魯迅《吶喊》

| 项目 | 值 |
| --- | --- |
| 原件 | Project Gutenberg [#27166](https://www.gutenberg.org/ebooks/27166)，`pg27166-images-3.epub`，sha256 `0eeecc59…cefe00c6` |
| 版权 | 1923 年初版；作者卒于 1936 年。中国大陆与美国均为公版 |
| 结果 | 15 篇，L2：0 error、0 warning |

原件是由固定宽度纯文本生成的 EPUB：每一行是一个元素，`p`、`h4`、`h5` 混用，段首只有部分带 `margin-top`：

```html
<p id="id00014" style="margin-top: 2em">    有誰從小康人家而墜入困頓的麼，我以為在這途路中，大概可以看見世人的真</p>
<h5 id="id00015">    面目；我要到N進K學堂去了ヾ，仿佛是想走異路，逃異地，去尋求別樣的人們。我</h5>
<p id="id00016">    的母親沒有法，辦了八元的川資，說是由我的自便；然而伊哭了，這正是情理中的</p>
```

SBP 源中是一个段落，假名注号 `ヾ` 已删除：

```html
<p id="id00014">有誰從小康人家而墜入困頓的麼，我以為在這途路中，大概可以看見世人的真面目；我要到N進K學堂去了，仿佛是想走異路……</p>
```

转换做了什么（详见 [映射表](../maps/nahan-lu-xun.sbp-map.toml)）：

- 重排：1,505 行并成段落。判断规则是“显示宽度短于版心 2 个汉字以上的行结束一段”；篇名、小节号单独成段。
- 删除每篇末尾的“注釋”及正文中的注号。这些注释出自 1981 年版《魯迅全集》编者，不是公版内容。
- 修正转码错误：原件由 GB 编码转为 Big5 时，Big5 里没有的字变成了乱码或全角空格。《社戲》4 段乱码对照维基文库修正；“桕”“猹”等缺字按上下文补回。全部修正记录在 SBP 源的 [`corrections.toml`](nahan-lu-xun/sbp-source/corrections.toml) 中，每条有原文、修正和依据。周围用字保持原件原样，不做繁简或异体字统一。
- 篇目顺序：原件顺序与通行本不同，按 1930 年后通行本排序（不含《不周山》）。

## Mary Shelley, *Frankenstein*

| 项目 | 值 |
| --- | --- |
| 原件 | Project Gutenberg [#42324](https://www.gutenberg.org/ebooks/42324)（1831 年版影印本录入，含插图） |
| 版权 | 1831 年出版，公版 |
| 结果 | 32 个文档（书名页、作者导言、序言、4 封信、24 章、注释），L2：0 error、0 warning |

诗行的缩进层级在原件中是 `span.i0`/`span.i1`；SBP 中改为语义类名：

```html
<!-- 原件 -->
<div class="poem"><div class="stanza">
<span class="i0">"Like one who, on a lonely road,<br/></span>
<span class="i1">Doth walk in fear and dread,<br/></span>

<!-- SBP -->
<div class="sbp-verse"><p>
<span class="sbp-line">"Like one who, on a lonely road,<br/></span>
<span class="sbp-line sbp-indent-1">Doth walk in fear and dread,<br/></span>
```

转换做了什么（详见 [映射表](../maps/frankenstein-shelley.sbp-map.toml)）：

- 书名页：原件用 `h1`/`h3` 做排版效果（“OR,” 是 `h3`），改为一个标题加副标题与作者行；扉页图和卷首插图并入书名页。
- 删除正文前重复的半书名。
- 插图：`div.figcenter` 与紧跟的 `h3` 说明合成 `figure`/`figcaption`；去掉指向“大图包装页”的链接。
- 注释：书末三条注释集中到独立的“Notes”文档（`section[epub:type=endnotes] > ol > li`），注号改为 `noteref`，删除注释里指回正文的 `[1]` 链接。

## 古登堡计划的文字

两本书都删除了古登堡计划的页眉、许可证和商标文字（[共用规则](../maps/shared/gutenberg.sbp-map.toml)）。按 Project Gutenberg 许可证第 1.C 节，去掉这些内容后剩下的是公版文本；`book.toml` 的 `source` 字段注明了录入来源。
