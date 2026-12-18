import Foundation

let book = try ImportedBook.open(URL(fileURLWithPath: CommandLine.arguments[1]))
precondition(book.language == "zh-CN" && book.paragraphs.count == 2)
precondition(MandarinReading.spoken("第6469号信箱，第10页。") == "第六千四百六十九号信箱，第十页。")
precondition(MandarinReading.spoken("第1001章，第16次") == "第一千零一章，第十六次")
precondition(MandarinReading.spoken("第1010页第110章第100回第11节") == "第一千零一十页第一百一十章第一百回第十一节")
let unchanged = "第001号 2026年12月18日 1.25 6469 第12345章"
precondition(MandarinReading.spoken(unchanged) == unchanged)
let fresh = book.paragraphs[0].prefix { $0 != "。" } + "。"
let original = ["第6469号信箱旁边，一阵风从河岸吹来，树叶落在小路上。", String(fresh)]
let rows = original.map { ["text": $0, "spoken": MandarinReading.spoken($0), "lang": "zh-CN"] }
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: rows))
