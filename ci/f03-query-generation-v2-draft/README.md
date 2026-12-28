# F03 字面检索 · ABA 请求代次补强（休眠 V2）
  
以正式 8140f631da7b5e15e897a3bbfe693b11a98202a8 的 stock Swift blob 2e9f80a5354621488313e0a4a752d48925250f76 及 [既有 V1](../f03-query-byte-request-draft/README.md) 的精确 recipe 为输入。V1 post e5f1297861150108e46379fb59f92656eff56ebd；V2 post 9d82d413d41eecf51918c7a808ad6fc4296282d4。只有离线重建，不修改 App、工作流或检索语义。

V1 遇到 A→B→A 若视图更新合并，旧 A 未取消且当前字节/修订/重试相同，可以发布旧结果或旧错误。它不一定是错误内容，但未保证最新有效输入请求拥有发布权；尚未证明真实 SwiftUI 会合并到该路径。V2 将 raw UTF8、trim 后 UTF8 和 UUID 作为同一 State 值，要么一次更新，要么原样保留。相同 raw 不写入；仅空白变化而有效字节相同则保留代次和新 raw，避免重复搜索。只有有效字节不同才生成新代次，旧捕获键失效；保留同次捕获、异步前后检查、取消、250ms 防抖、retry/revision 及原文导航；增加防抖返回后的即时取消检查。未改变匹配、缓存或语义。

实际 Linux Python 3.12.16，22/22 精确源及合成模型通过：固定 stock/V1 recipe/V1/V2、两层逐字节逆变、highlight/context 余下源、生命周期锚点；非取消的旧 A 成功/错误拒绝、下一个 A 接受、当前已取消拒绝、原始相同不写、trim 相同保留代次、空白转空白、清空再输入、规范等价不同字节、修订及重试。确定序号仅为 UUID 代次模型，不等于 SwiftUI 实际调度。

运行 `python3 ci/f03-query-generation-v2-draft/verify.py DuoReader/PassageSearchView.swift ci/f03-query-byte-request-draft/recipe.json`。V1 18 项字面 SQLite 检查保持独立。下一次合格 Xcode 验证先真实 TextField 粘贴两种 Unicode 输入，实际控制旧任务成功/失败分别在 A→B→A 的渲染前后返回；检查实时 State、取消、生效请求、警告/结果和真实源段；中文 marked/commit、光标、退格、trim、清空、重试、普通机及 Duo 原片分别验收。未收到 B 的实际输入不能凭模型断言；不因同样字形通过。未编译 Swift 或运行原生。
