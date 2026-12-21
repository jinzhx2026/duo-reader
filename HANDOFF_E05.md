# E05 · 建图资格和阅读进度隔离

专项 codex/e05-visit-evidence，基线 codex/duoreader-verification 1dc9c7c。仅测试，无产品改动。Linux Swift 编译和行为断言已通过。未派发 macOS 作业，iOS UI 待验。

## Linux 实测 · 200fb4d

[专项 #3 唯一作业 dwell](https://github.com/jinzhx2026/duo-reader/actions/runs/50928080676/job/157213191698) 在 Ubuntu 24.04 上执行 `python3 -B ci/e05_dwell.py --swift-container`。日志为 Swift 6.2.3 RELEASE，x86_64-unknown-linux-gnu，`E05 Swift compilation passed` 及 `E05 PASS controlled dwell, evidence masking, source order and analysis isolation`。执行未加优化的 Swift 可执行文件，断言生效。没有发现所测次序下的产品缺陷。

- [#1](https://github.com/jinzhx2026/duo-reader/actions/runs/50927603464) 官方 Swift 镜像没有 Python。改由宿主 Python 生成，仅将四份 Swift 输入只读挂载进容器。[#2](https://github.com/jinzhx2026/duo-reader/actions/runs/50927851837) 去掉容器特权后无法读取宿主的私有临时目录。改用目录所有者的 UID/GID，保留断网及只读输入。两次均未执行行为断言。
- 工作流 e05.yml 仅接收本专项分支有关路径的 push，snapshot.yml 排除该专项分支，其余分支和标签仍按原规则触发。build.yml 仍是手动。checkout 固定提交，不保留凭据。官方 swift:6.2.3-noble 镜像按首次拉取的 SHA256 摘要锁定，见 ci/e05_dwell.py。工作流限定本分支，后续如接入验证分支需单独评估触发条件。

## 正式路径审计

- PersonalShelf.swift 的 VolumeText 用顶部滚动定位段号。onChange → keep 立即存位置、ReadingRecord.page 和首次访问标志。seen 在导入书只作首次访问标志，不能用来证明已驻留或读完。阅读器关闭也会 keep。
- 同一视图的 task(id: position) 等 1400 ms，分词前后分别核对 Task 取消、closing、当前位置。分词期间换段或取消也应丢弃。仅取前 240 字。VolumeSnapshot.capture 核对书键、段数、段号，完整原句 UTF-8 匹配且非旧版摘录才可记采集版本。批注是单独的显式操作，本测试不声称所有摘录都必须等驻留。
- ReadingRecord.remember 保留最近 32 段的插入顺序。LibraryView.visitAtlas → ReadingSource.imported 只按摘录和有引文的笔记组成排序后的候选段，含历史未核候选。不能把图上候选当已核证据。StarAtlas.refresh(all:) 调 KnowledgeMap(includeUnseen:)。全书范围可临时显示固定版未读页，导入书输入仍只含候选。刷新没有调用 keep 或 visit。
- 正式核验还依赖 VolumeSnapshot.open 对同一份文件字节摘要和解析、当前在馆状态及二次复核。CitationReview.eligible 按书键、版本、原段索引和逐字原句遮蔽未核段，保留空位。AtlasTopicCheck 对导入命中另调 AtlasSourceCheck.load。此离线用例只测候选和 CitationReview 纯筛选，不代替 F05 的实际来源打开。
- 查过 ci/test_reader.sh、KnowledgeTests、ReadingWindowTests、F03 store_index 的延迟取消和等长替换、F04 CitationReaderFixture 与 ReadCitationProbe、F05 book_sources.py 和 topic_return.py。它们覆盖现成记录或来源变化，没有以虚拟时间跨越两处分词边界。

## 复现

1. 仓库根执行 `python3 -B ci/e05_dwell.py --check-source`。本地 Linux Python 已用同一生成函数读取基线源码，成功生成 Swift，分别破坏门槛、前后保护、分词和提交的五个变体均被拒绝。只检查取材和边界。
2. 有带 Foundation 的 Swift 工具链时执行 `python3 -B ci/e05_dwell.py`。本地无 swiftc，在上述 Linux 容器编译执行成功。脚本在临时目录编译正式 ReadingRecord、KnowledgeMap、LibraryTexts、ReadingWindow 必要部分，以及正式 keep、驻留任务、采集和资格筛选片段。替换项为虚拟时钟、可暂停的分词、隔离 UserDefaults 和已解析的合成来源。无真实计时等待，30 秒进程上限仅防挂死。
3. 已通过的断言包括 1399 ms 取消、1400 ms 同时取消、1400/1401 ms 正常、分词中取消/移位/关闭、同句不同段、错误来源和版本、旧记录不补填、超长截断无资格、采集顺序与原书顺序、全书切换前后持久数据不变。无语料或用户笔记写入日志。
4. 真实手势、SwiftUI 自动取消、后台切换、文件重验与主动分析按钮尚未在此批验证。待明确有 27.3 环境再用自编书走实际导入阅读和星图，先 Duo 后 iPhone 17，保留原速连续录像，跨屏、真机与人工全片复看分别记录。无复现缺陷不改产品。
