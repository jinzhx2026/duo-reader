# 听书同会话联合验证
codex/audio-joint-273 冻结 1680194，核对正式 3dc1afaa324b08a1ac59241e9a7c9614619010c5 与 56b5fb9 产品一致。仅 ReadingLamp.swift 组合 blob b11ba06af2889f77d7fbf615f51b77cbd6731497，保留 HANDOFF_AUDIO_EXACT.md 与 HANDOFF_SETTINGS_REPLAY.md 历史红绿。候选未正式接入。
507561ba516229369f8facff131e63fbe25854d8 Duo 52375540299 首次 162002459404 未获机，误触 Snapshot 52375540153 两项均零机取消，ca3895f 修正过滤。第二次 162011940491 27.3 24C64 未注入编译与独立自编 EPUB 入口通过。g9 首范围后测试调用系统 stopSpeaking，14531.942ms didCancel，14535.829 reset，14535.982 cancel。19893.542 显式恢复，g11/g14 自然完成，39000.267 完成页，设置后 100% 保留，51028.499 首句重读 g16，55509.343 设置 cancel，55948.956 didCancel，65959.665 close，无额外重播并返回原段。18085913137 原片全解码 1997 帧，PTS 严格递增，末194.142/198.75s，最大间隔44.86s。无音轨，无精确事件与视频共同零点，不判完整或首声。手机随后。

6e50f8b027ee777c7fe57521e472bded4354005f iPhone 17 52383046409 / 162028209878 首次成功。27.3 24C64 未注入编译后相同隔离入口。g9 didCancel 14893.237ms，reset 14893.516，cancel 14895.693，18511.333 显式恢复，g11/g14 完成，37463.652 完成页，设置保留，49276.741 重读首句，53525.710 设置取消，53916.986 didCancel，63926.871 关闭回原段。原片18088676768 全解码1886帧，PTS严格递增，末192.155/202.688s，无音轨。最大采样空档手机145.152–192.155，Duo149.282–194.142s。没有视频/事件共同零点，不能确定动作帧覆盖，未人工全片复看。
 
独立只读复核（正式7ec3e8b指出原联合计数不足）。两端各105行毫秒日志，时间非递减，唯一 entry s5，全部非零代均 s5，选音及提交均 standard。逐项比对下列45个标记（数字为代次，无数字为g0），两端均完全相等，均为mark，无错代、额外完成、重播、超时、拒绝、卡态或文字不符标记。
 
    tap entry 9request 9read 9selected 9firstText 9submitted 9didStart 9range 9stopAccepted 9didCancel 9reset 9cancel retryTap 11request 11read 11selected 11firstText 11submitted 11didStart 11range 11finished 14request 14read 14selected 14lastText 14submitted 14didStart 14range 14finished completedPage openSettings retryTap 16request 16read 16selected 16firstText 16submitted 16didStart 16range openSettings 16cancel 16didCancel close disappeared
 
仅为现有日志的额外身份/顺序复核，未归档原始ns/span JSON，不能等同正式检查器或证明相同音色标识。设备真实首声、min32/min40、多语言盲听及数字采集未验。正式保护与签名不变。下一步按正式分支核对双屏纸页与同句折展的独立任务和签名条件，勿重复派发。
