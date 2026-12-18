import Foundation

/// A speech-only experiment. Keep reader text, offsets and highlighting unchanged.
enum RoomSpeech {
    static func spoken(_ original: String, language: String) -> String {
        guard language.split(separator: "-").first?.lowercased() == "en" else { return original }
        let pattern = #"\broom[ \t]+(?:number[ \t]+(?:(?:was|is)[ \t]+)?)?([0-9]{3,6})(?![\w/–—-]|[.,:][0-9])"#
        guard let regex = try? NSRegularExpression(pattern: pattern, options: .caseInsensitive) else { return original }
        let words = ["zero","one","two","three","four","five","six","seven","eight","nine"]
        let result = NSMutableString(string: original)
        for match in regex.matches(in: original, range: NSRange(original.startIndex..., in: original)).reversed() {
            let span = match.range(at: 1)
            let value = (original as NSString).substring(with: span)
            let pronunciation = value.utf8.map { words[Int($0)-48] }.joined(separator: " ")
            result.replaceCharacters(in: span, with: pronunciation)
        }
        return result as String
    }

    static func verify() {
        let untouched = "In 2026, $1,301.00. Room 123A, room 1301-1305, room 123.45, room 123,000, bedroom 6127."
        precondition(spoken(untouched, language: "en") == untouched)
        precondition(spoken("Room 6127", language: "fr") == "Room 6127")
        precondition(spoken("📚 Room 012 and room number was 1301.", language: "en-US")
                     == "📚 Room zero one two and room number was one three zero one.")
    }
}
