# 星图双书动作和仅重点笔记 · 精确组合门槛（休眠）
  
冻结正式 59dd35b9df2621664bc04e1ccebe76306c7f1d89，StarAtlas stock Git blob 80bc6bc0434229547419dde5eba4ec48cd277a3d，既有 [paired verifier](../atlas-paired-source-identity-draft/verify.py) blob 2fcdff819919ea74be9c8ac3b2ddea14eea42256，[star-only recipe](../e01-atlas-star-only-note-draft/recipe.json) blob 3cb07be473b3f390deafee194c4d9aa9b77521bf。两个独立候选分别精确 post 7affdad0c9a0b5767533db595c3808106d99810e、420e40d0178c83482c1d0196e6fd02b6d0e2945a；不能直接套旧断言。
  
只读组合器冻结全部五输入，AST 只抽取原 paired transform 中 7 条字面替换（不 import、不执行原脚本），再在准确后像加 3 个唯一替换：统一 `hasNote = !hit.note.isEmpty || hit.important`，视觉按钮与 paired AX 同一 noteVerb，已有重点/文字走原笔记句，则新建仍取当前主题句。组合 blob 80c3d8cfdb6c1ef0fad09cbe97969169c22a25a8；另从 star-first 以同一具体动作区间独立重建，双向恢复原 post/stock。仍保留两书各自地址、当前主题回原文、已有笔记旧主题/原句、引用模式/普通单卡旧 selector；同名书读屏同名仍不夸大。无正式源修改或自动工作流。
  
`python3 ci/atlas-pair-star-composition-draft/verify.py .` 已在 Linux/Python 3.12.16 实测 36/36：精确输入后像/双序逆向、真实两书 storage key 和灯塔不同原句、4个文本/重点组合各保留4个独立动作 ID 和书名标签、顺序可换、当前主题两目标与已有笔记原主题/原句分别保持、视觉/AX 编辑动词一致。均为源与模型，不是 Swift 编译、辅助功能实际宣读或真实原句页面通过。
  
实际 iOS/Duo 验收：两样书第一页进入灯塔「对照」，先逐个真实点按核每书标题/页码/完整主题原句，再在各书分别创建纯重点或文字笔记，跨同页主题进入编辑，核现有独立旧句/主题不变；真实 VoiceOver 标签、按钮可点性、取消/删除确认、新建和已有文字、普通单卡及引用模式逐项回归。只有对同一固定后像的合格原生测试与原片才讨论接入。不得用模型替代触控。

## 独立复跑：两书一旧一新 · 2026-12-29 07:08（UTC+8）

冻结公开输入独立复跑 36/36，两个应用顺序及逐字节逆向均通过。另加内存对照：灯塔配对中，《雾港来信》只有重点而无文字，视觉／读屏标签按模型为「编辑笔记」，保留已有信封主题与原句；《夜行手记》未写笔记，显示「写笔记」并绑定当前灯塔的原句。交换两本顺序，四个操作标识仍互异，原文跳转分别定位各自的书、页、原文。原生时应分别点两书的返回原文和笔记按钮，并实听 VoiceOver；内存标签不等于实际口播。旧记录无主题的回退与两书同名口播则仍未覆盖。未编译、未合入正式 App。
