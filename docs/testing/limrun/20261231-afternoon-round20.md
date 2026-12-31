# 2026-12-31 下午第20轮｜干净集成候选与免费云机续路

接续 [第19轮](20261231-afternoon-round19.md)。本轮是独立验证记录，不是正式发布。当前产品正式五根不变；以下普通 iPhone 27.2、Linux Swift 验证和云厂商预检各自独立，不能代替正式 Duo 27.3 原生验收。

## 1. EPUB 干净候选：真实定位成功，严格宿主判据红

- 唯一产品文件候选 `PersonalShelf.swift` SHA-256 `723e14624a70e9681af40db75642a03536594070f4931dce75c447d8b0449947`，去掉实验诊断 AX 标识。普通 iPhone 27.2 实际 XCTest rc65／125.137s，L418 `DEADLINE HOST_CHANGED`；首个 ACK 未达，未执行 warm/cold 重开。
- 原始记录 39,528,851 B，SHA-256 `c4bbe2e250911ffead53d1380a05c9e0fa7e78dc086b5c0cf1a445ff0ab17b28`；H.264 1206×2622，139.706667s、2063 帧、最大帧间隔 .284889s，完整 AV 解码、时间戳无逆序。55s 真实 Files，59–63s 馆藏，71–75s 第1段，79s 用户可见定位，83–131s 第8段完整首句，无前段残字或纠正滑动。该光学结果不能替代失败的严格断言。
- 当前断言混合“现时 AX owner 为 nil”与“和定位前 host 相等”两条件，不能据红字推定 App 真正换根。Clean2 保持上述 App 源不变，test-only SHA-256 `3c28a83009a242ec7d4c890995fc1a3ed478e34fb8d6b5d06458f6445c867d8b`，分别报告两种原因，重新绑定实际定位后稳定第8段所在 host，后续同根严格等值不变。尚无 Apple/原生复测；先复测此独立候选，再回归 TXT、短 DOCX。不得将之前 N11/N13 实验候选通过直接归给 Clean/Clean2。

## 2. 长 DOCX 尾部：限定 eager layout 候选，Linux 实测

- 限原始文件 ≤1 MiB、行数 ≤64、解码总量 ≤64 KiB、单行 ≤16 KiB；定位仍保留实际确认再保存，未确认不得覆盖已读位置。125 源钉住、12 逆向复原检查；Python 14 项源/模型通过。
- 独立 CI 的官方 Linux Swift 6.4.3 实际运行另有 14 项通过：[run 52966743144](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52966743144)，job 163992582298，CI commit `2d343f0dff9993102049fc4cdaa96a3c6b70cea7`。终局 `DOCX_EAGER_SWIFT_ADMISSION_ONLY_OK cases=14 APPLE_NOT_RUN`。实际编译器为官方签名校验版本；本轮不含 Apple SwiftUI 布局、真实末段到达、近页尾工具遮挡或原生重开。
- 另保留上一轮真内屏 viewport 断言分诊与真外屏尾部错误提示结果，二者不能互相替代。下一次实际原生测试优先独立验证末段，再验证内屏每项 guard，并保留所有旧原文/归架后不纠正条件。

## 3. Markdown 与笔记所有权：独立候选不混入 EPUB

- 干净 MD 生产候选仅新增4个 Swift 文件及3行连接，精确121文件基线、27项源检查，合格 Linux Swift 实际11项编译/运行 rc0，6项 frontend parse 通过。Apple SwiftUI、Darwin 和真实 Files 入口尚未执行。此前 MD6 是临时只读预览，不是正式入库；这次源候选也不扩大正式格式集合。
- 内置书笔记/位置所有权仅新增源文件、尚无产品调用者。实际 Swift 6.4.3 使用原 stock 模型和 typed contract，24/24 编译运行 rc0。复现旧 whole-record 写入覆盖新笔记的反例；类型化位置写入保留其他新笔记，校验预期的笔记删除/保存，错误或模糊 owner/quote 拒绝。尚未证明 durable CAS、ABA 防护、真 App 跨流程或用户数据持久化；不得先接线扩大影响。
- V5 干净候选仍独立，opt-in 默认 OFF，未做新的 Apple 实测，不与本轮 EPUB/MD 组合宣称通过。

## 4. 免费云机继续并行、门槛不降级

- Limrun 免费额结算剩23，现金$0、overage OFF，所有本轮实例均已终止；没有新原生运行。余额不足时不自动付费/充值。
- Revyl 官方 Free 文档标示1200分钟/月、2并发及云构建，公开文档有27.3镜像和 native XCTest。实际 GitHub OAuth 尚待手动批准，**未分配机器**。官方 Linux CLI 精确 SHA 已核验，未执行。独立无产品三文件 metadata-only gate 完成本地语法及 Linux 负例；须在实际 Free 账户 UUID 获得后才能申请，并且即使 gate PASS 也不执行 Xcode。该路线不授予产品仓库权限、不绕过正式工具链保护。
- TestingBot 实际 Free100分钟账户上的27.3设备要求升级，未分配；Perfecto 实际免费试用入口转企业 demo 申请，未获独立可用免费账户。均不算当前可测试机器。
- 原公有 GitHub 27.3 标准镜像路线仍按[第15轮](20261231-afternoon-round15.md)记录继续，旧实际 `GROUP_WRITE_HOLD` 不是 quota/排队问题；不重复无保护条件的 Xcode/App 运行。

优先队列：Clean2 EPUB 严格真机形态/冷重开；TXT、短 DOCX 既有入口回归；长 DOCX 尾部/内屏 guard 分诊；新格式 Apple 入口及 owner 接线须逐块独立验证；V5 仍单独回归。此前通过的27.2视频原件保留于用户授权的私有记录，此处仅列公开可复核的证据摘要及非敏感摘要。正式 Duo 27.3、反折/倒扣、原速自然光学、真实跨冷根及原生工具链门槛均不降低。
