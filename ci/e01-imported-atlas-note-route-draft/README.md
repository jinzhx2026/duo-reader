# E01/F05 导入星图笔记 · 暂时避免未经核验直接写入（休眠）
  
冻结正式 1b32ab0549ebeddc4fa75324e0ef5aaab911eda5；StarAtlas.stock 80bc6bc0434229547419dde5eba4ec48cd277a3d → 338f04d7cf6f3f8e650d7276cc6bd813a5a2bb2b。单一动作区间替换；另有此前 fixed 样书 note/star/paired/unscoped 和 F05 恢复候选，需独立冻结组合后像，不直接叠旧验证器。未接入正式 App、未编译或派发。
  
## 两个普通导入状态缺口
用短 TXT 同一段「灯塔照着远处。河道绕过村庄。」，真实浏览驻留捕获完整原段（<240），全馆样书固定词汇包含两个主题。AtlasSourceCheck/AtlasTopicCheck 要求完整核验 row/游历及精确 revision。在灯塔主题通过已有正常入口新建短句笔记，StarAtlas 写入短句且未经过 VolumeSnapshot.capture 的来源认证，新笔记 revision=nil；ReadingSource.imported 重开用 note.quote 覆盖仍完整、已核验 extract，河道丢失。另一条路径：阅读页正常新建整段笔记取得确切来源后，星图的 `hit.original` 用句数组查整段，多个句子时回退第一句，不编辑保存也会把整段缩短并清来源 revision。未实跑 iOS，属于实际源码的普通状态路径模型。
  
## 暂时可逆保护，而非永久直接编辑方案
只把 **owned. 导入书** 星图写/编辑按钮明确标成「去阅读页写笔记／去阅读页编辑笔记」，复用已有 `open(ReadingDestination(address: hit.address, quote: quote))` 的阅读导航并 return，星图不产生未经验证 Draft/写入。用户仍在阅读页正常点击笔记按钮，实际整段捕获由既有 VolumeSnapshot.capture 路径处理。不会主动展开编辑器、赋予证明、把短句合并成完整原文或修补旧损坏记录；这也是实际改变读书位置的现有导航，不把它包装成仅保存动作。当前引用模式原 guard 不变，固定四样书动作/旧标签原样保留，回到原文按钮不变。普通话题已存在 AtlasTopicCheck；Notes tab 原 gated/ungated边界不在本改动内，已有 K2 源 gate 和 E01 阅读页完整性仍需独立接入，不声称暂时保护能令历史损坏记录通过。长期方案须区分完整核验 excerpt 与私有笔记句、定义同一当前来源的显式可审计笔记写入协议，不警示性放宽 quote/revision。
  
`python3 ci/e01-imported-atlas-note-route-draft/verify.py .` 实际 Linux/Python3.12.16 29/29：固定九输入、唯一锚点/候选blob/逆向、旧来源覆盖/完整 quote gate、前往原阅读页相同书键段号、现有整段来源 capture、短句新笔记与无改动整段缩短两个模型、导入新/重点/文字转阅读页、固定样书与引用原路径不变、无自动写入。没有实际导航或历史修复结论。
  
实际合格 Duo/普通机：两个真实短句的 TXT 通过 Files 导入、驻留并核可见两主题；用明示按钮确认到同一书/段，星图未自动写入，再在阅读页实际新建完整段笔记并重开星图，两个主题仍有完整来源，编辑后无旧证据丢失。已损坏/来源替换/旧 metadata 拒绝及 Notes tab gate 另验；固定页普通笔记、对照、VoiceOver标签、回到原文独立验证，不能用该模型宣布通过。只有完整验收后才评估暂时导航 policy；最终仍应恢复有核验协议的直接编辑。
