# 知树阅读 · 候选组合与发布门槛（2026-12-27 17:11 CST）

本表是独立源码组合可逆性审查，不是合入、发布或实际原生验收。正式产品五路径以 `1cede001a6f0767e31b81f4980e47b206ff31c60` 为基线，最新检查未改。此前 [36路径完整编译](https://github.com/jinzhx2026/duo-reader/actions/runs/52008882181) 覆盖35个App路径及1个测试路径；后续42路径是独立候选（41App+1XCT），没有实际整合编译或产品UI确认。

## 已核对的写入和依赖关系

| 模块 | 真实证据或源码范围 | 组合要求与待验证 |
|---|---|---|
| F02/F03 同字节索引、已验证来源100条上限 | [真实宿主](https://github.com/jinzhx2026/duo-reader/actions/runs/52072311447)、[最小二路径完整App编译](https://github.com/jinzhx2026/duo-reader/actions/runs/52076765157) | 最小组合基于正式预像，不可直接叠加已有36/42路径；需精确前件链、完整重新编译及真实Files同容器旧索引迁移。 |
| E06 章节身份 | [真实旧/新Swift](https://github.com/jinzhx2026/duo-reader/actions/runs/52082058963) | ChapterSuggestions纯身份前像与36/42匹配，ChapterSuggestionPresentation属于独立host候选，不在这两个产品map内；真实章末渲染、来源范围、offer等另验。 |
| D06 当前权限投影 | [独立源码](https://github.com/jinzhx2026/duo-reader/commit/fdafc078fed6e1336721f932617e8aae893d29aa) | SourcePolicy前像与36/42匹配，不是正式基线；新提取Swift实际回归及真实系统权限撤销/代理回调顺序待验。 |
| F04 原文端点回检 | [独立源码](https://github.com/jinzhx2026/duo-reader/commit/cea731705116328dee810ca895457f51ba23f981) | CitationReview前像与未修改正式文件一致，不与上述4路径直接写重叠，但依赖已有不同版本的CollectionPassages.Source/VolumeSnapshot接口。旧CitationBrowser/Decision已经在36/42内，禁止重复。真实旧/新Swift、真实来源与决策/中断/原始视频分别验收。 |
| K2 笔记来源 | 既有同一份字节哈希与解析已源码核对，不重做F02修订 | 真实单TXT Files、原件失效/恢复、个人笔记及原阅读位置保持的独立专项仍待真实验证。 |
| D04 选中安全删除 | 已实际提取Apple Swift宿主，合成manifest及键值，不是实际App持久化 | 正常停止/重开独立两容器；崩溃窗口可能留下孤立文件，现有意图不明时保留原件，不自动删除/复原，不宣称崩溃一致性。 |

## F02/F03 写入顺序（精确可逆性通过，非组合编译）

直接从正式预像的复合补丁不适用于已含index lifecycle和terms的36/42：两个文件上下文均不一致。须先复现同一实际36基础，再按现有精确前件，不能凭内容相近强行改写。

1. formal → index-lifecycle → terms：精确得到实际36 worker/index，两者均通过预像与实际map核对。
2. cold-count中间：worker SHA256 `37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68`，index SHA256 `8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d`。
3. F02同字节+F03已验证上限，两种顺序在源码内存重放均精确得到 worker `b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174`、index `1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a`。
4. 两种顺序都可逆，先撤销两个候选，再撤销cold-count，精确回到实际36。没有生成正式合并，不将候选map当编译验收。

已有四个支持文件在正式与组合中不同（以下为各map哈希前缀，正式→实际36→后续42）：ImportedBook `b5c0eb8d→160c170d→160c170d`；CollectionStore `3368b372→cb54b3a4→cb54b3a4`；LibraryView `34660558→dfbc91f6→41123808`；PersonalShelf `baca26e7→088dab4d→53d208bb`。AtlasBookDirectory、CitationReview、PassageSearchView、project.yml仍为既有正式支持输入。**即使最终二文件相同，已通过的最小App编译也不能冒充实际大组合编译。**

其他精确源码对比：E06 `6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715` → `c49ed4d936732165563b6626e86f25c4b23e0f68139a5d2213753316b17be054`；D06 `e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae` → `f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d`；F04 CitationReview `11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c` → `b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5`。这些是单独的候选前后像，不代表已实际集成。

## 发布门槛

各模块真实证据按实际范围分别完成，再由精确冻结、逐路径可逆组装和完整App/Share/XCTest编译确认跨模块接口。随后真实Files/阅读原文、同句/笔记、授权与真实原始录像等交互各自复核。Duo同设备显示查询虽已实际取得身份夹证据，尚无本轮真实折展、物理映射和双屏原片证据；待独立真实模拟器，并最终用物理设备查铰链、分屏、音频。禁止以编译、host合成、单屏或未分配工作流替代该门槛。保留唯一免费共享Mac、精确27.3、不降版、不付费、不碰main、不提前IPA，原始证据私有。
