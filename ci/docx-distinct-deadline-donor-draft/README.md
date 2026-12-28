# 长 DOCX 统一 60 秒版的供件绑定草案

[新的期限源码](https://github.com/jinzhx2026/duo-reader/actions/runs/52253109616)已实际在云 Mac 用同机 XCTest 类型检查通过，不能继承为 App 或录屏通过。它与先前不同的源摘要绑定新的 A/B 作用域：两处句子、原件字节、系统 Files 的复制路径、录屏请求名和顺序均不改，仅用新的驱动执行。旧版供件清单仍拒绝新版驱动，不混用证据。

复核：`python3 -B ci/docx-distinct-deadline-donor-draft/donor_scope_deadline.py /path/to/verified-checkout /path/to/deadline-test.swift /fresh/outside/path`。固定输入下正例加三个反例已本地核验；原件构造仅在内存。这个草案没有接入模拟器、启动工作流、接收片段或上传。实际验收仍需分别从真实 Files 导入，录下归架前和无滚动重开的第一条完整可读句，在同次原片上独立核实。
