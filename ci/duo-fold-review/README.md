# Duo 第 2 页字号、原生折展与归架冷重开联测候选

只供原生 Duo 的独立测试评审。依据验证分支 dc5a5593，产品基线 1cede001，原始 [ShelfAtlasTests.swift](../../DuoReaderUITests/ShelfAtlasTests.swift) 的 Git blob 为 8d2dc2af7d5558e26c42a3a796fb098924d8681f。原展开与折回分支在第 655–666 行附近返回，冷重开也在字号操作前返回。此前 [字号与展开](../p0-page2-font-unfold-draft/README.md) 和[字号与冷重开](../p0-page2-font-cold-draft/README.md) 的结果不能相加证明一次阅读中的锚点延续。

本目录不启用工作流，不写产品文件，不生成截图。候选 Swift 模板未编译、未运行。可在本目录执行纯离线检查。

```sh
python3 -B -m unittest -v
```

七项检查覆盖候选调用顺序、合成日志正例、丢失/重复/乱序、双页可见但活动页错误、姿态与铰链不一致、折回或冷重开残留双页、不同运行拼接与异常时间。未来可用 `python3 -I -B check.py /private/path/markers.log` 读取单次测试 stdout 的原始 DUO-FOLD 行（保留次序，不能去重、排序或重写值）。只通过标记检查仍须独立验收原片、设备与存储。

## 后续接入条件

- `DuoFoldReviewTests.swift.in` 仅在受控外部副本增加为同名 .swift 测试源。仅限原生 Duo 27.3，要求模拟器、HAS_XCUI_HINGE、SHELF76、DUO_FOLD_REVIEW。唯一目标 `DuoReaderUITests/DuoFoldReviewTests/testFontFoldBackColdPage2`。须单独核对测试枚举、首次执行、同设备身份、原生铰链与两块显示器映射，不允许普通 iPhone、截图、模拟尺寸或手工伪造回执替代。
- 必须先适配独立受控录制器。Runner 文档目录中 `duo-fold-review-<UUID>` 的 `<name>.start` 与 `<name>.end` 依次等待原录制服务真实的同名 .ack，单次等待上限 55 秒。现有录制器尚不支持该目录和组合，不得直接套用旧白名单。转场前需确认相关两个显示来源已正确就绪，转场后保留各来源原速未剪原片和实际时间映射。五个窗口可各自独立，无需全程一条视频。
- 依次为 font（外屏第2页 20→22）、unfold（原生展开）、fold（原生折回）、shelf（先确认外屏原句再只读字号并归架）、cold（终止、同安装重启、重开原书、无补滑核对原句、再只读字号）。每个窗口两条状态加一对开始结束标记，同一测试 UUID 和单调时钟。核实《雾港来信》“回信地址”原文、实际字形重排、单页与双页位置，特别排查首帧错页再跳回。XCTest 等待稳定不能排除瞬态错误。原片不可访问时视觉未确认。
- 仍需被动独立证实旧进程终止、新 PID、同安装和物理数据根、reader.sample.mist 的零基 page=1 及全局字号 22。标记中运行 UUID 是测试端关联值，不能证明设备或安装。真实半折、倒扣、转场真实感、书页厚度均不在离线通过范围内。
