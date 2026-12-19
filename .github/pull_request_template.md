## 改动

<!-- 改了什么、为什么 -->

## 检查

- [ ] 改规则时已同步 `tools/sbp_lint.py` 的 `RULES`、规范第 10 节规则表与第 13 节修订记录，并在 `tests/conformance/cases.toml` 加了样例
- [ ] `python -m unittest discover -s tests` 通过，相关书目 lint 0 error
- [ ] 构建出的 EPUB 通过 epubcheck，0 warning
- [ ] 只包含公版、原创或有权分享的内容
