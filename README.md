# 知树阅读 DuoReader

[开发交接、验收状态与下一步](HANDOFF.md) · 请从 `codex/duoreader-verification` 分支接手。

无 Mac 路线：GitHub Actions 云构建 unsigned IPA → SideStore/AltStore 用免费 Apple ID 签名装到 iPhone Duo（7天/3 App 限制，SideStore 可手机刷新）。

## 验证和打包

1. 推送仅触发 Snapshot test，使用 Xcode 27.1 构建 Duo 模拟器版本。工作流成功不代表十项验收通过。
2. 只有同一提交通过十项验收并复核真机表现后，才可手动运行 Build unsigned IPA。选择已验收的版本，输入完整提交 SHA 并确认 10/10。SHA 不匹配或未确认时不会打包。
3. 通过验收的未签名包可用免费 Apple ID 侧载。定稿后恢复私有仓库。
