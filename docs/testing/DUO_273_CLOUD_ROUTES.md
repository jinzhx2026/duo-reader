# iPhone Duo 27.3 云端验收路线（2026-12-25）

## 10:32 实测更新（北京时间）

- **同一诊断候选已原生编译。** 一次复查未分配托管机；[下一次](https://github.com/jinzhx2026/duo-reader/actions/runs/51705945994/job/159838255427)有机器，官方 XcodeGen 下载、安装通过，但工程生成失败。隔离环境补上 XcodeGen 要求的 `USER` 后，[验证运行](https://github.com/jinzhx2026/duo-reader/actions/runs/51707969820/job/159844939000)通过工程生成、真实 Swift 编译和 App/扩展/UI 测试产物核验。应用源未提交此诊断改动。
- **真实画面仍待核验。** [原生 Duo 180° 首次开书](https://github.com/jinzhx2026/duo-reader/actions/runs/51709939422)已排队，只测内屏正式入口和开书。成功后仅保留短期加密包，原片不明文公开；独立核验模型、原片完整性、封面中间帧和双页衔接，分开记录。此次不替代真机倒扣或听书首音验证。

## 09:43 实测更新（北京时间）

- **公有算力是主路线，私有计算额度不再是前提。** 按用户 09:26 指示使用现有公有验证分支的标准免费云 Mac；公开的源码、运行状态与不可公开的原始记录分开。既有产品 main 不改。
- **合成回传已实证。** [Mac 运行](https://github.com/jinzhx2026/duo-reader/actions/runs/51702364687)生成 4 KiB 随机内容，仅一个 age 密文产物。私下下载核对 GitHub ZIP 摘要、内层摘要和原文摘要，密文篡改后拒收。另在私有云环境做了 160 MiB 随机数据逐字节复核，截断和错钥均拒收。后一个是离线测试，并非 160 MiB GitHub 上传测试。未传任何产品画面或日志。
- **正式接续的编译关。** [诊断编译首轮](https://github.com/jinzhx2026/duo-reader/actions/runs/51703129494)已实际获得 Mac，基线、观测补丁、Xcode 27.3 和 Metal 均过；停在 XcodeGen，未开始 Swift 编译。[最小修订复查](https://github.com/jinzhx2026/duo-reader/actions/runs/51703705673)改用校验过的 XcodeGen 2.46.0 官方发布包，分别记录下载、安装、生成及项目检查，无产品改动。编译及实际录屏需分别验收。

## 09:20 实测更新（北京时间）

- **GitHub 标准云机的 27.3 能力已通过。** [复测原记录](https://github.com/jinzhx2026/duo-reader/actions/runs/51698252672/job/159813127581)确认同一台 Apple Silicon 主机已安装官方 iOS 27.3（24C64），启动原生 Duo `iPhone19,4`，补装匹配的 Metal Toolchain 27C47 后成功编译并链接最小着色器。每台新 VM 仍须检查。无产品测试或产品录屏。
- **原片须走私有路径。** [私有标准 `xcode-27`](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#standard-github-hosted-runners-for-private-repositories)是候选，但已实际核对本月私有计算免费额度用尽、超额付费被阻止；未更改设置。公开仓库的 GitHub 构建产物不等于私有记录。额度刷新后，可先在独立私有 CI 用非产品小文件证明私有下载，再固定验证分支提交实录。不切换账户、不降到 27.2、不改产品主分支。
- **其他云提供商。** [GitLab](https://docs.gitlab.com/ci/runners/hosted_runners/macos/)正常的托管 macOS 私有路径要求付费层；[Semaphore 镜像](https://docs.semaphore.io/reference/os-apple)目前公布 Xcode/iOS 27.0，[免费计划也不能建私有项目](https://docs.semaphore.io/getting-started/faq)。两条不作替代。Codemagic 额度刷新后的单项仍为已知最快的私有原片路线；若其他免费合规路径先通过则立即采用。

## 09:00 实测更新（北京时间）

- **派机与工具链分别判断。** 12 月 12 日同时分到的两台 `xcode-27-arm64` 跑的是 Xcode 27.1。最新[双路对照](https://github.com/jinzhx2026/duo-reader/actions/runs/51694130341)中，`macos-26` 未分配托管机，平台报告 ARM Mac 容量限制；`xcode-27` 分到机器并实际启动 iPhone 17 / iOS 27.2，只是能力对照，不是产品测试。不需要因为这些结果换账号；平台内部调度原因未证实。
- **iOS 27.3 已能启动。** [能力检查第 2 次](https://github.com/jinzhx2026/duo-reader/actions/runs/51619261830/attempts/2)实际分到 Apple Silicon 云机，确认 Xcode 27.3（27C47）及 SDK 27.3；镜像未预装 iOS 27.3 Runtime，已通过 Apple 下载并安装 24C64，实际启动 `iPhone19,4` 后确认系统版本 27.3。终止于缺少独立 Metal 工具链，并非系统无法启动；没有跑产品或录屏。
- **下一关：Metal。** [复测](https://github.com/jinzhx2026/duo-reader/actions/runs/51698252672)仅按 [Apple 官方方式](https://developer.apple.com/documentation/xcode/downloading-and-installing-additional-xcode-components)补装 Metal，并尝试编译链接一个最小着色器。复测后还需确认可以私下取回原始录屏才能安排产品验收。优先 27.3；确认不可用后才把与折叠及本版本无关的普通 iPhone 功能安排在 27.2。
- **Codemagic 仍为已有实测的备选。** 最近记录为 243/250 分钟已用、自动付费关闭；剩余额度不足以继续此前的单项。不能以早先余额作为当前余额，等额度刷新后重验再派。

## 历史记录

- **已恢复可派发：Codemagic。** 原 25 分钟是工作流自己的上限，不是[平台最低值](https://docs.codemagic.io/yaml/yaml/)。实际核对个人 M2 227/250 已用、付费关闭，将内屏单项改到 20 分钟。[CI 配置 e72c10d](https://github.com/jinzhx2026/duo-cloud-ci/commit/e72c10d9c5420729e4386f878207cf7fd4e3d789)只调时限，固定产品验证提交 `c24654f53235c3d31f069c90c78b2aa6d21fc3f5`。[本次运行](https://codemagic.io/app/6b2cd8db02fc83e8b9f15151/build/6b2da76b2ec2fb6a1d448fd0)已派发。云机分配、XCTest、双页录屏核验分开记录。
- **优先独立备选：CircleCI。** [镜像清单](https://circle-macos-docs.s3.amazonaws.com/image-manifest/v20305/manifest.txt)同时列 Xcode 27.3 / 27C47、iOS 27.3、iPhone Duo；[公开定价](https://circleci.com/pricing/)列免费 macOS 额度。仍须确认实际免费组织、无自动购额或超额收费，以及是否可只接独立 CI 仓库。邮箱登录此前遇到 MFA；[官方公开仓库登录选项](https://circleci.com/docs/guides/getting-started/first-steps/)可另查，不能以“只构建一个项目”替代对授权范围的检查。
- **条件备选：Appcircle。** [免费 Starter](https://appcircle.io/pricing)、[Apple Silicon Xcode 27.3](https://docs.appcircle.io/infrastructure/ios-build-infrastructure)和[导出产物](https://docs.appcircle.io/workflows/common-workflow-steps/export-build-artifacts)均有官方依据；[新注册要求公司邮箱](https://docs.appcircle.io/account/my-account/sign-up-login)，Duo 27.3 运行时和真实录屏能力尚未实测。
- **暂不采用：** [GitHub 最近预检](https://github.com/jinzhx2026/duo-reader/actions/runs/51619261830/job/159550714700)没有分配托管机，无测试步骤，不代表永久不可用；无恢复信号不重复排队。[Bitrise](https://docs.bitrise.io/en/bitrise-ci/getting-started/getting-started)试用要验证卡并暂扣 0.01 美元；[Expo 托管 Duo](https://docs.expo.dev/eas/simulators/reference/devices/)目前使用 Xcode 27.1，不能替代 27.3。Xcode Cloud 仅在已有合资格会员及可取原片条件下考虑。

独立渠道通过条件：先用无产品数据的检查确认主机架构、Xcode/SDK/runtime、iPhone19,4、Metal、内外屏映射及能取原片；再用锁定提交的同一正式用例实录。免费和权限范围必须实际核对。不上产品主分支、不打开自动触发、不触达本地 Mac、不公开原片或日志。
## 10:35–10:39 多渠道复核（2026-12-26）

最新 [GitHub EPUB](https://github.com/jinzhx2026/duo-reader/actions/runs/51884295570) 已获标准免费 Mac 并运行，不另投相同原生批次。上一次分配前取消与 [actions/runner#4833](https://github.com/actions/runner/issues/4833)、[GitHub 社区持续反馈](https://github.com/orgs/community/discussions/211885) 及 [GitHub 官方 runner 容量说明](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) 一致；别把无执行的队列终止当代码失败，增加 job timeout 不能保证排队窗口更长。历史解决方案是精确工具链/运行时/Metal 检查、短批次、无分配后退避单次重试，以及既有 Codemagic 独立项目；非 Apple 预检继续在普通云机执行。

- **Codemagic** 现有 Duo 项目历史真实通过；其 [官方镜像](https://docs.codemagic.io/specs-macos/xcode-27-3/) 同时有 Xcode 27.3 (27C47)、iOS 27.3、iPhone 17 与 Duo。官方 [个人 M2 免费额度](https://docs.codemagic.io/billing/pricing/) 250 分钟/月。历史 243/250 已用不代表当前；云浏览器当前退出登录，GitHub 身份授权关卡未通过，等待用户明确登录许可后核实时余额、关闭超额付费和已接入独立 CI 仓库。没有换账户、注册或触发收费。
- **CircleCI** [官方 27.3 镜像](https://circleci.com/docs/guides/execute/using-macos/)、[公开 macOS 免费 30,000 credits](https://circleci.com/docs/guides/plans-pricing/credits/) 及 [只授权公开仓库的登录选项](https://circleci.com/docs/guides/getting-started/first-steps/) 仍成立；直接只读获取 [官方 VM manifest](https://circle-macos-docs.s3.amazonaws.com/image-manifest/v20305/manifest.txt) 再次确认 27C47、iOS 27.3 及 iPhone Duo 设备。需要账户登录、真实免费额度及只选独立 repo 的范围确认；先空白 Duo probe（runtime/机型/双屏/Metal/清理），再正式一项真实 UI。
- **其他路径**：Xcode Cloud [会员含 25 小时](https://developer.apple.com/xcode-cloud/get-started/) 仅现有合格会员可用；不新购。标准 GitHub 其他 Mac 镜像不一定装 Xcode 27.3，不能以换 label 降版本。无可用用户 Mac 连接，本地自托管也不作绕行；公开仓库不接管个人 Mac。历史 Bitrise、Appcircle、Expo/Altare 的限制仍须满足 27.3、Duo、零新增付费和原片门槛才考虑。

已写 [独立双渠道备用配置草案](../../ci/portable-native-draft/README.md)：锁精确合并产品、官方 Xcode 27.3/SDK/Metal、Apple Silicon、精确 runtime；使用已有 TXT/EPUB/取消/双书 PDF 用例，预检单独，回执仅有 age 密文，输出只含阶段和摘要。CircleCI 默认不运行、显式参数及单独 CI 分支、30 分钟墙钟限制；Codemagic M2 15/25 分钟上限、API 触发、无自动触发。不放在激活配置路径、未连接新服务、未消耗免费额度。Bash、配置解析、超时正反例和集成源门槛通过；实际备用提供商账户、Mac 分配和原生仍未验。

### 2026-12-26 12:51 · 备用原生配置完善，等待账户授权

公开免费 Mac 的 [TXT 51897451428](https://github.com/jinzhx2026/duo-reader/actions/runs/51897451428)
在分配前取消、零步骤零回执，不算产品失败。保留退避重试机制；不改 27.3 或付费，不另并行占用。
备用模板已更新到同一正式六路径产品与最新 TXT HEVC 取证脚本，新增 DOCX 入口及一次性 checkout
中的精确宿主路径适配（Xcode 27.3 build 27C47、模拟 SDK、运行时和 Metal 校验保持不变）。
配置未部署、未登录/授权、未启用任何账单或自动触发；真实免费余额和设备能力仍须验证。
