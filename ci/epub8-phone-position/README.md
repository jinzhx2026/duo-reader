# 普通机 EPUB 第 8 段定位候选

仅用于 iPhone 16 Pro / iOS 27.2 相同字号、同一 PocketOrbit 样书的独立测试。产品五根仍为 1cede001。原 L 在第 8 段未停稳，未进入归架。本候选独立于此前仅见摘要的 a2f18b64…，两者不能混用或并发重复申请机器。未接入正式 runner 或修改上游摘要白名单。

## 复现

在保留完整 Git 历史的仓库根目录执行。需要 Python 3.10+，输出到全新的仓库外临时目录。只生成测试源码，没有编译、启动模拟器或触发云任务。

```sh
set -eu
work=$(mktemp -d)
python3 -I -B ci/epub8-first-readable-draft/check.py "$PWD" --out "$work/base.swift"
export EPUB8_BASE="$work/base.swift"
python3 -I -B ci/epub8-phone-position/prepare.py "$EPUB8_BASE" "$work/EPUBRootTests.swift"
(cd ci/epub8-phone-position && python3 -B -m unittest -v)
```

- 输入 SHA-256 为 e5264ec14e28dc2dce446226bc5dd0d8175a37844255fae3ebccb1266a3779b2。生成结果 SHA-256 为 5af15f11e4da49f9486c97635aba86e70de0404f9627209437dc5b91d87b77a2。输出文件若已存在则拒绝覆盖。
- 本轮从固定源码还原并校验输入字节后执行生成器和 9 项离线检查。包括拖过后的反向修正、缺少目标时只按可见段落判断方向、停滞与振荡退出、基线漂移拒绝、归架及重开操作逐字节不变。几何模型不模拟 UIKit 惯性，完整历史校验命令待在真实检出目录运行。
- 归架前以段间距 16 pt 的中点为目标，单步最多 20% 视口高度。最多 24 次拖动、5 次换向、连续 3 次无进展退出，55 秒后不再发起手势。每次只在当前视口内操作，停留后复读同一坐标。原有编号、原句、前文不得可见、录屏 marker、归架及重开无补滑条件均保留。四处共同断言另要求整段框在视口内，高度与本样书等行数的第 1 段相差不超过 2 pt。不同字体或换行可能造成保守拒绝。
- 尚未 Apple 编译或实机验证。只有可用免费设备和已确认的隔离环境才可进行后续验证。检查原片第 8 段首行与末行、重开后无补滑，并用[原片复核工具](../phone-reading-review/README.md)辅助检查。AX 框和模型通过均不足以证明阅读位置或 Duo 折展通过。
