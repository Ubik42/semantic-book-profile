# 参考主题

| 文件 | 用途 |
| --- | --- |
| `sbp.css` | 内容样式，HTML 与 EPUB 共用。只用 SBP 语义选择器：`[epub\:type~=…]` 与 `sbp-*` 类名 |
| `epub-base.css` | EPUB 的基础层：颜色与字体变量、标题、正文、表格。颜色只用于标题、标签和边线，正文颜色继承阅读器 |
| `../html-book/` | HTML 阅读器外壳：顶栏、侧栏目录、字号、浅色/护眼/深色主题、图片放大、翻页 |

构建 EPUB 时，`sbp_build.py` 把 `sbp.css` 中的 `epub\:type` 改写为 `epub|type`（命名空间选择器），与 `epub-base.css` 合并为 `css/book.css`。

## 写自己的主题

- 选择器只用 SBP 语义（`epub:type`、`sbp-*`）或书中声明的 `x-` 扩展类名，不依赖元素位置或出版社 class。
- 相邻标题层级至少在字号、字重、字形、间距、位置中有两项可见差异。
- 中西文间距：HTML 用 `text-autospace`；EPUB 中构建器插入 `span.sbp-autospace`，主题可以调整它的宽度。
- 中文不以斜体作为唯一强调手段。
- 检查深色主题和阅读器覆盖字体、字号后的效果。
