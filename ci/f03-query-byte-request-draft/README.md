# F03 · 字面搜索请求身份（休眠候选）

冻结输入：6304630c43aedff0730f4150e7477ee3f575ead6 的 DuoReader/PassageSearchView.swift，Git blob 2e9f80a5354621488313e0a4a752d48925250f76。候选 blob e5f1297861150108e46379fb59f92656eff56ebd。仅在临时副本应用；未接入正式 App、工作流或任何原生作业。

## 证据与范围

正式 L13–14 以字符串拼接 revision、attempt 和 term；L34/58/75 用 String Equatable 控制结果、任务与完成标识。Swift 的规范等价比较不同于 PassageIndex 短词的 SQLite BLOB 严格字节匹配。因此同一 TXT 有两段 `café`（U+00E9）与 `café`（U+0065 U+0301）时，依次搜索两种单字，若输入控件确实交付不同字节，旧请求键却等价，任务不会重跑并可能保留前一结果。现有 f03-original-utf8-identity-draft 仅处理缓存原文字节，不覆盖查询键。尚未观察实际 TextField 是否送达第二种 UTF-8；不能从模型断言用户界面已经重现。

候选以 byte-backed Binding 保留输入回调字节，修剪首尾空白后以 (revision, attempt, phraseUTF8) 形成同一个不可变请求，task 捕获该键、从其字节还原 term；起始、等待后、worker 后以及错误路径校验当期键，取消及重试仍有效。警告只显示对应已完成请求。保留250毫秒防抖、复查按钮、匹配算法、索引、结果正文高亮、原文导航及原有上下文；A→B→A 的旧任务仍依赖 Cancellation。未改任何持久层或业务正文。

## 离线实测

`python3 ci/f03-query-byte-request-draft/verify.py DuoReader/PassageSearchView.swift` 在临时纯源副本／Python 3.12.16 实际 18/18 通过：精确 stock/post Git blob、逐字节逆向、余下上下文不变、规范等价模型及实际 SQLite in-memory 两个 BLOB 独立命中、空白/大小写/重试/修订/旧完成/A-B-A 取消模型、防失配源门槛。另在临时副本真实 `git apply --check`、apply 后 blob 匹配、reverse check/apply 后 cmp 一致。不是 Swift 编译、真实输入法或 SwiftUI 任务时序结果。

## 下一次合格原生验收

以合成 TXT A/B 两段分隔导入正式系统路径，先确认原始 UTF-8 字节仍不同；真实粘贴预组字单字、再全选替换为分解字单字。分别核对实际控件输入字节、只出现正确原句、真实点结果/原文回到对应段；不要以相同显示字形作为证明。A→B→A 快速更换、空词、修订变化与重试分别核验，无旧结果或旧警告；普通中英输入、退格、光标与中文 IME marked→commit 不回归。只有 Xcode/Swift 编译、真实普通机及 Duo 行为与相应原片分别通过后才考虑接入。不得修改匹配语义来让测试通过。
