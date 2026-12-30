import Foundation

/// Dormant actual Foundation read-only structural admission for the isolated
/// synthetic suite. Not production migration, owner, fresh-disk visibility,
/// source quote/anchor verification or a writer. Never calls UserDefaults.standard.
enum BundledLegacyPersistentDomainAdmission {
    private static let prefix = "duo.legacy-admission.fixture."
    private static let cap = 1 << 18
    enum Rejection: Error, Equatable {
        case invalidFixtureDomain, foreignKey, absent, wrongType, malformed, bounds, importedShape
    }
    struct Snapshot: Equatable {
        let key: String
        let raw: Data
        let record: ReadingRecord
    }
    private static func pageCount(_ key:String) -> Int? {
        // Exact UTF-8 canonical stock sample keys, not a reader.sample prefix.
        let raw=Data(key.utf8)
        switch raw {
        case Data("reader.sample.mist".utf8): return LibraryText.harbor.pages.count
        case Data("reader.sample.river".utf8): return LibraryText.river.pages.count
        case Data("reader.sample.night".utf8): return LibraryText.night.pages.count
        case Data("reader.sample.hills".utf8): return LibraryText.maps.pages.count
        default: return nil
        }
    }
    static func fixtureDomain(_ uuid:UUID) -> String { prefix+uuid.uuidString }
    private static func isFixtureDomain(_ domain:String) -> Bool {
        guard domain.hasPrefix(prefix) else { return false }
        let suffix=String(domain.dropFirst(prefix.count))
        guard let parsed=UUID(uuidString:suffix) else { return false }
        return Data(domain.utf8)==Data(fixtureDomain(parsed).utf8)
    }
    // Actual domain accessor is deliberately scoped to an explicit random
    // fixture name. No registered, volatile, argument or merged domain fallback.
    static func capture(key:String,store:UserDefaults,fixtureDomain domain:String)
      -> Result<Snapshot,Rejection> {
        guard isFixtureDomain(domain) else { return .failure(.invalidFixtureDomain) }
        guard let count=pageCount(key),count>0 else { return .failure(.foreignKey) }
        guard let object=store.persistentDomain(forName:domain)?[key] else { return .failure(.absent) }
        guard let raw=object as? Data else { return .failure(.wrongType) }
        guard !raw.isEmpty,raw.count<=cap,
              let record=try? StrictReadingRecordJSON.readingRecord(from:raw)
        else { return .failure(.malformed) }
        guard record.paragraphCount==nil,record.extracts==nil else { return .failure(.importedShape) }
        guard (0..<count).contains(record.page),
              record.bookmarks.allSatisfy({ (0..<count).contains($0) }),
              record.seen.allSatisfy({ (0..<count).contains($0) }),
              record.notes.keys.allSatisfy({ (0..<count).contains($0) })
        else { return .failure(.bounds) }
        // Retain EXACT persistent bytes; typed record is corroboration only.
        // flowPosition Data and note/pin source accuracy are NOT admitted here.
        return .success(Snapshot(key:key,raw:raw,record:record))
    }
}
