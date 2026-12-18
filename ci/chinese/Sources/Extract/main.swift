import Foundation

let book = try ImportedBook.open(URL(fileURLWithPath: CommandLine.arguments[1]))
precondition(book.language == "zh-CN" && book.paragraphs.count == 2)
print(book.paragraphs[0])
