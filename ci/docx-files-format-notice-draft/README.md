# Files 入口 Word 格式提示（未启用）

固定 `DuoReader/PersonalShelf.swift` blob `ad378abbd5e015fba5a144a9e52a29a7a9bcb516`，单个可逆提示补丁。只在未选中且全部馆藏的现有操作行下提示：老 .doc 需本机另存为 .docx；DOCX 保留原件、App 内只有自适应阅读，无原版预览。不改变 Files 选件 UTI、文件处理、Share、原件或存储。

独立正向／反向源码对照通过。还需实际进入普通 iPhone 与 Duo（内外屏），核对字号放大时不遮挡现有按钮、VoiceOver 顺序，仍需分别用真实 .docx 与旧 .doc 夹具核验无误导。未编译或运行模拟器，也不声称新增格式支持。
