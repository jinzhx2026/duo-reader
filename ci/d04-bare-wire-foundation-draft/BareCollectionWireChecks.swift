import Foundation

@main
struct BareCollectionWireChecks {
    static func main() throws {
        let encoder = JSONEncoder(), decoder = JSONDecoder()
        let a = String(repeating: "a", count: 64), b = String(repeating: "b", count: 64)
        let text = "潮汐e\u{301}👩‍🚀"
        let source = BookSource(title: text, author: "题", site: "fixture",
            page: URL(string: "https://example.invalid/book")!,
            download: URL(string: "https://example.invalid/source")!, rights: "synthetic")
        let first = OwnedVolume(id: a, title: text, author: "甲", file: a + ".txt",
            source: nil, hints: "甲\n乙", group: "inbox", manual: false)
        let second = OwnedVolume(id: b, title: "乙", author: "乙", file: b + ".epub",
            source: source, hints: "乙", group: "tech", manual: true)
        func emit(_ label: String, _ raw: Data) {
            print(label + " " + raw.base64EncodedString())
        }
        func object(_ raw: Data) throws -> [String: Any] {
            guard let d = try JSONSerialization.jsonObject(with: raw) as? [String: Any] else {
                throw NSError(domain: "wire-fixture", code: 1)
            }
            return d
        }
        func data(_ d: [String: Any]) throws -> Data {
            try JSONSerialization.data(withJSONObject: d)
        }

        var model = CollectionIndex()
        precondition(model.removed == nil && model.bin.isEmpty)
        let empty = try encoder.encode(model)
        let emptyObject = try object(empty)
        precondition(emptyObject["removed"] == nil)
        emit("empty_omitted", empty)

        model.volumes = [first, second]
        let two = try encoder.encode(model)
        let decoded = try decoder.decode(CollectionIndex.self, from: two)
        precondition(decoded.volumes.count == 2)
        precondition(Array(decoded.volumes[0].title.utf8) == Array(text.utf8))
        precondition(decoded.volumes[0].source == nil && decoded.volumes[1].source == source)
        emit("two_sources", two)

        // Legacy nil/missing optional, explicit null, and present empty array.
        var older = try object(two)
        precondition(older["removed"] == nil)
        older["removed"] = NSNull()
        let null = try data(older)
        let nullDecoded = try decoder.decode(CollectionIndex.self, from: null)
        precondition(nullDecoded.removed == nil && nullDecoded.bin.isEmpty)
        emit("removed_null", null)
        let normalized = try encoder.encode(nullDecoded)
        let normalizedObject = try object(normalized)
        precondition(normalizedObject["removed"] == nil)
        emit("null_reencoded_omitted", normalized)

        older["removed"] = [] as [Any]
        let emptyBin = try data(older)
        let emptyDecoded = try decoder.decode(CollectionIndex.self, from: emptyBin)
        precondition(emptyDecoded.removed != nil && emptyDecoded.bin.isEmpty)
        emit("removed_empty_array", emptyBin)

        // Archive/recover actual stock methods and preserve exact bytes of original title.
        model.archive([b])
        precondition(model.volumes.map(\.id) == [a] && model.bin.map(\.id) == [b]
            && model.bin[0].position == 1 && model.bin[0].book.source == source)
        let archived = try encoder.encode(model)
        let archiveRead = try decoder.decode(CollectionIndex.self, from: archived)
        precondition(archiveRead.bin.count == 1 && archiveRead.bin[0].batch == model.bin[0].batch)
        emit("archive", archived)
        model.deleteGroup("tech")
        let removedGroup = try encoder.encode(model)
        emit("archive_deleted_group", removedGroup)
        model.recover([b])
        precondition(model.bin.isEmpty && model.volumes.map(\.id) == [a,b]
            && model.volumes[1].group == "inbox" && model.volumes[1].manual == false
            && Array(model.volumes[0].title.utf8) == Array(text.utf8))
        emit("recover", try encoder.encode(model))

        // Stock JSONDecoder ignores unknown keys. Strict raw lexical observer shall HOLD
        // instead of permitting a decoded re-encode that discards these bytes.
        var extra = try object(two)
        extra["futureControl"] = ["opaque": 3]
        let unknown = try data(extra)
        let unknownDecoded = try decoder.decode(CollectionIndex.self, from: unknown)
        precondition(unknownDecoded.volumes.count == 2)
        emit("unknown_root_hold", unknown)
        let unknownRoundtrip = try encoder.encode(unknownDecoded)
        let unknownObject = try object(unknownRoundtrip)
        precondition(unknownObject["futureControl"] == nil)
        emit("unknown_root_reencoded", unknownRoundtrip)
        extra.removeValue(forKey: "futureControl")
        var volumes = extra["volumes"] as! [[String: Any]]
        volumes[0]["futureNote"] = "do-not-drop"
        extra["volumes"] = volumes
        let unknownNested = try data(extra)
        let nestedDecoded = try decoder.decode(CollectionIndex.self, from: unknownNested)
        precondition(nestedDecoded.volumes.count == 2)
        emit("unknown_nested_hold", unknownNested)
        let nestedRoundtrip = try encoder.encode(nestedDecoded)
        let reencodedVolumes = try object(nestedRoundtrip)["volumes"] as! [[String: Any]]
        precondition(reencodedVolumes[0]["futureNote"] == nil)
        emit("unknown_nested_reencoded", nestedRoundtrip)

        // Non-duplicate stock Codable data not admitted by conservative lexical fixture.
        var noncanonical = CollectionIndex()
        noncanonical.volumes = [OwnedVolume(id: a, title: text, author: "甲",
            file: "legacy.txt", source: nil, hints: "", group: "inbox", manual: false)]
        let lexicalHold = try encoder.encode(noncanonical)
        let legacyDecoded = try decoder.decode(CollectionIndex.self, from: lexicalHold)
        precondition(legacyDecoded.volumes[0].file == "legacy.txt")
        emit("legacy_filename_hold", lexicalHold)
        print("D04_STOCK_WIRE_SWIFT_ONLY_OK records=13")
    }
}
