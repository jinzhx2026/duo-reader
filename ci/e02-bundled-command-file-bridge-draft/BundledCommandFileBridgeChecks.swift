import Foundation
import Glibc

@main
struct BundledCommandFileBridgeChecks {
    typealias B = BundledFixtureCommandFileBridge
    typealias E = BundledFixtureEnvelope
    static func fail(_ code: String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_COMMAND_BRIDGE_FAILURE code=" + code + "\n").utf8))
        preconditionFailure("bounded command bridge")
    }
    static func identity(_ path:String, _ name:String) -> String {
        var s = stat()
        guard lstat(path+"/"+name,&s) == 0, s.st_uid == geteuid(),
              (s.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG),
              (s.st_mode & mode_t(0o7777)) == mode_t(0o600), s.st_nlink == 1 else { fail("identity") }
        return "\(UInt64(s.st_dev)):\(UInt64(s.st_ino))"
    }
    static func stamps(_ path:String, _ settled:Bool) -> String {
        let names = ["legacy.fixture","legacy.backup","migration.envelope","command.pending"] + (settled ? ["command.ack"] : [])
        return names.map { identity(path,$0) }.joined(separator:",")
    }
    @MainActor static func main() throws {
        let args = CommandLine.arguments
        guard args.count == 4 || args.count == 6 else { fail("args") }
        let role = args[1], mode = args[2], path = args[3]
        guard mode == "settled" || mode == "withheld" else { fail("mode") }
        let key = "reader.sample.mist", pid = ProcessInfo.processInfo.processIdentifier
        let bridge = try B(path:path,key:key)
        let legacy = try IsolatedNoReplaceFile(path:path,member:.legacy)
        let backup = try IsolatedNoReplaceFile(path:path,member:.backup)
        let envelope = try IsolatedNoReplaceFile(path:path,member:.envelope)
        let pending = try IsolatedNoReplaceFile(path:path,member:.pending)
        let ack = try IsolatedNoReplaceFile(path:path,member:.ack)
        let prefix = #" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e" : "#
        let suffix = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false } "#
        let raw = Data((prefix+"0"+suffix).utf8), updated = Data((prefix+"1"+suffix).utf8)
        let source = try E.Source.canonical(key), baseline = try E.digest(raw)
        let before = E.wire(.init(version:1,revision:1,key:Data(key.utf8),sourceHash:source.identity,baselineHash:baseline,current:raw))
        let after = E.wire(.init(version:1,revision:2,key:Data(key.utf8),sourceHash:source.identity,baselineHash:baseline,current:updated))
        let pendingBytes = Data("DUO-FIXTURE-COMMAND-1-PENDING\0".utf8)+(try E.digest(before))+(try E.digest(after))
        let ackBytes = Data("DUO-FIXTURE-COMMAND-1-ACK\0".utf8)+(try E.digest(before))+(try E.digest(after))
        if role == "writer" {
            guard args.count == 4 else { fail("writerArgs") }
            try bridge.seed(raw)
            let oldLegacy = try legacy.readCurrent(), oldBackup = try backup.readCurrent(), oldEnvelope = try envelope.readCurrent()
            let oldInode = identity(path,"migration.envelope")
            guard oldLegacy.raw == raw, oldBackup.raw == raw, oldLegacy != oldBackup,
                  oldEnvelope.raw == before, bridge.inspect() == .initial(before) else { fail("seed") }
            guard bridge.commit(.fixedPage(expected:0,target:0)) == .unchanged,
                  bridge.commit(.fixedPage(expected:1,target:2)) == .rejected,
                  bridge.commit(.unsupported(.readerNoteOwner)) == .unsupported,
                  try legacy.readCurrent() == oldLegacy, try backup.readCurrent() == oldBackup,
                  try envelope.readCurrent() == oldEnvelope,
                  case .absent = try pending.presence(), case .absent = try ack.presence(),
                  bridge.inspect() == .initial(before)
            else { fail("noWrite") }
            let outcome = bridge.commit(.fixedPage(expected:0,target:1),omitAckForFixture:mode=="withheld")
            guard outcome == (mode=="settled" ? .acknowledged : .uncertain),
                  try legacy.readCurrent() == oldLegacy, try backup.readCurrent() == oldBackup,
                  try envelope.readCurrent().raw == after,
                  identity(path,"migration.envelope") != oldInode,
                  try pending.readCurrent().raw == pendingBytes,
                  bridge.inspect() == (mode=="settled" ? .settled(after) : .hold)
            else { fail("writeOutcome") }
            if mode == "settled" {
                guard try ack.readCurrent().raw == ackBytes else { fail("ack") }
            } else { guard case .absent = try ack.presence() else { fail("ackWithheld") } }
            let stamp = stamps(path,mode=="settled")
            // Scope one command: neither settled nor uncertain can be reused.
            guard bridge.commit(.fixedPage(expected:1,target:2)) == .hold,
                  stamps(path,mode=="settled") == stamp,
                  try envelope.readCurrent().raw == after else { fail("reuse") }
            print("E02_COMMAND_BRIDGE_WRITER_OK mode=\(mode) pid=\(pid) identity=\(stamp)")
        } else {
            guard role == "reader", args.count == 6, let writer = Int32(args[4]), writer > 0, writer != pid,
                  args[5] == stamps(path,mode=="settled") else { fail("readerIdentity") }
            let legacyImage = try legacy.readCurrent(), backupImage = try backup.readCurrent()
            let envelopeImage = try envelope.readCurrent(), pendingImage = try pending.readCurrent()
            guard legacyImage.raw == raw, backupImage.raw == raw, envelopeImage.raw == after,
                  pendingImage.raw == pendingBytes else { fail("readerExact") }
            let admitted = try E.admit(envelopeImage.raw,legacy:legacyImage.raw,backup:backupImage.raw,key:key)
            guard admitted.header.revision == 2, admitted.header.current == updated, admitted.record.page == 1,
                  admitted.record.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true,
                  admitted.record.notes[1]?.text == "new \"page\":0", admitted.record.bookmarks == [0,2]
            else { fail("readerSemantic") }
            if mode == "settled" {
                let ackImage = try ack.readCurrent()
                guard ackImage.raw == ackBytes, bridge.inspect() == .settled(after),
                      try ack.readCurrent() == ackImage else { fail("settled") }
            } else {
                guard case .absent = try ack.presence(), bridge.inspect() == .hold,
                      case .absent = try ack.presence() else { fail("uncertainty") }
            }
            guard try legacy.readCurrent() == legacyImage, try backup.readCurrent() == backupImage,
                  try envelope.readCurrent() == envelopeImage, try pending.readCurrent() == pendingImage,
                  args[5] == stamps(path,mode=="settled") else { fail("readerNoWrite") }
            print("E02_COMMAND_BRIDGE_READER_OK mode=\(mode) pid=\(pid) state=\(mode=="settled" ? "SETTLED" : "HOLD")")
        }
    }
}
