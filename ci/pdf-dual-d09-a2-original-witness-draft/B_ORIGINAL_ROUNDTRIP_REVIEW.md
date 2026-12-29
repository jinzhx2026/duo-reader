# 双书 B 原版往返 · 尚未启用

`B_ORIGINAL_ROUNDTRIP_COMPOSED.review.diff` 基于已组合 A2 和书架条目唯一性检查的测试源码 blob `e0ae473dd8c8edbcd72c99758e7d77623c122cd1`。从固定原始 Swift blob `c19e12c5ffdced9925a2001f826ad330c24d4cee` 用 [组合补丁](COMPOSED_A2_AND_OWNED_ROWS.review.diff) 得到该输入。正向两处唯一定位，反向能恢复基线。

B 在原版模式归架，A 归架重开仍是独立的 22pt，此既有检查不变。B 从书架重开后，在任何模式切换前要求原版且唯一 PDFKit 视图挂载；然后真实切回自适应，原位仍为 26pt。原件摘要和终态检查不变。

没有新增录制时间规则或放宽超时。A2 的扫描页画面区间不能证明 B 的归架前后原版：保留整段同次原片，分别独立核对 B 两次原版画面和 26pt 回切，不具备稳定画面就留待验。未编译 Swift 或运行模拟器。

## B 两段原版的取证定位

可用 [带两个标记的替代补丁](B_ORIGINAL_ROUNDTRIP_MARKERS.review.diff)替代原补丁；两者使用同一基线，不能叠加。新增标记分别是 `dual-b-original-before-close-mounted` 及 `dual-b-original-after-reopen-mounted`，各自用 `dual-close-start-b` 和 `b-reflow-after-original-reopen` 作为上界。独立映射同次未剪辑原片 PTS，每一段都必须出现可辨识的 B 第 2 页稳定原版画面；空白、旧页或仅有挂载标记一律不算。无足够帧就留待验，不加等待也不改超时。随后单独核对恢复自适应 26pt 与 A 仍为 22pt。
