# 工程约束

- 本仓库公开。只提交公版书或有权分享的内容；受版权保护的书只在本地 `work/`（已忽略）中处理。
- 规范在 `spec/SBP_SPEC.md`；改规则时同步 `tools/sbp_lint.py` 的 RULES 与规范第 10 节规则表（`--list-rules` 的输出），在第 13 节记修订和 `CHANGELOG.md`，并在 `tests/conformance/cases.toml` 为新规则加样例。
- `spec/SBP_SPEC.md`、`spec/PIPELINE.md`、`spec/vocab.json`、`spec/categories.tsv`、`tools/sbp_*.py` 和主题 CSS 由上游工作区的同步脚本生成，不在本仓库直接修改；本仓库维护 README、RATIONALE、CHANGELOG、`examples/`、`tests/`、`spec/schema/`、`tools/html_shell.py`。
- 映射表每条规则写 `note`；`[[replace]]` 只用于有证据的文字错误，并注明对照来源。
- 修改检查器、转换器或构建器后，运行 `python -m unittest discover -s tests`，并按 `examples/README.md` 重新生成示例，确认 lint 0 error、0 warning，epubcheck 0 warning。
