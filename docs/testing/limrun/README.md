# Limrun 普通 iPhone 独立测试候选复现

本目录仅保存**已实测通过的测试专用补丁**及独立验证记录。不可直接应用到正式工作树，不能自动触发 CI 或改动正式五个源根。只在临时、隔离的公开 stock `1cede001a6f0767e31b81f4980e47b206ff31c60` 121 文件副本逐一应用，每个候选独立；不合并三补丁。用户批准的是公开、合成数据、免费实验。实际 Xcode27.2/27B52、SDK27.2、iPhone16 Pro/iOS27.2；主机 `/Applications775` 仍是正式保护 HOLD，**不等价 Duo27.3 原生或生产闭环**。

[11:31 接续方案](../DUO_273_RESUME_PLAN.md) 有 A–I2 历史实测边界及后续计划；固定历史版本 [4b348848](https://github.com/jinzhx2026/duo-reader/blob/4b348848bc52695876538a616c02b896135d7b8e/docs/testing/DUO_273_RESUME_PLAN.md)。J/K 本轮新结果见 [2026-12-31 11:37 记录](2026-12-31-1137.md)。

| 候选 | 唯一测试 selector | 仅测试补丁 |
|---|---|---|
| E | `DuoReaderUITests/ReadingModeVideoTests/testLeather` | [E-leather-atlas-test-only.patch](E-leather-atlas-test-only.patch) |
| H | `DuoReaderUITests/AtlasTests/testTwoBooksShareTheLighthouse` | [H-cross-book-test-only.patch](H-cross-book-test-only.patch) |
| K | `DuoReaderUITests/ShelfAtlasTests/testPhonePage2Font22ColdReopen` | [K-cold-font-test-only.patch](K-cold-font-test-only.patch) |

## 应用、核验及逆向

先核对每个对应原始文件 SHA256，确认与下表一致；在一次性公开副本中执行 git apply --check 再应用单一补丁，核对候选 SHA256 和121文件完整清单仅一处内容变化。仅用 fresh build 和精确 only-testing selector；禁止加额外 fixture flags、跳过保护或调权限。结束可 git apply -R --check 后逆向应用，核对原始SHA256。补丁由 actual stock/已实测候选生成，正向/逆向已在本地按 unified diff hunk 逐字节重构并对比；不伪称新 Apple 执行。三候选原始/结果 inventory 实际均121文件，逐文件SHA核对恰1处变化，逆向还原后对应原始文件逐字节相同。

### E

- 文件：`DuoReaderUITests/ReadingModeVideoTests.swift`
- 原始 SHA256（80157 字节）：`2ec960a4643b771509ba59ea98d12178024b1a39cb0a8491006010993ac06ace`
- 候选 SHA256（83442 字节）：`db50f8fc0329c281fb211eac7a2491690889ec21b93033ca3ffb1c41c1690192`
- 补丁 SHA256：`183299ae4bccbb5735d0ca1f3d33ccbf0a22d7304bd15499673159a0a96117e8`
- 逆向还原 SHA256：`2ec960a4643b771509ba59ea98d12178024b1a39cb0a8491006010993ac06ace`

### H

- 文件：`DuoReaderUITests/AtlasTests.swift`
- 原始 SHA256（5716 字节）：`d671d457ee2ee33b1e3d28ada7ac90af79ad097cf93b25df017f75120a15a5ed`
- 候选 SHA256（9593 字节）：`42443fa59d295112daad5f7b2a657aa50772a226b8739e49b547e09794282910`
- 补丁 SHA256：`5b435a3471b1975a94153642496cdb0a5f5a1a48a2282f810e3a4ae3eebf35b2`
- 逆向还原 SHA256：`d671d457ee2ee33b1e3d28ada7ac90af79ad097cf93b25df017f75120a15a5ed`

### K

- 文件：`DuoReaderUITests/ShelfAtlasTests.swift`
- 原始 SHA256（41075 字节）：`39e5ac02b06f3513da448332e23dc23e0664e34834023a986efb5a3799acf6d6`
- 候选 SHA256（44353 字节）：`586d675706cc8f57a744315db566862d4303cfd446f560f0ade1518448682cf1`
- 补丁 SHA256：`cd9c7e7513df5771a3c9fd9159bcb3af23a9582680e5b36c1f3a69755ecc0f63`
- 逆向还原 SHA256：`39e5ac02b06f3513da448332e23dc23e0664e34834023a986efb5a3799acf6d6`

## 正常实验顺序与限制

按 [Limrun iOS/Xcode 官方流程](https://docs.limrun.com/ios/build-with-xcode)：各自独立最小创建授权与实例限定凭据，仅在真实可用且费用已确认的范围内申请。完成独立 build-for-testing 后才 attach 并核对实际 package；绝不可在正在编译期间 attach（已实际打断编译）。若选择先完成 attach 再构建也须避免并发修改，必须重新确认 build/package、真实27.2 Booted 和唯一已安装测试选择。真实操作由已获授权的实例执行，记录启动/退出码/实际测试计数。连续原始录屏、完整解码、strict PTS/DTS、原始速度独立视听；仅颜色/AX/帧采样不能证明全时净空、连续光学或听声内容。K 新旧PID及installedAt/实际持久数据已核，但无物理数据根inode独立验证，不能提升正式冷持久化。E 可见重启同原段/重点、H 单向跨书，其余双向/Duo/生产范围均不外推。

结束确认实例停止、密钥撤销及实际费用；不在仓库公开实例ID、任何账户/秘密、原始证据媒体或私有路径。无需新增工作流，不要覆盖正式测试。
