# P0 外屏字号独立验收草案（未启用）

`OUTER_ONLY.review.json` 对两个固定 Git blob 的九处唯一文本替换已正反核对。仅测试专用 `P0_P2_FONT_OUTER` 和 `SHELF76`，唯一方法 `DuoReaderUITests/ShelfAtlasTests/testShelfPage2FontOuter()`。正式书架打开《雾港来信》、第2页，真正调整字号 20→22；在面板关闭后核对原句与外屏，单段 `p0-font-cover` 原始录像，不涉及星图、归架或展开，不需要内屏同时录像。

仅用于已独立确认闭合的拥有者 Duo、正式 Xcode/SDK 27.3/27C47、可确认 LCD 映射。沿用同一次唯一 xctestrun、指定设备目的地、无旧结果/录屏、真实 recorder Ready/ACK 清理等约束。不得因无 hinge 操作而取消闭合姿态的独立验证。录像和完整结果树需收集、解码，实际字形变化和原句必须独立目视，不能仅凭文本标签、命令或该草案判通过。尚未编译 Swift、未执行 XCTest，也无实际新原片。
