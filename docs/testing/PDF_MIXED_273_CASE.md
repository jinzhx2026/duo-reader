# PDF 27.3：混合文字层、重排选择与重开

新增合成样本只用于测试。三页依次来自现有己方合成样本：文字版第 1 页、扫描版第 1 页、文字版第 2 页。纸面没有来自真实文档的内容。不要改动已通过编译的两个基准文件。

从当前验证分支 checkout，使用 pypdf 6.21.4 和 Poppler。在临时目录执行，避免覆盖已有材料。

```bash
tmp=$(mktemp -d)
openssl base64 -d -in ci/pdf-sdk273/Harbor-text.pdf.b64 > "$tmp/Harbor-text.pdf"
openssl base64 -d -in ci/pdf-sdk273/Harbor-image.pdf.b64 > "$tmp/Harbor-image.pdf"
python3 ci/pdf-mixed/build_fixture.py "$tmp/Harbor-text.pdf" "$tmp/Harbor-image.pdf" "$tmp/DuoReader-Harbor-mixed.pdf"
```

脚本会核对固定 SHA、文本层与原始页 96 DPI 渲染。基准生成结果：
`a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5`。重复生成应同摘要，供件字节被改动应拒绝，已有目标不得覆盖。是合成文件检查，不是 PDFKit 或 UI 结果。

单独应用已编译的 PDF 候选，不叠加 DOCX。27.3 实机模拟器走正式「本地」Files，或在正式选件尚未通过时另测隔离阅读器并明确不记为导入。正式入库时保留选件、字节、唯一记录证据。依次独立记录：

1. **先看原版**：混合样本第 1 页原版可见；切换重排，字号 20→22。
2. **移到第 2 页**：同一本书走到扫描页，自动显示这一页原版，重排不可用，明确没有做 OCR；记录实际页面而非只看文字提示。
3. **关书及重开**：仍在第 2 页且保留原版显示；去第 3 页，有文字层，同一本书应恢复先前选择的重排与 22 磅。文本内容要对应第 3 页，不可复用之前的行。
4. **显式改回原版**：第 3 页切原版后再回第 1 页或重开，不应自行重排。用另一份文档确认设置按书隔离。两种模式均不改原始文件。
5. **分别报告**：App/XCTest、原片可见结果、真实 Files 导入、PDF 页级位置、OCR 未实现；没有原片证据不验 UI，不据此宣称支持所有 PDF。原片私下核验。
