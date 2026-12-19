# SBP 元数据词表

前缀：`sbp: https://ubik42.github.io/semantic-book-profile/ns#`

这个前缀用在 SBP EPUB 的包文档（OPF）中，声明这本书按哪个版本的 Semantic Book Profile 构建、符合哪些模块。规则见[规范 11.2 节](../spec/SBP_SPEC.md)。

| 属性 | 值 | 含义 |
| --- | --- | --- |
| <a id="version"></a>`sbp:version` | 版本号，例如 `0.7` | 构建这本书时依据的 SBP 规范版本，取自 `book.toml` 的 `[sbp] version` |
| <a id="modules"></a>`sbp:modules` | 空格分隔的模块名，例如 `core zh anchors` | 这本书声明符合的模块；`core` 总是在内。模块的范围见规范第 10 节 |

```xml
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"
         prefix="sbp: https://ubik42.github.io/semantic-book-profile/ns#">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    …
    <meta property="sbp:version">0.7</meta>
    <meta property="sbp:modules">core zh anchors</meta>
  </metadata>
  …
</package>
```

声明本身不证明符合：用 `sbp_lint.py book.epub` 检查。同一个包的 `META-INF/sbp/book.toml` 是完整的声明，`META-INF/sbp/corrections.toml` 是修正记录。
