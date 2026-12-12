# DuoReader 原生测试版（第1步）

无 Mac 路线：GitHub Actions 云构建 unsigned IPA → SideStore/AltStore 用免费 Apple ID 签名装到 iPhone Duo（7天/3 App 限制，SideStore 可手机刷新）。

## 流程
1. 本目录推到 GitHub 仓库（私有即可）。
2. Actions 自动跑 `.github/workflows/build.yml`（macos-15 + XcodeGen + xcodebuild 无签名），产物 `DuoReader-unsigned.ipa` 在 Artifacts 下载。
3. 手机装 SideStore（一次性电脑配对）或 AltStore，导入 IPA 用免费 Apple ID 签名安装；开启开发者模式（设置→隐私与安全性）。
4. 测效果后决定是否开 $99/年开发者账号（证书1年/TestFlight/上架）。

## 功能（测试版）
整面书架墙缩放找书、点选抽出打开、双页/单页按宽度切换、拖拽翻页、小圆点控件、沉浸全屏。4 本示例书。
后续按规划：RealityKit 多面体书、布料纸张、铰链角度、EPUB 导入。
