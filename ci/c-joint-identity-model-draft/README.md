# 同次听书组合 · 身份和顺序审查合成对照（休眠，非实验验收器）
  
独立公共实验 trigger 507561ba516229369f8facff131e63fbe25854d8，ReadingLamp blob b11ba06af2889f77d7fbf615f51b77cbd6731497；voice_stages.py blob d1d81875b53f1699823f1b7351fd70391cbda0ae，A04TraceTests.swift 2654754b6d494f7256755004af69bec51c0a752d；同次真实控件和系统回调组合入口。现 L250–266 门槛要求四个提交、首首末首、前一代受控取消/reset、两次自然 finished、完成后设置/手动重读、活动设置取消、两次 didCancel；比独立 C 测试更严格但不完全等于 L190–231 cancel_pair 的归属和时序。generic report() L123–151 只作类型、字段、时钟与 span 校验，不能补足 joint 中未断言的正代、同 speaker、selected/quality、entry/request 顺序。当前实际实验是否有这些问题未知，不能据合成反例降低或否定真实范围。
  
`python3 ci/c-joint-identity-model-draft/model.py` 是纯合成数据和源谓词模型，不读取任何证据文件、不接工作流、不处理真实日志、也不是完整 report() span 校验。独立 Linux Python 3.12.16 实跑基准和9个反例：旧联合计数/顺序均接纳；新增模型拒绝错 speaker、零代次/零 speaker、缺少 selected、quality 不一致、重试前 request、迟到及重复 entry、close 后多 selected。保留旧 marker 顺序、生命周期精确计数；补每代同一正 speaker/正代，唯一 entry、request→selected→submit、自然完成及显式重试后才新代请求，同未更改配置一贯质量。没有增加任意延时阈值，其他无归属的正常清理不一律拒绝。真实正式门槛未来须用授权同次原始证据、原 report() span 检查、既有正式保护/独立录像/声音门槛；不得用此 synthetic 模型宣布实际通过或作为实验激活入口。
  
[联合 Duo 实验 52375540299 attempt2](https://github.com/jinzhx2026/duo-reader/actions/runs/52375540299/attempts/2) 04:33 获机、精确源码和版本门槛已过、实际 boot 检查中；attempt1 零步骤未分配；[Snapshot test](https://github.com/jinzhx2026/duo-reader/actions/runs/52375540153) 是同 SHA 的另一旧 push 工作流取消/跳过，不是联合试验产品失败。无访问任何原始视频、私有日志或密钥。
