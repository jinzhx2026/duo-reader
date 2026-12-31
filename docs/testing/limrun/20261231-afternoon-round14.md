# 2026-12-31 · 第十四批 非空笔记、Duo内屏原生 Dock 真实通过及 DOCX/PDF/HTML 接续

仅公开 stock/隔离候选验证，不修改正式五根、不激活工作流。接续 [round13](20261231-afternoon-round13.md)，以及公开验证分支复现包 [V5 78733812](https://github.com/jinzhx2026/duo-reader/commit/78733812c6ec9305273bc535a4a680defae7068d) 与 [MD6 1e19b1eb](https://github.com/jinzhx2026/duo-reader/commit/1e19b1eb)；均仅文档/独立复现候选，不是正式产品合并。下列五原片均按实际文件重核完整 SHA256 与媒体容器时长；不公开媒体、私密路径/实例/账号/凭据。Duo/普通机27.2非正式，Xcode27.3保护准入及完整姿态、物理根、光学/音频验收门槛不变。

## V5 非空笔记真实 native 与普通机 PASS

- 真实 Duo27.2 native：actual PASS 139627ms、rc0。原片66,905,013B，视频154.363s（容器154.363333s）/2052帧、maxgap0.252066s，SHA256 2a74dca8d8ab0920040867b4ec3681b7a8d45e9f7bfb98aaef42f554674d7469。真实键盘录入非空合成笔记、重点、实际暖归架及同来源/页/笔记保持。独立实际合成 prefs 409B，SHA256 36266b1712e40685a536eda890d1d885c725763b787b660672d3b503119f6fc6，owner、零/一基页、quote/body/priority均精确。
- 真实 ordinary iPhone27.2：actual PASS 112236ms、rc0。原片44,942,937B，视频127.883s（容器127.888334s）/1763帧、maxgap0.632756s，SHA256 7142bee1c8249e8670032d67d5a1c25e5e1ff8b5f5427c934e3ffb7e4ddd5f77。真实保存合成非空笔记及重点、取消未保存的修改仍保留旧笔记、Home/重新启动后同页/摘句/笔记，无校正。独立 prefs 417B，SHA256 e5be50c7f56135295a94804ef075099bb0737f83931176d67242c12847ae6004，owner、零/一基页、quote/body/priority精确。observer53条有2个不同正 PID、2个不同 installedAt，故正式同安装与宿主物理数据根为 HOLD；不将可见重启/实际保存替代正式冷持久化。

## V5 内屏原生 Dock modal 与 collapse 实际通过

- Modal：actual rc0、96.569s。原片41,010,723B、111.996667s/1209帧、maxgap0.249923s，SHA256 1b37aa350ab0a55738567a7f663c8b4686e20b9b1f50c5be3003e601a7695940。真实目录取消、设置20关闭、右侧8按钮恢复、最后收起；观察中无底 ghost。
- Collapse：actual rc0、144.358s。原片54,649,024B，视频162.890s（容器162.894333s）/2252帧、maxgap0.254889s，SHA256 bc3f8f9634febb5d9e370280cb60402f266f4f9427aaf613fb5035045ca86abd。实际 physical180° inner source、8原生rail关闭/显示、目录跳2、实际左星图配右第2页、rail7、关闭恢复双页和最后收起。

四原片均完整 AV 解码、PTS 无逆序；按私有方式交付用户。V5完整实测补足此前 V4非空失败与V3Modal中断，不删除历史红；不外推原声、全时遮挡、正式27.3铰链或倒扣。

## 长 DOCXdiag：真实定位到达模型10，但 preclose 联合 guard 仍红

先前随机目标对齐仍红；新用户可见 locator 实际定位 modelFirst10，真实几何诊断 frame(16,80.333,365,472)，intersection与其相等，safe(0,80.333,402,793.667)。preclose guard TARGET_LABEL_OR_FRAME_OR_CONTAINMENT 红：尚未归架，恢复环节未执行。实际catalog、原件、prefs10均精确。原片39,282,511B、容器158.343333s，SHA256 f166d2bd30db4149934825cb27bf1ddd9c7ecd00503712f88cd75ee8e81f4b5b；进一步独立分析待回报，不把几何单项或模型位置当首完整原句通过，不放宽联合 guard／禁止归架后校正。

## 接续与余额

真实 Duo 外屏 PDF，实际 provider 0° 全程，以及 HTML source 独立测试均已运行中；当前无实际终局或分类，不声明新增 PDF/HTML 正式支持或闭环。最后确认免费余额673、现金$0（非活动批最终结算）。继续精确独立测试候选、原件 immutable、真实入口/实际退出码、原始录屏/完整解码及独立视觉/音频。正式产品与保护不变。
