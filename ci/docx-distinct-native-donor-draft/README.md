# DOCX A/B 原生 Files 供件与用例绑定草案

[新的 A/B XCTest 源码](https://github.com/jinzhx2026/duo-reader/actions/runs/52248704000)已经在 Xcode 27.3 云 Mac 通过实际类型检查。这里把两个不同句子的测试选择器、合成原件和真正系统 Files 复制流程配成可复核的源码组合；不修改 App、不生成 DOCX 文件、不触发云作业。

```sh
python3 -B ci/docx-distinct-native-donor-draft/donor_scope.py /path/to/verified-checkout /path/to/generated-ab-test.swift /fresh/outside/path
```

检查预期 837195 字节及原件摘要、原供件只改两个文件名绑定及一个工程资源、`asCopy: true` 未变、录屏请求起止保持 01-export/02-import，分别绑定单用例和独立的模拟器租约。源正例及三个拦截反例已复验。下一步接合规的同次原片接收与独立核验，不能复用旧用例的回执或将段落可见当成同一句；尚无实际导入、重开或录屏证据。
