import Foundation

@main
enum CollectionChecks {
    static func main() throws {
        let rows: [(String?,String?,String?,CatalogScope)] = [
            ("USA","CN","US",.mainland), ("CHN","US","US",.mainland),
            ("USA","US","CN",.us), ("JPN","JP","US",.general),
            ("USA","DE","US",.general), ("FRA","US","US",.general),
            (nil,"CN","US",.mainland), (nil,"US","US",.general),
            ("USA",nil,"CN",.mainland), ("USA",nil,"US",.local),
            (nil,nil,nil,.local), (nil,"ZZ","001",.local),
            ("CHN",nil,nil,.mainland), ("USA"," cn ","US",.mainland)
        ]
        for (shop, fix, system, expected) in rows {
            precondition(SourcePolicy.scope(shop: shop, fix: fix, system: system, online: true) == expected)
            precondition(SourcePolicy.scope(shop: shop, fix: fix, system: system, online: false) == .local)
        }
        precondition(SourcePolicy.language(.automatic, preferences: ["ja","en-US"], country: "US") == .english)
        precondition(SourcePolicy.language(.english, preferences: ["zh"], country: "CN") == .english)
        precondition(SourcePolicy.language(.automatic, preferences: ["zh-Hans"], country: "JP") == .chinese)
        var data = CollectionIndex()
        precondition(HallRack.layout(data).count == 4)
        for first in [true,false] {
            for section in LibrarySection.allCases {
                let all = ShelfAddress.emptySlots(section, firstFloor: first, occupied: [])
                precondition(Set(all).count == 6 && all.contains(25) == !first)
                for mask in 0..<64 {
                    let occupied = Set(all.indices.filter { (mask & (1 << $0)) != 0 }.map { all[$0] })
                    let free = ShelfAddress.emptySlots(section, firstFloor: first, occupied: occupied)
                    precondition(Set(free).isDisjoint(with: occupied) && occupied.count + free.count == 6)
                }
            }
        }
        precondition(data.suggest("算法设计") == "tech")
        precondition(data.suggest("星系与天文") == "astronomy")
        precondition(data.suggest("Unknown") == "inbox")
        data.groups.insert(StackGroup(id: "mine", name: "我的专题", words: ["星系"]), at: 0)
        precondition(data.suggest("星系") == "mine")
        for id in 0..<200 {
            data.volumes.append(OwnedVolume(id: String(id), title: "星系", author: "A", file: "b.txt",
                                            source: nil, hints: "星系", group: "literature", manual: id % 2 == 0))
        }
        // Empty custom categories, expansion, overflow and removing the last copy.
        var growing = data
        growing.volumes = []
        precondition(HallRack.layout(growing).count == 4)
        growing.volumes = Array(data.volumes.prefix(6))
        precondition(HallRack.layout(growing).count == 4)
        growing.volumes.append(data.volumes[6])
        precondition(HallRack.layout(growing).count == 5)
        growing.volumes.removeLast()
        precondition(HallRack.layout(growing).count == 4)
        growing.volumes[0].group = "mine"
        let added = HallRack.layout(growing)
        precondition(added.count == 5 && added.last?.groupID == "mine")
        growing.volumes.removeFirst()
        precondition(HallRack.layout(growing).count == 4)
        data.groups[0].name = "深空"
        data.organize()
        precondition(data.volumes[0].group == "literature" && data.volumes[1].group == "mine")
        let persisted = try JSONDecoder().decode(CollectionIndex.self, from: JSONEncoder().encode(data))
        let racks = HallRack.layout(persisted)
        precondition(racks.contains { $0.title == "深空" })
        let physical = racks.flatMap(\.books)
        precondition(Set(physical.map(\.storageKey)).count == 200 && physical.count == 200)
        for (i, rack) in racks.enumerated() {
            var slots: Set<Int> = i < 4 ? [25] : []
            for book in rack.books {
                precondition(book.address.section.rawValue == i % 4)
                precondition((0...50).contains(book.address.slot) && slots.insert(book.address.slot).inserted)
            }
        }
        precondition(racks.allSatisfy { $0.books.count <= 6 })
        func verifyDirectory(_ index: CollectionIndex) {
            let rows = HallRack.layout(index)
            let directory = RackDirectory(rows)
            precondition(directory.byBook.count == index.volumes.count)
            for item in index.volumes {
                let place = directory.byBook[item.storageKey]!
                precondition(rows[place.rack].groupID == item.group)
                precondition(directory.lookup(" " + place.code.lowercased() + " ")?.book.storageKey == item.storageKey)
                precondition(place.book.address.section.rawValue == place.rack % 4)
                precondition(place.floor == place.rack / 4)
            }
            precondition(directory.lookup("1-A01") == nil && directory.lookup("0-B03") == nil)
        }
        verifyDirectory(data)
        let directory = RackDirectory(racks)
        precondition(directory.lookup("1-A02")?.book.storageKey == data.volumes[0].storageKey)
        precondition(directory.lookup("2-A01")?.book.storageKey == data.volumes[1].storageKey)
        precondition(directory.lookup("2-B01")?.book.storageKey == data.volumes[13].storageKey)
        let levels = HallLevel.matching(racks, query: "")
        precondition(levels.flatMap(\.racks) == Array(racks.indices))
        precondition(levels.reduce(0) { $0 + $1.count } == 200)
        let single = HallLevel.matching(racks, query: " 2-b01 ")
        precondition(single.count == 1 && single[0].id == 1 && single[0].racks == [5])
        precondition(single[0].count == 24)
        precondition(HallLevel.matching(racks, query: "深空").flatMap(\.racks).count == 17)
        precondition(HallLevel.matching(racks, query: "星系").flatMap(\.racks).count == 34)
        precondition(HallLevel.matching(racks, query: "未命中").isEmpty)
        precondition(HallLevel.matching([], query: "").isEmpty)
        precondition(levels.last?.racks.count == 1)
        var batch = data
        let selected = Set(batch.volumes.prefix(137).map(\.id))
        var trash = try JSONDecoder().decode(CollectionIndex.self, from: JSONEncoder().encode(data))
        precondition(trash.removed == nil)
        trash.archive(selected)
        trash.archive(selected)
        precondition(trash.bin.count == 137 && trash.volumes.count == 63)
        precondition(Set(trash.bin.map(\.batch)).count == 1)
        precondition(HallRack.layout(trash).flatMap(\.books).count == 63)
        trash = try JSONDecoder().decode(CollectionIndex.self, from: JSONEncoder().encode(trash))
        verifyDirectory(trash)
        precondition(RackDirectory(HallRack.layout(trash)).byBook[data.volumes[0].storageKey] == nil)
        trash.recover(selected)
        verifyDirectory(trash)
        trash.recover(selected)
        precondition(trash.bin.isEmpty && trash.volumes == data.volumes)
        trash.archive(["0","1","7"])
        trash.archive(["4"])
        precondition(trash.bin.first?.batch != trash.bin.last?.batch)
        trash.recover(["4"])
        trash.deleteGroup("mine")
        trash.recover(["0","1","7"])
        precondition(trash.volumes[0] == data.volumes[0])
        precondition(trash.volumes[1].group == "inbox" && !trash.volumes[1].manual)
        precondition(trash.volumes.map(\.id) == data.volumes.map(\.id))
        batch.assign(selected, to: "missing")
        precondition(batch.volumes == data.volumes)
        batch.assign(selected, to: "tech")
        batch.organize()
        verifyDirectory(batch)
        precondition(batch.volumes.prefix(137).allSatisfy { $0.manual && $0.group == "tech" })
        precondition(batch.volumes.dropFirst(137).elementsEqual(data.volumes.dropFirst(137)))
        batch.shiftGroup("mine", by: -1)
        precondition(batch.groups == data.groups)
        batch.shiftGroup("mine", by: 1)
        batch.shiftGroup("mine", by: 1)
        batch.shiftGroup("mine", by: 1)
        precondition(batch.suggest("星系") == "astronomy")
        batch.assign(selected, to: nil)
        let restored = try JSONDecoder().decode(CollectionIndex.self, from: JSONEncoder().encode(batch))
        precondition(restored.groups == batch.groups)
        precondition(restored.volumes.prefix(137).allSatisfy { !$0.manual && $0.group == "astronomy" })
        precondition(Set(HallRack.layout(restored).flatMap(\.books).map(\.storageKey)) == Set(physical.map(\.storageKey)))
        data.deleteGroup("mine")
        data.deleteGroup("inbox")
        precondition(data.groups.contains { $0.id == "inbox" })
        precondition(data.volumes.filter { $0.group == "inbox" && !$0.manual }.count == 100)
        precondition(data.volumes.filter { $0.group == "literature" && $0.manual }.count == 100)
        data.organize()
        precondition(data.volumes.filter { $0.group == "astronomy" }.count == 100)
        data.deleteGroup("literature")
        precondition(HallRack.layout(data).first?.books.isEmpty == true)
        precondition(Set(HallRack.layout(data).flatMap(\.books).map(\.storageKey)) == Set(physical.map(\.storageKey)))
        data.volumes.removeAll()
        verifyDirectory(data)
        precondition(HallRack.layout(data).count == 4)
        precondition(Set(BookSource.catalog.map(\.id)).count == BookSource.catalog.count)
        for source in BookSource.catalog { print(source.download.absoluteString) }
    }
}
