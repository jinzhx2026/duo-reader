import Foundation

@main struct Tests {
    static func main() {
        let a = Date(timeIntervalSince1970: 100)
        let b = Date(timeIntervalSince1970: 101)
        let halfway = a.addingTimeInterval(0.79)
        let course = ArchiveCourse(yaw: -0.4, pitch: 0.1, roll: 0.2, zoom: 0.1, approach: 0, inspection: 0.1)
        for section in LibrarySection.allCases {
            let final = course.browsing(section, fraction: 1)
            let first = CategoryTurnMotion.fraction(at: a, started: a, duration: 1.58, reduced: false)
            precondition(first == 0)
            let old = CategoryTurnMotion.fraction(at: halfway, started: a, duration: 1.58, reduced: false)
            precondition(abs(old - 0.5) < 0.0001)
            precondition(course.browsing(section, fraction: old) != final)
            precondition(CategoryTurnMotion.fraction(at: a, started: a, duration: 1.58, reduced: true) == 1)
            precondition(course.browsing(section, fraction: CategoryTurnMotion.fraction(at: halfway, started: a, duration: 1.58, reduced: true)) == final)
            precondition(CategoryTurnMotion.matches(a, target: section, active: a, selection: section))
            precondition(!CategoryTurnMotion.matches(a, target: section, active: nil, selection: section))
            precondition(!CategoryTurnMotion.matches(a, target: section, active: b, selection: section))
            precondition(!CategoryTurnMotion.matches(a, target: section, active: a, selection: nil))
            for other in LibrarySection.allCases where other != section {
                precondition(!CategoryTurnMotion.matches(a, target: section, active: a, selection: other))
                precondition(!CategoryTurnMotion.matches(a, target: section, active: b, selection: other))
                precondition(CategoryTurnMotion.matches(b, target: other, active: b, selection: other))
            }
        }
        print("D03_LIVE_REDUCTION_FOUNDATION_HOST_OK")
    }
}
