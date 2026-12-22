// Only the interval between the file picker returning and the sheet appearing
// is controlled here. The two real button bodies and start/stop methods are spliced in.
struct ImportedBook {
    let paragraphs = ["自编新书的第一段。"]
    let language = "zh-CN"
}

@MainActor private final class FormProbe {
    enum Phase { case active }
    let phase = Phase.active
    let reader = LampVoice()
    lazy var sample = LampVoice(sharing: reader)
    let voice = LampVoice()
    let passage = ["试听上句。", "试听末句。"]
    let profile = LampProfile()
    var pendingStart = false
    var book: ImportedBook?
    func silence() { /*SILENCE*/ }
    func preview() { /*PREVIEW*/ }
    func loaded(_ result: ImportedBook) { /*OPEN*/ }
    private func startWhenVisible/*METHODS*/
    func appear() { startWhenVisible(book!) }
    func tap() { toggle(book!) }
    func done() { close() }
}

@main @MainActor struct Ownership {
    static func main() {
        let media = AVAudioSession.session
        media.level(0.5)
        let book = ImportedBook()
        let form = FormProbe()
        form.silence() // listen-file before picker
        form.preview() // during detached parse
        LampSpeaker.flush()
        LampSpeaker.replies.last!(nil, nil)
        Clock.drain()
        Clock.timers.last!() // sentence gap
        LampSpeaker.flush()
        precondition(LampSpeaker.sent == form.passage && form.sample.playing)
        let lastPreview = LampSpeaker.replies.last!
        form.loaded(book)
        form.appear()
        LampSpeaker.flush()
        precondition(form.voice.playing && LampSpeaker.sent == form.passage + book.paragraphs)
        let exclusive = !form.sample.playing
        form.tap() // explicit pause
        precondition(!media.active && !form.voice.playing)
        form.tap() // explicit play
        LampSpeaker.flush()
        let prior = media.changes
        precondition(media.active && form.voice.playing)
        lastPreview(nil, nil)
        Clock.drain()
        let unaffected = media.active && media.changes == prior && form.voice.playing
        print("C06 handoff exclusive", exclusive, "after old finish active", media.active,
              "reader still playing", form.voice.playing)
        precondition(LampSpeaker.sent == form.passage + book.paragraphs + book.paragraphs)
        LampSpeaker.replies.last!(nil, nil)
        Clock.drain()
        precondition(!form.voice.playing && !media.active && form.voice.pageCompletions == 1)
        form.done()
        print("C06 explicit pause, play, normal completion PASS")

        let clean = FormProbe()
        let count = LampSpeaker.sent.count
        media.level(0)
        clean.silence()
        clean.loaded(book)
        clean.appear()
        Clock.drain()
        precondition(media.active && clean.voice.playing && LampSpeaker.sent.count == count)
        media.level(0.25)
        Clock.drain()
        LampSpeaker.flush()
        precondition(LampSpeaker.sent.count == count + 1 && LampSpeaker.sent.last == book.paragraphs[0])
        clean.done()
        precondition(!media.active && media.outputVolume == 0.25)
        print("C06 clean import, zero wait, lift once and close PASS")
        if !exclusive || !unaffected { exit(1) }
    }
}
