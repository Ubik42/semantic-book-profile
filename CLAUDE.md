# 工程约束

- 本仓库公开。只提交公版书或有权分享的内容；受版权保护的书只在本地 `work/`（已忽略）中处理。
- 规范在 `spec/SBP_SPEC.md`；改规则时同步 `tools/sbp_lint.py` 的 RULES 与规范第 10 节规则表，并在第 12 节记修订和 `CHANGELOG.md`。
- 映射表每条规则写 `note`；`[[replace]]` 只用于有证据的文字错误，并注明对照来源。
- 修改转换器或构建器后，重新生成 `examples/`，确认 lint 0 error、epubcheck 0 warning。
