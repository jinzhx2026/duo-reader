# E01/F05 星图编辑 · 合法无主题笔记的语义身份（休眠）
  
冻结正式 cd36372485f1e6f35d48ad160cc23c67e3faf80e 的 StarAtlas.swift stock 80bc6bc0434229547419dde5eba4ec48cd277a3d，独立 subject-only 后像 aed731375ccb6bb2d5774c25016782ef0adaeda2。已有 [双书+纯重点组合](../atlas-pair-star-composition-draft/README.md) exact post 80c3d8cfdb6c1ef0fad09cbe97969169c22a25a8，另精确扩展 405f5d7ab8a575afda1546f152066757012d762d；不是原组合直接套用旧 stock verifier，也未接入正式 App 或工作流。
  
正常直接笔记无主题是合法状态：ReaderScreen.editor 可选句内容与词汇不匹配，subject=nil。实际《长河落日》第一页，选“外公说，先别忙着改线，去问问河。”（无该书词汇），填文字保存。从同一页普通星图的河湾主题进入编辑，旧 `hit.annotation?.subject ?? term` 即使原句不含河湾也赋予河湾，直接无改动保存将 nil 变成主题，KnowledgeMap 对该主题提权2（重要则3）。这不同于上一轮仅重点笔记被错误当新建、重绑原句；现在有文字的合法 nil 也触发。普通读者真实源路径可达，尚未实测 UI。只在已有合法文字或重点笔记编辑时保留现存 optional subject（包括 nil），新写或异常空且非重点的旧 fallback 原样不改，不修已有损坏/错主题或 quote fallback、不扩大源验证。若与纯重点原句及双书辅助功能组合，使用既有共同 hasNote，保持视觉/读屏动词和原文导航一致。
  
`python3 ci/e01-atlas-unscoped-note-draft/verify.py .` Linux/Python3.12.16 实测28/28：固定9输入、独立及组合 exact 后像和逆向、之前 noteVerb/当前书页跳转、实际样书无词句与同页主题、直接可选句/保存/持久化源码、既有 nil/text-only 和星-only 保持、既有非nil、新建及异常空旧 fallback、两种虚假提权对照。既有组合纯函数取自固定哈希的已审公开源码，仅选择四辅助函数、不执行 donor CLI 或外部代码入口。是源与合成模型，不是 Swift/真实 iOS 行为。
  
下一次合格普通机与 Duo：从实际页内选句菜单创建无主题的非空笔记，正常保存；在河湾同书同页进入星图编辑，无修改保存、归架冷重开，分别核旧完整句、文本、主题仍 nil、旧源优先级无错误变化。另测只重点、已具主题、新建、取消/删除和双书标签/原文。若产品需要主动归类，应另有明确用户动作，不以编辑保存自动分类。真实读屏、触控、原片独立保留。
