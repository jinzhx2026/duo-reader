import Foundation

@main struct BundledLegacyPersistentDomainAdmissionFixture {
    typealias A=BundledLegacyPersistentDomainAdmission
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_LEGACY_PERSISTENT_DOMAIN_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded legacy persistent-domain admission")
    }
    static func main() throws {
        let domain=A.fixtureDomain(UUID()),mist="reader.sample.mist",river="reader.sample.river",
            night="reader.sample.night",hills="reader.sample.hills",foreign="reader.sample.foreign"
        guard let store=UserDefaults(suiteName:domain),
              store.persistentDomain(forName:domain)==nil ||
              store.persistentDomain(forName:domain)?.isEmpty==true else { fail("fresh") }
        defer { store.removePersistentDomain(forName:domain) }
        let pages=LibraryText.harbor.pages,count=pages.count
        guard count>2,LibraryText.river.pages.count>1 else { fail("source") }
        var stock=ReadingRecord(page:1)
        stock.toggleBookmark()
        stock.visit(ReadingWindow(count:count,spread:false,anchor:1))
        stock.annotate(1,ReadingAnnotation(text:"synthetic retained note",important:true,
            quote:String(pages[1].prefix(12)),subject:nil))
        // Deliberate real merged-registration witness: stock load will accept
        // registered data even though the target has no persistent-domain key.
        let fallback=try JSONEncoder().encode(stock)
        store.register(defaults:[mist:fallback])
        guard store.data(forKey:mist)==fallback,
              ReadingRecord.load(key:mist,count:count,store:store)==stock,
              store.persistentDomain(forName:domain)?[mist]==nil,
              A.capture(key:mist,store:store,fixtureDomain:domain) == .failure(.absent)
        else { fail("registration") }
        // Actual stock writer, not a fixture serializer. Exact stored bytes
        // need not equal a second JSONEncoder run because Sets can reorder.
        stock.save(key:mist,store:store)
        guard let written=store.persistentDomain(forName:domain)?[mist] as? Data,
              case .success(let admitted)=A.capture(key:mist,store:store,fixtureDomain:domain),
              admitted.key==mist,admitted.raw==written,admitted.record==stock,
              admitted.record.notes[1]?.text=="synthetic retained note",
              admitted.record.bookmarks==[1],admitted.record.seen==[1],
              store.persistentDomain(forName:domain)?[mist] as? Data == written
        else { fail("stock") }
        let second=ReadingRecord(page:1)
        second.save(key:river,store:store)
        ReadingRecord().save(key:night,store:store)
        ReadingRecord().save(key:hills,store:store)
        guard case .success(let rv)=A.capture(key:river,store:store,fixtureDomain:domain),
              rv.key==river,rv.record==second,rv.raw == (store.persistentDomain(forName:domain)?[river] as? Data),
              case .success = A.capture(key:night,store:store,fixtureDomain:domain),
              case .success = A.capture(key:hills,store:store,fixtureDomain:domain),
              A.capture(key:foreign,store:store,fixtureDomain:domain) == .failure(.foreignKey),
              A.capture(key:"owned.fixture",store:store,fixtureDomain:domain) == .failure(.foreignKey),
              A.capture(key:mist+"\u{0}",store:store,fixtureDomain:domain) == .failure(.foreignKey),
              A.capture(key:mist,store:store,fixtureDomain:"nonfixture") == .failure(.invalidFixtureDomain)
        else { fail("keys") }
        func hold(_ raw:Data,_ reason:A.Rejection,_ code:String) {
            store.set(raw,forKey:mist)
            let before=store.persistentDomain(forName:domain)?[mist] as? Data
            guard before==raw,
                  A.capture(key:mist,store:store,fixtureDomain:domain) == .failure(reason),
                  store.persistentDomain(forName:domain)?[mist] as? Data == before,
                  store.persistentDomain(forName:domain)?[river] as? Data == rv.raw
            else { fail(code) }
        }
        store.set("not a data object",forKey:mist)
        guard A.capture(key:mist,store:store,fixtureDomain:domain) == .failure(.wrongType),
              store.persistentDomain(forName:domain)?[mist] as? String == "not a data object"
        else { fail("type") }
        store.set(17,forKey:mist)
        guard A.capture(key:mist,store:store,fixtureDomain:domain) == .failure(.wrongType),
              store.persistentDomain(forName:domain)?[mist] as? Int == 17
        else { fail("type") }
        hold(Data([0xff,0xfe]),.malformed,"corrupt")
        guard ReadingRecord.load(key:mist,count:count,store:store)==ReadingRecord(),
              store.persistentDomain(forName:domain)?[mist] as? Data == Data([0xff,0xfe])
        else { fail("corrupt") }
        hold(Data(repeating:0,count:(1<<18)+1),.malformed,"cap")
        hold(Data("{\"page\":0,\"bookmarks\":[],\"unknown\":1}".utf8),.malformed,"unknown")
        hold(Data("{\"page\":0,\"bookmarks\":[],\"continuous\":null}".utf8),.malformed,"null")
        hold(Data("{\"page\":0,\"page\":1,\"bookmarks\":[]}".utf8),.malformed,"duplicate")
        hold(Data("{\"page\":0,\"bookmarks\":[0,0]}".utf8),.malformed,"duplicate")
        hold(Data("{\"page\":0,\"bookmarks\":[],\"paragraphCount\":1}".utf8),.importedShape,"imported")
        hold(Data("{\"page\":0,\"bookmarks\":[],\"extracts\":[]}".utf8),.importedShape,"imported")
        // Genuine old stock save, then stock load clamps and filters it.
        var invalid=ReadingRecord(page:count+4)
        invalid.toggleBookmark()
        invalid.annotate(count+3,ReadingAnnotation(text:"retained invalid",important:false,
            quote:"fixture",subject:nil))
        invalid.save(key:mist,store:store)
        guard let out=store.persistentDomain(forName:domain)?[mist] as? Data,
              A.capture(key:mist,store:store,fixtureDomain:domain) == .failure(.bounds),
              store.persistentDomain(forName:domain)?[mist] as? Data == out
        else { fail("bounds") }
        let clamped=ReadingRecord.load(key:mist,count:count,store:store)
        guard clamped.page==count-1,clamped.bookmarks.isEmpty,clamped.notes.isEmpty,
              clamped != invalid,store.persistentDomain(forName:domain)?[mist] as? Data == out
        else { fail("sanitize") }
        hold(Data("{\"page\":0,\"bookmarks\":[],\"visited\":[999999]}".utf8),.bounds,"bounds")
        // Restore only in this disposable synthetic suite, then capture exact
        // previous bytes. Reader itself has never written or normalized data.
        store.removeObject(forKey:mist)
        guard store.persistentDomain(forName:domain)?[mist]==nil,
              store.data(forKey:mist)==fallback,
              A.capture(key:mist,store:store,fixtureDomain:domain) == .failure(.absent)
        else { fail("registration") }
        store.set(written,forKey:mist)
        guard case .success(let end)=A.capture(key:mist,store:store,fixtureDomain:domain),
              end==admitted,store.persistentDomain(forName:domain)?[mist] as? Data == written,
              store.persistentDomain(forName:domain)?[river] as? Data == rv.raw
        else { fail("finish") }
        print("E02_STOCK_PERSISTENT_DOMAIN_STRUCTURAL_ADMISSION_ONLY_OK")
    }
}
