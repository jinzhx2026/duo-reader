import Foundation

// Actual CollectionIndex.archive, HallRack.layout, RackDirectory and the same
// candidate removalFocus helper called by CollectionStore.change. No UI/store
// root, no parser stub behavior and no persisted real user data.
@main
enum D04RemovalFocusChecks {
    static func main() {
        func item(_ n: Int, _ group: String) -> OwnedVolume {
            OwnedVolume(id: String(format: "%064x", n), title: "示例 \(n)", author: "自编", file: "sample-\(n).txt", source: nil, hints: "示例", group: group, manual: true)
        }
        func fixture(_ groups: [String]) -> CollectionIndex {
            var index = CollectionIndex()
            index.groups += groups.map { StackGroup(id: $0, name: $0, words: []) }
            index.volumes = groups.enumerated().map { item($0.offset+1, $0.element) }
            return index
        }
        func removal(_ index: CollectionIndex, key: String, floor: Int) -> (LibrarySection?, [HallRack], Int) {
            let before = HallRack.layout(index), directory = RackDirectory(before)
            var next = index
            let removed = index.volumes.first { $0.storageKey == key }!
            next.archive([removed.id])
            let after = HallRack.layout(next)
            let newFloor = max(0, min(floor, max(0, after.count-1)/4))
            precondition(RackDirectory(after).byBook[key] == nil)
            return (directory.removalFocus(for: key, previousFloor: floor, currentFloor: newFloor, racks: after), after, newFloor)
        }
        // Sixth physical rack disappears; same second floor persists, B invalid.
        let six = fixture(["one", "two"])
        precondition(HallRack.layout(six).count == 6)
        let b = removal(six,key:six.volumes[1].storageKey,floor:1)
        precondition(b.0 == nil && b.1.count == 5 && b.2 == 1)
        // Fifth rack disappears; clamp to first floor, old A now unrelated.
        let five = fixture(["one"])
        let a = removal(five,key:five.volumes[0].storageKey,floor:1)
        precondition(a.0 == nil && a.1.count == 4 && a.2 == 0)
        // Removed A replaced by group two at the same coordinate: no stale turn.
        let shift = removal(six,key:six.volumes[0].storageKey,floor:1)
        precondition(shift.0 == nil && shift.1[4].groupID == "two")
        // Removing one of two volumes from same surviving rack: valid A remains.
        var live = fixture(["one"]);live.volumes.append(item(2,"one"))
        let keep = removal(live,key:live.volumes[0].storageKey,floor:1)
        precondition(keep.0 == LibrarySection.allCases[0] && keep.1.count == 5 && keep.2 == 1)
        // Old rack was not on the previously visible floor: never focus it.
        let hidden = removal(live,key:live.volumes[0].storageKey,floor:0)
        precondition(hidden.0 == nil && hidden.2 == 0)
        // Base anchor remains even empty; its group and old physical slot persist.
        var base = CollectionIndex();base.volumes = [item(1,"literature")]
        let anchor = removal(base,key:base.volumes[0].storageKey,floor:0)
        precondition(anchor.0 == LibrarySection.allCases[0] && anchor.1.count == 4)
        print("D04_REMOVAL_FOCUS_CHECKS_OK")
    }
}
