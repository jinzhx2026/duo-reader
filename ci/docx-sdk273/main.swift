import Foundation

let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let url = folder.appendingPathComponent("Harbor.docx")
let before = try Data(contentsOf: url)
let book = try ImportedBook.open(url)
let snapshot = try ImportedBook.openSnapshot(before, named: url)
let expected = ["雾港观测记录", "清晨，白鹭停在石桥尽头。〔脚注1〕", "第一节 潮线",
                "表1 第1行 第1列：区域", "表1 第1行 第2列：水位", "表1 第2行 第1列：东岸",
                "表1 第2行 第2列：三米", "〔图形仅保留于原件〕", "图一：蓝色与绿色柱。",
                "原文末句：潮线 D09。", "〔脚注1〕此处为合成读数。"]
precondition(book.paragraphs == expected && book.wordHeadings == [0:1,2:2])
precondition(snapshot.paragraphs == expected && snapshot.wordHeadings == book.wordHeadings)
let staged = try BookInbox.stage(url, into: folder.appendingPathComponent("staged"))
let stagedBytes = try Data(contentsOf: staged)
let after = try Data(contentsOf: url)
precondition(staged.pathExtension == "docx" && stagedBytes == before && after == before)
let reject = folder.appendingPathComponent("Reject.docx")
let rejectedBytes = try Data(contentsOf: reject)
do { _ = try ImportedBook.openSnapshot(rejectedBytes, named: reject); fatalError("negative") }
catch is ImportedBook.Failure {}
