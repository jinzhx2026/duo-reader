import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

struct ReaderLayout: Equatable {
    let size: CGSize
    let spread: Bool
    let stacked: Bool
    let fold: CGRect?

    init(size: CGSize, division: CGRect? = nil, active: Bool = false, forceSpread: Bool = false) {
        self.size = size
        let region = active ? division : nil
        fold = region
        stacked = region.map { $0.width > $0.height } ?? false
        // A rotated cover display is wide but still has a short compact edge.
        spread = forceSpread || division != nil || min(size.width, size.height) >= 600
    }

    var pageSize: CGSize {
        if stacked { return CGSize(width: size.width, height: size.height / 2) }
        return CGSize(width: spread ? size.width / 2 : size.width, height: size.height)
    }

    func dragProgress(_ translation: CGSize) -> CGFloat {
        // A reflected tip travels twice the distance of the curl axis. On
        // the cover the second half of that travel happens after release.
        let distance = stacked ? translation.height : translation.width
        return -distance / max(2 * turnLength, 1)
    }

    var turnLength: CGFloat { stacked ? pageSize.height : pageSize.width }
    var crossLength: CGFloat { stacked ? pageSize.width : pageSize.height }

    // The reserved region includes system margins. Use symmetric text insets
    // so a face can move between sides without being re-typeset on landing.
    var foldInset: CGFloat {
        guard let fold else { return 0 }
        let range = stacked ? (fold.minY, fold.maxY) : (fold.minX, fold.maxX)
        return max(turnLength - range.0, range.1 - turnLength, 0)
    }

    var controlsOffset: CGFloat {
        guard let fold, !stacked else { return 0 }
        let right = size.width - fold.maxX
        return right >= fold.minX ? fold.maxX / 2 : (fold.minX - size.width) / 2
    }
}
