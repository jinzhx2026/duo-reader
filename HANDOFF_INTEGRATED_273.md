# 27.3 集成验收

8bb18cd / fda217d，隔离分支 codex/e06-integrated-273。95bd1df 仅 CI 工具。f1d57da / 51244128473 job 158287433164 首次分配，Duo 27.3 已启动，源码归档管道阶段退出141，未到编译和录像。改为单个文件两次解压，比对 DuoReader 和 project.yml，保留 pipefail。

8ecaa81 / [51245819993](https://github.com/jinzhx2026/duo-reader/actions/runs/51245819993/job/158293034013) 首次分配。04:36:45 UTC 未注入产品编译通过，同机另一份源码宽段测试201.880秒通过，实移148pt，第三段可见91.667pt，两次首句，落盘、后台重开、换件拒绝及恢复全文回跳通过。[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/51245819993/artifacts/17626314701) 278.893s/2108样本，末PTS277.677，解码166606/600，最长46.032秒自起点，Home差5.74，换件恢复及点出处差≤0.02，末出处差0.70。未全片人工核验。下一项独立手机 Home，不跳设置，不改门槛。
