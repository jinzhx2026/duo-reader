# EPUB 普通非零位置：当前 typed 恢复写入保护（休眠源码）

在公开基准 `5d52786685731d68a180e206cb96258b8071f5df`，现有选定 A06 后 PersonalShelf `ab5f8621a9b7df6476b93b78f6b737677c618dbf` 仍在普通非零重开时对指定段落调用 selectTextParagraph，未观察实际 viewport 即写 primary/sidecar 与访问。旧 stock observed-persistence 草案不能直接套此 typed 组合。只对已经严格配对的 bound record、非引用、EPUB、target>0 且已保存 page==target 的路径，使用现有 bound state，不先重复写。保持原件/lease/ticket 准入、正常目标 scroll；无新增手势或滚动命令。

在仍等待初始恢复时，要求非 preferred 的最小可见行等于目标（现有 VisibleReading 阈值一 scaled em 或短行实际高度）。否则 readingAnchor nil，避免把单独可见的 preferred 行或其他行当作已恢复；禁止依赖它启动 dwell 或阅读设置。若此时归架则只在精确当前 lease/progress 下结束，不调用 keep。观察到合格目标之后原 typed keep；真实用户交互或已有显式听书跳转成功时结束等待，普通阅读路径保持。其他 TXT/DOCX、引用直达、row0 初次打开保持原写入行为。

**限制：** 这是基于实际 selected A06 的休眠 6 修改，不启用 App 或工作流；下一组合必须重新核对 E06 既有 hook。现有 VisibleReading 是段落几何而非原文字形/完整句：同段多句、第一完整可见原句、归架前已实际保存 index7、新进程同原件无滚动冷开，字号变化后同一句，都必须另验。一个 em 不足以证明整句或真实阅读。不得由本候选推断原生或光学通过。旧记录本身已配对才可走新路径，不能当实际新写入或次进程恢复证据。

## 精确回放
六个公开输入按 recipe.pins 对照 Git blob；按 chain 对 PersonalShelf 的每个 input/output_sha 和唯一 before→after 及 inverse 校验，五前序总 55 edits。新 6 edits 精确逆向恢复且完整 61 edits 还原 stock；主审阅在 V8 实际计算最终 blob `6084318f260f8bd03c934cc2d9500080281b173f`。独立 14 抽象路由/几何/关页控制（非 Swift、非真实几何）通过：普通非零、0、TXT、DOCX、引用、不同 saved page、preferred 但前行可见、空 viewport、首目标可见、已退出等待、等待归架零写、owner 失效、progress 失效、已观察旧 keep。未编译生产代码、未执行 UI、原片或真实书籍恢复。
