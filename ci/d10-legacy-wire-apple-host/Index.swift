import Foundation
import SwiftUI
import CryptoKit

struct BookSource: Identifiable, Codable, Hashable {
    let title: String
    let author: String
    let site: String
    let page: URL
    let download: URL
    let rights: String
    var id: String { download.absoluteString }
    var language: CatalogLanguage { (site == "中文维基文库" || site == "Pro Git 中文版") ? .chinese : .english }

    static func wiki(_ title: String, _ author: String) -> Self {
        let path = title.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? title
        return Self(title: title, author: author, site: "中文维基文库",
                    page: URL(string: "https://zh.wikisource.org/wiki/" + path)!,
                    download: URL(string: "https://ws-export.wmcloud.org/?format=epub&lang=zh&page=" + path)!,
                    rights: "原作公版 · 导出版本及校注许可请查来源页")
    }
    static let catalog: [Self] = [
        .wiki("桃花源記", "陶淵明"), .wiki("陋室銘", "劉禹錫"),
        .wiki("岳陽樓記", "范仲淹"),
        Self(title: "Pro Git 中文版", author: "Scott Chacon · Ben Straub", site: "Pro Git 中文版",
             page: URL(string: "https://git-scm.com/book/zh/v2")!,
             download: URL(string: "https://github.com/progit/progit2-zh/releases/download/2.1.81/progit.epub")!,
             rights: "第二版 · 中文发布 2.1.81 · CC BY-NC-SA 3.0 · 署名、非商业、相同方式共享"),
        Self(title: "Python for Everybody", author: "Charles R. Severance", site: "PY4E",
             page: URL(string: "https://www.py4e.com/book.php")!,
             download: URL(string: "https://do1.dr-chuck.com/pythonlearn/EN_us/pythonlearn.epub")!,
             rights: "英文版 · 作者提供免费 EPUB，转载前请核对书内许可"),
        Self(title: "Eloquent JavaScript", author: "Marijn Haverbeke", site: "Eloquent JavaScript",
             page: URL(string: "https://eloquentjavascript.net/")!,
             download: URL(string: "https://eloquentjavascript.net/Eloquent_JavaScript.epub")!,
             rights: "英文官网第四版 · 正文 CC BY-NC，非商业使用须署名")
    ]
}

struct StackGroup: Identifiable, Codable, Hashable {
    var id: String
    var name: String
    var words: [String]
    static let defaults = [
        StackGroup(id: "literature", name: "文学", words: ["文学","小说","散文","诗词","桃花源","陋室","岳陽樓","登鹳雀楼","静夜思","novel","fiction","poetry"]),
        StackGroup(id: "geography", name: "地理", words: ["河流","地理","地貌","geography"]),
        StackGroup(id: "astronomy", name: "天文", words: ["星系","星空","天文","astronomy"]),
        StackGroup(id: "maps", name: "地图", words: ["地图","航海图","测绘","cartography"]),
        StackGroup(id: "history", name: "历史", words: ["历史","史记","朝代","传记","history","biography"]),
        StackGroup(id: "science", name: "自然科学", words: ["科学","生物","物理","science"]),
        StackGroup(id: "tech", name: "技术", words: ["编程","程序设计","算法","计算机","pro git","programming","javascript","python"]),
        StackGroup(id: "inbox", name: "待整理", words: [])
    ]
}

struct OwnedVolume: Identifiable, Codable, Hashable {
    let id: String
    var title: String
    let author: String
    let file: String
    let source: BookSource?
    var hints: String
    var group: String
    var manual: Bool
    var storageKey: String { "owned." + id }
    var jacketColor: Color {
        let hue = UInt32(id.prefix(6), radix: 16) ?? 0
        return Color(hue: Double(hue % 360) / 360, saturation: 0.58, brightness: 0.36)
    }
    var jacketURL: URL {
        URL.cachesDirectory.appendingPathComponent("duo-board-v1-" + String(id.prefix(64).filter(\.isHexDigit)) + ".jpg")
    }
}

struct RemovedVolume: Identifiable, Codable {
    let book: OwnedVolume
    let position: Int
    let batch: UUID
    var id: String { book.id }
}

struct CollectionIndex: Codable {
    var groups = StackGroup.defaults
    var volumes: [OwnedVolume] = []
    var automatic = true
    // Optional so manifests written before the recycle bin still decode.
    var removed: [RemovedVolume]?
    var bin: [RemovedVolume] { removed ?? [] }

    mutating func archive(_ ids: Set<String>) {
        let batch = UUID()
        let entries = volumes.enumerated().compactMap { offset, book in
            ids.contains(book.id) ? RemovedVolume(book: book, position: offset, batch: batch) : nil
        }
        guard !entries.isEmpty else { return }
        removed = entries + bin
        volumes.removeAll { ids.contains($0.id) }
    }

    mutating func recover(_ ids: Set<String>) {
        var live = Set(volumes.map(\.id))
        for entry in bin where ids.contains(entry.id) && live.insert(entry.id).inserted {
            var book = entry.book
            if !groups.contains(where: { $0.id == book.group }) {
                book.group = "inbox"
                book.manual = false
            }
            volumes.insert(book, at: min(volumes.count, max(0, entry.position)))
        }
        removed = bin.filter { !ids.contains($0.id) }
    }

    func suggest(_ hints: String) -> String {
        let lines = hints.components(separatedBy: "\n")
        var best = "inbox", score = 0
        for group in groups where group.id != "inbox" {
            let points = group.words.reduce(0) { total, word in
                total + (lines.first?.localizedCaseInsensitiveContains(word) == true ? 5 :
                            (hints.localizedCaseInsensitiveContains(word) ? 1 : 0))
            }
            if points > score { score = points; best = group.id }
        }
        return best
    }

    mutating func assign(_ ids: Set<String>, to target: String?) {
        if let target, !groups.contains(where: { $0.id == target }) { return }
        for i in volumes.indices where ids.contains(volumes[i].id) {
            let destination = target ?? suggest(volumes[i].hints)
            volumes[i].group = destination
            volumes[i].manual = target != nil
        }
    }

    mutating func shiftGroup(_ id: String, by step: Int) {
        guard step == -1 || step == 1, let i = groups.firstIndex(where: { $0.id == id }),
              groups.indices.contains(i + step) else { return }
        groups.swapAt(i, i + step)
    }

    mutating func deleteGroup(_ id: String) {
        guard id != "inbox", groups.contains(where: { $0.id == id }) else { return }
        groups.removeAll { $0.id == id }
        for i in volumes.indices where volumes[i].group == id {
            volumes[i].group = "inbox"
            volumes[i].manual = false
        }
    }

    mutating func organize() {
        for i in volumes.indices where !volumes[i].manual {
            let target = suggest(volumes[i].hints)
            volumes[i].group = target
        }
    }
}

