import Foundation

/// Speech-only expansion. Preserve display text, offsets, dates, decimals,
/// identifiers with leading zeros and standalone numbers.
enum MandarinReading {
    static func spoken(_ original: String) -> String {
        let pattern = "第([1-9][0-9]{0,3})(?=号|章|节|页|卷|回|段|次|名)"
        guard let re = try? NSRegularExpression(pattern: pattern) else { return original }
        let format = NumberFormatter()
        format.locale = Locale(identifier: "zh_Hans_CN")
        format.numberStyle = .spellOut
        let spoken = NSMutableString(string: original)
        for hit in re.matches(in: original, range: NSRange(location: 0, length: spoken.length)).reversed() {
            let span = hit.range(at: 1)
            guard let n = Int(spoken.substring(with: span)),
                  let words = format.string(from: NSNumber(value: n)) else { continue }
            spoken.replaceCharacters(in: span, with: words)
        }
        return spoken as String
    }
}
