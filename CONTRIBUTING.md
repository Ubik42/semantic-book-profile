# 贡献指南（Contributing）

SBP 是工作草案，规范与工具由维护者按试点结果修订。下面说明 issue 与 pull request 的处理方式和仓库约束。

## 反馈问题

- **规范或工具的缺陷**：用 [Bug report](https://github.com/Ubik42/semantic-book-profile/issues/new?template=bug_report.md) 模板，附 `sbp_lint.py` 的输出、出错的源文件片段和运行环境。
- **规则提议**：用 [Rule proposal](https://github.com/Ubik42/semantic-book-profile/issues/new?template=rule_proposal.md) 模板，写清要解决的问题、建议的规则文字、正反例和可否自动检查。
- 安全问题按 [SECURITY.md](SECURITY.md) 私下报告，不开公开 issue。

## 仓库约束

- 只提交公版书或有权分享的内容。受版权保护的书只在本地 `work/`（已忽略）中处理，issue 中也只贴必要的最小片段。
- 规范在 `spec/SBP_SPEC.md`。改规则时同步 `tools/sbp_lint.py` 的 `RULES` 与规范第 10 节的规则表，在第 13 节记修订，并在 `tests/conformance/cases.toml` 为新规则加样例。规则 ID 一经发布不复用。
- 映射表每条规则写 `note`；`[[replace]]` 只用于有证据的文字错误，并注明对照来源。
- 修改检查器、转换器或构建器后，运行一致性样例，并确认示例书 lint 0 error、epubcheck 0 warning。

## Pull request

1. 一个 PR 只做一件事，标题说明改了什么。
2. 运行检查：

   ```bash
   python -m unittest discover -s tests
   python tools/sbp_lint.py examples/minimal/source
   ```

3. 按 PR 模板填写改动说明与检查结果。

参与本项目即表示同意遵守 [行为准则](CODE_OF_CONDUCT.md)。
