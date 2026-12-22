// Supplied file-picker results only. No system picker or filesystem access.
struct ImportedBook: Sendable {
    enum Failure: Error { case tooLarge, empty, invalid }
    let paragraphs: [String]
    let language = "zh-CN"
}
actor Parser {
    private var reply: CheckedContinuation<ImportedBook, Error>?
    func open(_ url: URL) async throws -> ImportedBook {
        try await withCheckedThrowingContinuation { reply = $0 }
    }
    func waitUntilParsing() async { while reply == nil { await Task.yield() } }
    func finish(_ result: Result<ImportedBook, Error>) {
        reply!.resume(with: result)
        reply = nil
    }
}

/*LIFETIME*/
@MainActor private final class Desk {
    /*OWNER*/
    let parser = Parser()
    let voice = LampVoice()
    let profile = LampProfile()
    enum Phase { case active, background }
    var phase = Phase.active
    var task: Task<Void, Never>?
    var pendingStart = false
    var book: ImportedBook?
    var error = ""
    var loading = false
    var dismissed = false
    func silence() {} // no preview in this scenario
    let parent = LampVoice()
    var exits = [String]()
    var revokedAtDismiss = false
    func dismiss() {
        revokedAtDismiss = importLifetime.ended
        dismissed = true
        exits.append("dismiss")
    }
    func returnToBook() {
        let voice = parent
        func close() {
            precondition(!voice.playing)
            exits.append("return")
        }
        /*PARENT*/
    }
    func leave() { /*RETURN*/ }
    func done() { /*DONE*/ }
    func picker(_ result: Result<URL, Error>) { /*PICK*/ }
    func choose() async {
        precondition(!loading && book == nil)
        picker(.success(URL(fileURLWithPath: "/synthetic.epub")))
        await parser.waitUntilParsing()
        precondition(loading)
    }
    func finish(_ result: Result<ImportedBook, Error>) async {
        await parser.finish(result)
        await task!.value
    }
    func appear() { startWhenVisible(book!) }
    func play() { toggle(book!) }
    func exitBook() { close() }
    /*METHODS*/
}

@main @MainActor struct ExitProbe {
    static func main() async {
        AVAudioSession.session.level(0.5)
        let old = ImportedBook(paragraphs: ["旧书开头。"])
        let new = ImportedBook(paragraphs: ["新书第一句。"])
        var failed = false
        for returning in [false, true] {
            for outcome: Result<ImportedBook, Error> in [.success(old), .failure(ImportedBook.Failure.empty),
                    .failure(ImportedBook.Failure.tooLarge), .failure(ImportedBook.Failure.invalid)] {
                let desk = Desk()
                await desk.choose()
                desk.parent.move(to: 2)
                if returning { desk.leave() } else { desk.done() }
                precondition(desk.exits == (returning ? ["dismiss", "return"] : ["dismiss"]))
                precondition(desk.dismissed && desk.book == nil && !desk.pendingStart)
                let reopened = Desk()
                // Allow the old callback to finish on retained state. Never send
                // onAppear to the dismissed owner's hypothetical book sheet.
                await desk.finish(outcome)
                precondition(desk.parent.index == 2) // controlled anchor, not an on-screen assertion
                let clean = desk.revokedAtDismiss && desk.book == nil && !desk.pendingStart && desk.error.isEmpty
                print("C06", returning ? "listen-return" : "lamp-done", "exited desk book", desk.book != nil, "pending", desk.pendingStart,
                      "error", !desk.error.isEmpty, clean ? "PASS" : "FAIL")
                if !clean { failed = true }
                precondition(reopened.book == nil && !reopened.pendingStart && reopened.error.isEmpty)
                precondition(LampSpeaker.reads.isEmpty && !desk.voice.playing && !reopened.voice.playing)
            }
        }
        print("C06 fresh desk isolation, no inferred playback PASS")
        let desk = Desk()
        desk.picker(.failure(CancellationError()))
        precondition(desk.task == nil && !desk.pendingStart && desk.book == nil)
        for reason in [ImportedBook.Failure.empty, .tooLarge, .invalid] {
            await desk.choose()
            precondition(desk.error.isEmpty)
            await desk.finish(.failure(reason))
            precondition(!desk.error.isEmpty && !desk.loading && desk.book == nil && !desk.pendingStart)
        }
        await desk.choose()
        desk.phase = .background
        await desk.finish(.success(new))
        precondition(desk.book?.paragraphs == new.paragraphs && !desk.loading && desk.error.isEmpty)
        desk.appear()
        precondition(desk.pendingStart && LampSpeaker.reads.isEmpty)
        desk.phase = .active
        desk.appear()
        desk.appear()
        LampSpeaker.flush()
        precondition(!desk.pendingStart && LampSpeaker.sent == new.paragraphs)
        desk.play()
        precondition(!desk.voice.playing)
        desk.play()
        LampSpeaker.flush()
        precondition(LampSpeaker.sent == new.paragraphs + new.paragraphs)
        desk.exitBook()
        precondition(!desk.voice.playing && desk.book == nil && !desk.pendingStart)
        print("C06 picker cancel, failures, retry, background/active, manual replay PASS")
        if failed { exit(1) }
    }
}
