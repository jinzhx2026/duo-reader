import Foundation

/// Speech-only expansion. Preserve display text, offsets, dates, decimals,
/// identifiers with leading zeros and standalone numbers.
enum MandarinReading {
    static func spoken(_ original: String) -> String {
        let pattern = "第([1-9][0-9]{0,3})(?=号|章|节|页|卷|回|段|次|名)"
        guard let re = try? NSRegularExpression(pattern: pattern) else { return original }
        let digits = Array("零一二三四五六七八九")
        let units = ["", "十", "百", "千"]
        let spoken = NSMutableString(string: original)
        for hit in re.matches(in: original, range: NSRange(location: 0, length: spoken.length)).reversed() {
            let span = hit.range(at: 1)
            let input = spoken.substring(with: span).compactMap { $0.wholeNumberValue }
            var words = ""
            var gap = false
            for (i, n) in input.enumerated() {
                let power = input.count - i - 1
                if n == 0 { gap = true; continue }
                if gap { words += "零"; gap = false }
                if !(i == 0 && power == 1 && n == 1) { words.append(digits[n]) }
                words += units[power]
            }
            spoken.replaceCharacters(in: span, with: words)
        }
        return spoken as String
    }
}
