# 样书固定页字节定点提议（休眠）

精确 selected strict fd27fa19 → c32b246f；只增加出入参数为 Data 的固定页提议，无文件/默认值写入。先严格解码与固定页索引 preflight，再复用同 Parser 的顶层 key/value 游标定位唯一解码后的 ASCII page 整数字段，只替换对应十进制字节；严格重新准入、typed 仅页改变、前后原始字节相同。no-op 不提议替换；未知键/明确 null/重复键/非整数/陈旧页/越界保留原件并拒绝。夹具包含转义 key、嵌套文本 page、9→10、倒序 Set、nil/empty 及旧 flow 数据。正式 stock ContinuousReader aa16a281 的 Edition.offset(for:) 仅在原页一致时采用 flowPosition，否则使用实际原页首；此 helper 不修改 flowPosition，正式 selected 组合重新核验并保持明确模式操作，不能推断真实连续流行为或光学通过。

接入需 App 根级同 store 同一 MainActor 真实 authority（DuoReaderApp 016e75ab 与 CollectionStore 同层，跨 WindowGroup；样书精确 key/edition/source，不以 view Book.id 为身份），开书前取得，跨打开和关闭动画直到最后真实操作后释放；Library 与 Reader 互斥，不能仅靠控件隐藏/onDisappear，因为书架与阅读器可能异步同时挂载。必须先覆盖所有全量旧 writer 与入口，明确首次缺失数据/实际读回/无跨进程 CAS；本次不启用，也不将纯提议当已修复。

完整原生 P0、原件和视图依旧未测试。下一步只在隔离 Swift fixture 检验 5 个精确 compiler units，未运行前不声称通过。
