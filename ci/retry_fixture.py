"""Temporary controls for the isolated F03 retry simulator build only."""
from pathlib import Path

def inject(name, needle, replacement):
    path = Path("DuoReader", name + ".swift")
    value = path.read_text()
    assert value.count(needle) == 1, needle
    path.write_text(value.replace(needle, replacement))

inject("CollectionStore", "        guard change({ $0.volumes.append(volume) })", '''
        if ProcessInfo.processInfo.arguments.contains("-retryUI") {
            try Data().write(to: root.appendingPathComponent("hold"))
            guard change({ $0.volumes.append(volume) }) else { preconditionFailure("install") }
            return
        }
        guard change({ $0.volumes.append(volume) })''')

inject("CollectionPassages", "                    // CollectionStore cancels", '''
                    let hold = root.appendingPathComponent("hold")
                    if ProcessInfo.processInfo.arguments.contains("-retryUI"), fm.fileExists(atPath: hold.path) {
                        let until = Date().addingTimeInterval(360)
                        while fm.fileExists(atPath: hold.path) {
                            try Task.checkCancellation()
                            guard Date() < until else { throw PassageIndex.Failure.invalidInput }
                            Thread.sleep(forTimeInterval: 0.1)
                        }
                    }
                    // CollectionStore cancels''')

inject("PassageSearchView", "            List {", '''
            if ProcessInfo.processInfo.arguments.contains("-retryUI"),
               ProcessInfo.processInfo.arguments.contains("-passageUI"),
               let book = store.index.volumes.first {
                let file = store.url(book)
                let dir = file.deletingLastPathComponent()
                let parked = dir.appendingPathComponent("parked")
                HStack {
                    Button("Release") {
                        try! FileManager.default.removeItem(at: dir.appendingPathComponent("hold"))
                    }.accessibilityIdentifier("probe-release")
                    Button("Park") {
                        try! FileManager.default.moveItem(at: file, to: parked)
                    }.accessibilityIdentifier("probe-park")
                    Button("Restore") {
                        try! FileManager.default.moveItem(at: parked, to: file)
                    }.accessibilityIdentifier("probe-restore")
                }.buttonStyle(.bordered)
            }
            List {''')
