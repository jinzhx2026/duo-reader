# F03 索引重试命令的当前请求门槛（休眠候选）

选定的 prior 版本（ci/f03-original-once-current-draft/recipe.json）已限制显式只读原件核对的一次请求与异步完成。仍有旧索引 warning 的「重新核对馆藏」按钮未核对当前 request。实际 CollectionStore stock 523db497 中 retryPassages() 清 passageSources、force syncPassages；可能修改派生缓存，若过期回调在进入显式只读原件模式后执行，将与该模式边界冲突。此为源码可达风险，不声称已真实复现延迟 SwiftUI 事件。

最窄一个 closure 修改只允许当前准确捕获 request、indexed 而非 complete、completed 当前、不等待、当前 live self.warning、有效 query 和目录。特别使用 self.warning：外层 if let warning 捕获的是展示用非可空字符串，不能将其误当实时 State。过期/原件模式/无当前 warning 或完成等拒绝，不调用 retry 或增加 attempt。若当前有效索引 warning，保持已有显式重试行为。派生缓存逻辑、normal worker、explicit original read-only worker、query、100 结果上限与 PassageContext 不改。

精确六输入、五前序阶段 + 7 original once edits，当前 `7b02a78fe0c95a91c10680c1ceb686077af72cf6`；加一 scoped edit 完整 41 edits 反向恢复、根实际 SHA `af24398897ac57c6342759da6941b0aac6ee38fb`。独立代理与根 9 个抽象命令控制（当前索引 warning、七单谓词拒绝、双失效）通过。未实际编译、运行 SwiftUI、索引或 iOS。真正回调及索引重试/返回原件 mode 必须另验。不激活或新增工作流。
