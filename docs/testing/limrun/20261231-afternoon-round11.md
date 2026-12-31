# 2026-12-31 · 第十一批 EPUB 冷重开实测、Markdown 受保护路径诊断与长DOCX前置红

仅公开 stock/隔离候选验证，不修改正式五根、不激活工作流。接续 [round10](20261231-afternoon-round10.md) 的精确测试源与候选。下列原片 SHA256 由实际文件独立重新计算，其他带省略号仅为已核实前缀。公开文档不含原片、实例、账号、凭据、私密路径或原始私密日志。普通 iPhone/Duo27.2 实验不能替代正式 Xcode27.3 保护和完整物理形态验收。

## N13：普通机真实冷重开第8段通过，根身份仍有独立取证边界

实际普通 iPhone16 Pro/iOS27.2，冷重开真实 1 PASS/0 FAIL、rc0、228.791s。原片89,102,693B，243.198333s/4104视频帧，SHA256 6bd312531c73ee99ce900ed2771be3171885a04f528e86903180f68a9a9b2558；PTS/DTS 非递增数0、maxgap0.966388889s。真实进程 PID52616→独立观察消失→53295，installedAt 同；App 自报 root receipts 相同，但不等于宿主独立物理数据根证明。实际原始 EPUB 5481B digest 精确、index3170B精确；实际偏好1311B在前后 primary 与 legacy均为零基7，未声称完整偏好散列相同。独立实视冷停前后第8段首完整原句相同、无补滑，真实停止/重开操作有效。

与 N12 的宿主 get_app_container 不支持且未终止相区别，N13 本轮实际完成真实冷生命周期；仍不能把 App 自报路径/根 receipt 作为独立 host inode 或正式冷持久化准入。应用候选 PersonalShelf.swift SHA256 fdef5da7fad871b96602592aa892554e4e8e35f7ef3beec2eb64f7e7f8ba818f，测试源 EPUBRootTests.swift SHA256 a79a554fa84deabb83baa42796a8c9fe8ffa241ccac5d9307324e6b9a9ef956d（实际重核与 round10 一致）。原片已按私有路径交付用户，不公开媒体。

## MD5：真正路径边界诊断，当前严格拒绝入库

真实 rc65：pre-root-named-symlink、pre-root-open-enotdir，未出现实际 picker/preview，baseline empty。该结果精确推进到命名根及 open 类型检查边界，但不推断源文件消失、所有权限或解析器错误；保持严格禁止未知/越界输入、拒绝未经验证的命名根。原片23,778,248B、117.188333s/1758帧，maxgap0.2824s，SHA256 6272cfe93dab9e52ac7f69979fa2667b34df0ae988b52913256d736c8a886746。实际测试源 MarkdownPreviewNativeTests.swift SHA256 8d86b0f5a3f8b283b6fa779224a0e851e51b3958965803d2a213b8be73229e66（重核一致）。未证明真正 Markdown 导入/原件/自适应；下一步先区分实际授权根与候选输入的可信物理身份，再验证真实系统 Files/原件/目录/模式，不绕过 symlink 或 ENOTDIR guard。

## 长 DOCX：本轮未达到归架前目标选择 guard

严格新测试实际 rc65，失败在目标选择、归架之前；实际馆藏唯一正确原件834603B，实际 prefs page26/paragraph26（零基），但未执行恢复、不能归为 App 恢复失败。测试源 DOCXRootTests.swift SHA256 c1cf24acda15ac92b50f1d2390a01b1d8a1f97c59ce3dafec9607f6b56902f12（重核一致）。实际原片104,898,990B、ffprobe时长213.881667s，SHA256 8a4383cb56cf1a22efd9dfae1eacf47b38788f00de37861231d5fbc809c8a7e6。实际4617帧完整解码、H264 1206×2622，PTS严格递增、0重复/逆序、maxgap0.433811s，AAC声音未独立核验。实视约15s 系统Files保存、45s真实HarborAnchor、75s段02尾→03、90s07尾→08/09、105s13尾→14/15、120s后17尾→18及脚注直到213s；未归架重开。实际 L332 XCTUnwrap long document never reached a nonzero semantic anchor，prefs26不等于画面显示第26。下一版只在归架前真实小步拖动对齐，归架后不得人工校正；不能依据偏好标量宣称同屏首段、无早段或冷/暖恢复通过。

## 下一批与费用

上批 N13/MD5/长DOCX资源均已实际停止；18:57 实际免费余额960，现金$0、无收费。V3 native 两个独立真 Duo 内屏 lane 新申请并开始，实际 App candidate 不变、仅测试文件分别变动；尚无测试结果、不宣称任何正式原生验收。继续优先实际内屏浮动星图与返回双页、真实系统控件，分别记录原片并独立核证，不以 App 模拟/猜角度/截图冒充物理折展。

继续保留独立实际原件、真进程/安装/物理根、原始媒体与完整光学及音频门槛；本记录仅验证分支文档，不合并产品、不触发工作流。
