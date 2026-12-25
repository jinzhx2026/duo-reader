# DOCX 27.3 · 原件、结构与拒收边界

本轮只生成己方合成测试文档，不修改已编译候选。正例是已有 Harbor.docx 的精确原件与包含相同 ZIP 成员、不同存储方式的副本；二者字节摘要不同、文档内容相同，需分别核对原件、段落及索引，不能以文件名代替字节身份。

```sh
tmp=$(mktemp -d)
python3 -c 'import base64; from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(base64.b64decode(b"".join(Path("ci/docx-sdk273/Harbor.b64").read_bytes().splitlines()), validate=True))' "$tmp/Harbor.docx"
python3 ci/docx-matrix/build_fixtures.py "$tmp/Harbor.docx" "$tmp/fixtures"
python3 -m unittest discover -s ci/docx-matrix -v
```

生成 10 件及 SHA-256 清单，重复生成字节一致；源 SHA 不符和已存在目标目录拒绝。不会解压包到文件系统、执行 XML 或访问网络。清单 expected 是**预期**，不是 Swift 或 iOS 结果。

| 样本 | 验收目标 |
|---|---|
| Harbor-original / Harbor-stored | 两件分别经正式 Files 选择；原件字节一致、唯一馆藏条目；读出 11 段中文、标题、表格、脚注、图片占位；重开同一阅读段。ZIP 存储方式差异不改变原文。 |
| Reject-missing-footnote | 有正文引用但缺脚注，拒绝而非静默丢失。 |
| Reject-external-main | 拒绝外部主关系，不访问网络。 |
| Reject-wrong-main-type | 非受支持 DOCX 类型拒收；并非真实宏文档。 |
| Reject-malformed-xml | 损坏 XML 拒收。 |
| Reject-case-duplicate / Reject-parent-path | 重复路径、父路径拒收。 |
| Reject-CRC / Reject-encrypted-flag | 校验错误、加密标志拒收；后者不是实际密码保护文件，不算密码文档验收。 |

先用独立候选的原生解析入口检验 2 正、8 反；核对实际类型错误。产品 UI 分短批，开始前记录馆藏/索引，选入正例后核对原始摘要、唯一记录、正文、重开；反例后必须显示明确拒收，不新增馆藏或原件，既有书不受影响。取消不等于解析拒收，另按实际系统面板验证。图片仅保存在原件，不宣称 Word 原版、全部版式、旧 DOC 或分享扩展的实际支持。仍需 27.3 原生编译、真实录屏和独立私有回执；不跳过当前 TXT 正式选件门槛。
