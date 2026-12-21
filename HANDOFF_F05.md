# F05 按书查出处
从 a9a4c18 分出，codex/f05-book-sources。未验先留专项。正式馆藏知识星图 → 主题索引 → 按书查看出处 → 书 → 段 → 只读原文。保留原星图与外层列表。只取本地在馆、seen、版本化采集并逐字核对的整段。相同来源通过 VolumeSnapshot.open + CitationReview.eligible，打开原文重新读原件并按键、标题、版本、段号、原句匹配。无全馆自动聚类，不调用阅读跳转。F04 Metal 冻结。

#427 c493f2d 两端均已验证第 20 段、无版本/未访/错误版本过滤、等长替换拒绝及原件恢复，返回 y 坐标 Duo 505.667、手机 848.667 未变。Duo 首个导航按钮不可点；手机第二册已打开，重复标识的退馆夹具不可点。原速录像 294.30s / 426.22s，未计通过。下一批限定系统返回按钮及两层夹具，不改产品。

## 专项检查点 4360bc4 · 尚未接入
产品 88ad375。[#427](https://github.com/jinzhx2026/duo-reader/actions/runs/50855237719) 与 [#428](https://github.com/jinzhx2026/duo-reader/actions/runs/50858916349) 均有原片。#428 [Duo 361.10s](https://github.com/jinzhx2026/duo-reader/actions/runs/50858916349/artifacts/17462699917) 系统返回、第二册和退馆隐藏通过，恢复夹具按钮未出现。[手机 745.85s](https://github.com/jinzhx2026/duo-reader/actions/runs/50858916349/artifacts/17463374521) 第二册点击后 XCUI 层级查询超时，原因未证。改用实际退馆清单驱动夹具恢复按钮，查询限定首个原句。无产品变更，不重复启动 3D 进行恢复对照。未人工完整复看。

[#429](https://github.com/jinzhx2026/duo-reader/actions/runs/50864493022) 755cac2 手机 27.3 全流程通过，原片 261.332s，返回 857.667pt 不变，归档与恢复后记录、段落位置未改。Duo 初启按钮存在但激活点无效，原片 196.63s，未证明崩溃。仅 Duo 加前台、启用和窗口几何断言与同模拟器退出码采集，不替换 3D 或坐标点按。

[#430](https://github.com/jinzhx2026/duo-reader/actions/runs/50868022026/job/157007176733) Duo f5062ca 双册完整返回，499.667pt 不变，等长替换与退馆隐藏、恢复通过。第 112 行 Home 后未观察到后台，未执行磁盘检查，未确认退出原因。[原片 293.892s](https://github.com/jinzhx2026/duo-reader/actions/runs/50868022026/artifacts/17467109845)。只测 F05 所需的返回前台书架、明确结束后独立进程核对磁盘，Home 未通过另列。不重开 3D。
