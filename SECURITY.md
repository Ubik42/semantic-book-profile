# 安全策略（Security Policy）

## 支持的版本

| 版本 | 是否维护 |
| --- | --- |
| 最新的 `main` 分支（规范 v0.6.x） | 是 |
| 更早的版本 | 否 |

## 报告漏洞

SBP 的工具会解析外部 EPUB、XHTML 与 TOML 文件。如果发现解析、转换或构建过程中的安全问题（例如恶意 EPUB 导致任意文件读写、XML 外部实体注入），请通过 GitHub 的 [私下漏洞报告](https://github.com/Ubik42/semantic-book-profile/security/advisories/new) 提交，不要开公开 issue。

报告中请写明：受影响的工具与版本、复现步骤或最小样例文件、可能的影响。维护者确认后会在修复发布时致谢（报告者同意的情况下）。
