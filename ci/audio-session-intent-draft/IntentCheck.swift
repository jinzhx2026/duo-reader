import Foundation

@main
enum IntentCheck {
    static func main() {
        // The first nonzero observation consumes exactly once; zero/NaN and
        // no current playback authorization never consume a ticket.
        var volume = LampVolumeIntent()
        let first = volume.arm()
        precondition(!volume.consume(first, volume: 0, playing: true))
        precondition(!volume.consume(first, volume: .nan, playing: true))
        precondition(!volume.consume(first, volume: 1, playing: false))
        precondition(volume.consume(first, volume: 0.2, playing: true))
        precondition(!volume.consume(first, volume: 0.2, playing: true))
        for _ in 0..<8 {
            let stale = volume.arm()
            volume.cancel()
            let current = volume.arm()
            precondition(current != stale)
            precondition(!volume.consume(stale, volume: 1, playing: true))
            precondition(volume.consume(current, volume: 1, playing: true))
        }
        let canceled = volume.arm()
        volume.cancel()
        precondition(!volume.consume(canceled, volume: 1, playing: true))

        // Both page directions preserved; explicit pause/exit/suspension
        // revokes only resume intent before asynchronous parent delivery.
        for backward in [false, true] {
            var pending: LampPageTransfer? = LampPageTransfer(backward: backward, resume: true)
            pending?.cancelResume()
            precondition(pending?.backward == backward && pending?.resume == false)
            pending?.cancelResume()
            precondition(pending?.resume == false)
            pending = nil
            precondition(pending == nil)
            let normal = LampPageTransfer(backward: backward, resume: true)
            precondition(normal.resume && normal.backward == backward)
        }
        // Initial load, non-active sheet, active visibility, exactly once.
        var imported = ImportStartIntent()
        imported.beginLoad()
        precondition(!imported.consume(visible: true))
        imported.finishLoad()
        precondition(!imported.consume(visible: false))
        precondition(imported.consume(visible: true))
        precondition(!imported.consume(visible: true))
        for _ in 0..<4 {
            imported.beginLoad()
            imported.cancel()
            imported.finishLoad()
            precondition(!imported.consume(visible: true))
            imported.beginLoad()
            imported.finishLoad()
            imported.cancel()
            precondition(!imported.consume(visible: true))
        }
        imported.beginLoad()
        imported.finishLoad()
        precondition(imported.consume(visible: true))
        // The actual paused player's playhead, not isPlaying, determines
        // resume offset; never invent a position for an absent/invalid clip.
        let save = StudioResumePosition.saved
        precondition(save(5, 10, 1, false) == 5)
        precondition(save(0, 10, 8, false) == 0)
        precondition(save(nil, nil, 3, false) == 3)
        precondition(save(.nan, 10, 3, false) == 3)
        precondition(save(11, 10, 3, false) == 3)
        precondition(save(5, 10, 1, true) == 0)
        print("ListeningIntent deterministic assertions passed")
    }
}
