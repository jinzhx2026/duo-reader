// Appended to the C02 portable session and production LampVoice.
let AVAudioSessionInterruptionTypeKey = "type"
let AVAudioSessionRouteChangeReasonKey = "reason"
extension AVAudioSession {
    enum InterruptionType: UInt { case ended = 0, began = 1 }
    enum RouteChangeReason: UInt { case newDeviceAvailable = 1, oldDeviceUnavailable = 2 }
}

@MainActor private final class Lamp {
    enum Phase { case active, background }
    struct Page { let lines: [String] }
    let voice = LampVoice()
    let playbackProfile = LampProfile()
    let localImport = true
    var settings = false, parallel = false
    var phase = Phase.active
    var heard = false
    var text = Page(lines: ["清晨的钟声响起。"])
    var transfer: (backward: Bool, resume: Bool)?
    var destination: Page?
    var closed = false

    private func adjacent(_ step: Int) -> (Int, Page)? {
        precondition(step == 1 && destination == nil)
        return (1, Page(lines: ["渡船驶离码头。"]))
    }
    private func turn(_ target: Int, _ next: Page) {
        precondition(target == 1)
        destination = next
    }
    /*CHANGE*/
    func deliverPage() {
        text = destination!
        destination = nil
        /*PAGE*/
    }
    func playOrPause() { /*PLAY*/ }
    func next() {
        /*NEXT*/
    }
    func leave() {
        let voice = self.voice
        let close = { self.closed = true }
        /*CLOSE_BODY*/
        precondition(closed)
    }
    func backgroundRoundTrip() {
        phase = .background
        changedPhase()
        phase = .active
        changedPhase()
    }
    func changedPhase() {
        /*PHASE*/
    }
    func settingsReturn() {
        /*SETTINGS*/
        precondition(settings)
        let close = { self.closed = true }
        /*RETURN*/
        settings = false
        precondition(closed)
    }
    func disappear() { /*DISAPPEAR*/ }
    func interrupt(_ kind: AVAudioSession.InterruptionType) {
        let event = Notification(name: .init("interruption"), userInfo: [
            AVAudioSessionInterruptionTypeKey: kind.rawValue, "options": UInt(0)])
        /*INTERRUPT*/
    }
    func route(_ reason: AVAudioSession.RouteChangeReason) {
        let event = Notification(name: .init("route"), userInfo: [AVAudioSessionRouteChangeReasonKey: reason.rawValue])
        /*ROUTE*/
    }
}

@main @MainActor struct C03 {
    #if LIFECYCLE
    enum Scenario: CaseIterable { case uninterrupted, paused, exitOnly, settingsReturn, background, disappeared }
    #else
    enum Scenario: CaseIterable { case uninterrupted, paused, denied, returned, unplugged }
    #endif
    static func main() {
        let session = AVAudioSession.session
        session.level(0.5)
        var failed = false
        for mode in Scenario.allCases {
            Clock.timers.removeAll()
            LampSpeaker.reads = []
            LampSpeaker.sent = []
            let lamp = Lamp()
            let first = lamp.text.lines[0]
            lamp.playOrPause()
            LampSpeaker.flush()
            precondition(lamp.voice.playing && LampSpeaker.sent == [first])
            if mode == .paused { lamp.playOrPause() }
            lamp.next()
            precondition(!lamp.voice.playing && lamp.transfer?.resume == (mode != .paused))
            #if LIFECYCLE
            switch mode {
            case .exitOnly: lamp.leave()
            case .settingsReturn: lamp.settingsReturn()
            case .background: lamp.backgroundRoundTrip()
            case .disappeared: lamp.disappear()
            case .uninterrupted, .paused: break
            }
            let replay = mode == .background
            #else
            switch mode {
            case .uninterrupted: break
            case .unplugged:
                lamp.route(.oldDeviceUnavailable)
                lamp.route(.newDeviceAvailable)
            default:
                lamp.interrupt(.began)
                if mode == .returned { lamp.leave() }
                lamp.interrupt(.ended) // no shouldResume
            }
            let replay = mode == .denied
            #endif
            lamp.deliverPage()
            Clock.drain()
            LampSpeaker.flush()
            let second = lamp.text.lines[0]
            precondition(second == "渡船驶离码头。" && lamp.transfer == nil)
            let resume = mode == .uninterrupted
            let expected = resume ? [first, second] : [first]
            let ok = LampSpeaker.reads == expected && LampSpeaker.sent == expected &&
                     lamp.voice.playing == resume && session.active == resume
            print("C03", mode, "new submissions", LampSpeaker.sent.count - 1, ok ? "PASS" : "FAIL")
            if !ok { failed = true }
            if replay && ok {
                lamp.playOrPause()
                LampSpeaker.flush()
                precondition(lamp.voice.playing && LampSpeaker.sent == [first, second])
                print("C03 explicit play after", mode, "PASS")
            }
            lamp.voice.stop()
        }
        if failed { exit(1) }
    }
}
