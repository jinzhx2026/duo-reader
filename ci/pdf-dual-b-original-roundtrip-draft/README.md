# 双 PDF · 单册原版往返恢复自适应字号（休眠测试增量）

冻结验证分支 `aa9436507affa6524a13bccfcffdf0fa2fb85c13` 的 `ci/pdf-dual-d09/PDFDualRootTests.swift` blob `c19e12c5ffdced9925a2001f826ad330c24d4cee`。只准备 [四行测试增量](B_ORIGINAL_ROUNDTRIP.review.diff)，不改已选测试、应用、工作流、样本、原件校验或收件。独立在隔离区对相同四处新增内容做正向、逆向和精确原件恢复；候选源码 SHA-256 `6d3e0df1b09f95ed9f367a2fb4b2fbd80f2465c40b364d2a3eb67dc892d7ad01`。Dot 云环境没有现成 swiftc，没有编译或跑模拟器。未来正式应用前重新核对整份 post 与现有运行入口绑定。

实际用例仍是 `DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent`。B 26 磅后切原版，归架重开首先看原版，再直接切重排验证同页 26；A 22 磅和各自书籍、页次、原件、收件及 `02-import` 原片要求保持。录像和测试仍在原授权时限内，超时停止，不延长或误报。具体验收见 [取证手册](../../docs/testing/DUO_273_TEST_RUNBOOK.md)。
