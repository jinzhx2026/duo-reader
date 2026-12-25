# 知树阅读 · 2026-12-25 接续方案

基线：产品工作分支 `codex/shelf-atlas-273` 的 `df02cb0583cc6bf3de8eb1ff30fce86d3dc8712c`。本轮只加入取证接收校验及测试，不改产品、main 或工作流，不派发云 Mac。以最新 [接手交接](../../HANDOFF_TAKEOVER_273.md) 与 [测试手册](DUO_273_TEST_RUNBOOK.md) 为准；50 项历史范围统计不因此改变。

## 当前状态

- PDF [51764262764](https://github.com/jinzhx2026/duo-reader/actions/runs/51764262764)、DOCX [51786230767](https://github.com/jinzhx2026/duo-reader/actions/runs/51786230767) 均已完成 27.3 SDK / App / 分享扩展 / XCTest 编译预检；两候选未集成、未实际选择文件或确认阅读排版。
- TXT [51744717785](https://github.com/jinzhx2026/duo-reader/actions/runs/51744717785)：系统独立供件 80 字节回读一致；产品馆藏入口仍未得到选择回调。后续启动 A/B [51768896381](https://github.com/jinzhx2026/duo-reader/actions/runs/51768896381) 密文上传成功、结果红；细分阶段及原片未能私下读取，原因不可归为选择器、启动或 Metal。
- 原速逐模块记录优先。用户已认可的外屏右页、双页、翻页、夹签、星图等证据仅按原测试范围保留；内屏封面中间角度、全格式导入、跨屏和真机仍待验。音频专项暂不扩展。

## 按依赖推进，不堆积候选

| 顺序 | 交付及验收门槛 | 当前 |
| --- | --- | --- |
| 0 | 私有接收可复核：合成样本跨授权会话，外层 ZIP 与公开密文摘要、身份、原始摘要一致；不公开原始日志、私钥和录像 | 离线接收器及真实 age 合成测试完成；跨会话持久接收待验证 |
| 1 | 27.3 正式开屏 → 书架 → 馆藏，短 A/B，若失联只诊断明确阶段 | 等 0；既有回执尽量恢复，不盲派重复 |
| 2 | TXT 系统 Files 实选，原件字节不变，馆藏索引、打开同段、听书入口；取消不得入库 | 等 1 |
| 3 | PDF 和 DOCX 分批：原件保真、文字提取、可选重排、阅读锚点、关闭重开；不支持原版或 OCR 时明确提示 | 编译候选已备，UI 未验 |
| 4 | 内外屏纸张、封面/回弹、红丝带、悬浮星图及同句恢复；Duo 优先，普通机对照 | 模块复查，缺口实录 |
| 5 | 批注、精确出处、跨书知识树/本机模型；再补物理姿态/声音/交接 | 部分证据、按清单逐项收口 |

## 接收校验

`ci/receipt/verify.py` 只离线读取。D09 和启动 A/B 使用独立允许文件清单，合成探针使用既有 random-probe-v1。先核对从官方 Actions 元数据取得的 ZIP SHA-256 和日志中的 SEALED/Cipher SHA-256，再对唯一合法密文条目解密，校验 run、commit、每个成员的字节和 SHA-256，核对声明缺失项；失败回执不得变成通过。拒绝路径穿越、附加/重复条目、错误身份、错误运行及损坏数据。无文件提取和私密内容输出。PDF 等不同格式不混用本接收器。

```sh
# age / age-keygen 来自可信已校验安装；不把密钥复制到仓库。
AGE_BIN=/path/to/age AGE_KEYGEN=/path/to/age-keygen \
  python3 -m unittest discover -s ci/receipt -v
python3 ci/receipt/verify.py /private/receipt.zip --kind start-ab \
  --zip-sha <official-zip-sha256> --cipher-sha <sealed-sha256> \
  --run <run-id> --commit <workflow-head-sha> --identity /private/authorized-key
```

实际本地运行 13 项通过，包括真实 age X25519 合成加密/解密、错钥拒绝、复用现有 D09 封包器的 D09/A-B 对照。**不是跨会话收件或 iOS 通过**；没有恢复旧密钥，没有将新密钥写入工作流。在独立授权会话确认可读取同一合成密文并重新匹配发送前原始摘要后才允许派真正录像测试。若持久位置或项目授权收件不可用，保持阻塞并继续不依赖该通道的离线验证，禁止公开明文代替。

每轮提交前核对工作分支 HEAD 与同项活跃运行；唯一一个正式模拟器批次、最多准备下一批。严禁降级代替 27.3 Duo 验收、付费、修改 main、打 IPA 或把编译/脚本通过写为实际产品验收。更新本计划和项目交接，而非扩大历史通过项。
