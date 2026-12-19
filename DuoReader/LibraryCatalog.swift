import Foundation

/// The reading log is private and mutable. Classification uses the edition
/// alone, before the first visit, and never moves a book as the reader reads.
enum LibrarySection: Int, CaseIterable {
    case literature, geography, astronomy, cartography

    var code: String { ["A", "B", "C", "D"][rawValue] }
    var name: String { ["文学", "地理", "天文", "地图"][rawValue] }
    var title: String { ["文学小说", "自然地理", "天文观测", "地图测绘"][rawValue] }

    private var terms: [String] {
        switch self {
        case .literature: return ["小说", "诗歌", "故事", "散文", "信封", "邮戳", "回信", "父亲", "雾港", "值班簿"]
        case .geography: return ["河床", "河湾", "水位", "泥沙", "沙洲", "地貌", "堤岸", "流速", "山脉"]
        case .astronomy: return ["北极星", "星光", "天极", "地球自转", "星轨", "银河", "光年", "暗适应", "恒星"]
        case .cartography: return ["地图", "比例尺", "等高线", "投影", "图例", "测绘", "经线", "经纬度"]
        }
    }

    static func find(_ query: String) -> Self? {
        allCases.first { [$0.code, $0.name, $0.name + "馆", $0.title].contains(query.uppercased()) }
    }

    static func classify(_ text: LibraryText) -> Self? {
        // A repeated caption on a page counts only once. Require independent
        // cues and leave an unresolved tie to the cataloguer.
        var leader: Self?
        var high = 0
        for section in allCases {
            let hits = section.terms.map { term in text.pages.filter { $0.contains(term) }.count }
            guard hits.filter({ $0 > 0 }).count >= 2 else { continue }
            let score = hits.reduce(0, +)
            if score > high {
                high = score
                leader = section
            } else if score == high {
                leader = nil
            }
        }
        return leader
    }

    /// The nearer printed volumes on the three axes use the same sector
    /// boundaries as the playable galleries, including those above and below.
    static func nearest(x: Float, z: Float) -> Self {
        if abs(x) > abs(z) { return x > 0 ? .geography : .cartography }
        return z > 0 ? .astronomy : .literature
    }

    var neighbors: [String] {
        switch self {
        case .literature:
            return ["海边的信", "冬夜短篇", "北方诗选", "旧港故事", "群岛随笔", "旅人的钟", "潮间带", "慢车南下",
                    "渡口灯火", "湖上微光", "往日书简", "风过河岸", "清晨来客", "空屋", "第七封信", "堤岸以东",
                    "无声之城", "散文十二篇", "远行", "最后一班船", "时间的背面", "深巷记", "有雾的早晨", "归来的人"]
        case .geography:
            return ["水文图志", "河谷地貌", "风沙地理", "河流的演化", "海岸考察", "峡谷与岩层", "高原湖泊", "冲积平原",
                    "古河道", "潮汐观测", "黄土高坡", "冰川", "沉积岩", "河口三角洲", "湿地生态", "大地剖面",
                    "季风", "水系调查", "内陆盆地", "大陆漂移", "岩石图谱", "山脉的形成", "地下水", "海陆变迁"]
        case .astronomy:
            return ["观星年历", "星际尘埃", "恒星光谱", "月面考察", "银河巡天", "深空图志", "引力与光", "天体测量",
                    "星云与星团", "宇宙背景", "星系演化", "日冕", "彗星轨道", "南天星图", "双星", "行星大气",
                    "深夜观测", "星座沿革", "射电天文", "光的旅程", "望远镜", "星表", "日月食", "天球坐标"]
        case .cartography:
            return ["大地测量", "地图投影", "经纬与方位", "地形制图", "航海图志", "山地测绘", "测绘史", "水准测量",
                    "地球仪", "图例手册", "海图与航线", "古地图考", "地图集", "空间坐标", "等高线", "城市图志",
                    "遥感地理", "航测笔记", "地图符号", "地貌模型", "比例尺", "影像判读", "海岸测量", "野外定向"]
        }
    }
    static let bindings = allCases.flatMap(\.neighbors)
    func binding(_ seed: Int) -> Int {
        rawValue * neighbors.count + seed % neighbors.count
    }
}

struct ShelfAddress: Equatable {
    let section: LibrarySection
    let ordinal: Int
    var number: String { section.code + String(format: "%02d", ordinal + 1) }
    static func emptySlots(_ section: LibrarySection, firstFloor: Bool, occupied: Set<Int>) -> [Int] {
        (0..<6).map { ShelfAddress(section: section, ordinal: $0 + (firstFloor ? 1 : 0)).slot }
            .filter { !occupied.contains($0) }
    }

    // Fill from the centre, with a free slot on each side of a thick spine.
    var slot: Int { 25 + (ordinal.isMultiple(of: 2) ? -3 : 3) * ((ordinal + 1) / 2) }
}

struct LibraryCatalog {
    private(set) var addresses: [String: ShelfAddress] = [:]
    private(set) var pending: [String] = []

    init(_ items: [(key: String, text: LibraryText)]) {
        var counts: [LibrarySection: Int] = [:]
        for item in items.sorted(by: { $0.key < $1.key }) {
            guard let section = LibrarySection.classify(item.text), counts[section, default: 0] < 17 else {
                pending.append(item.key)
                continue
            }
            let entry = ShelfAddress(section: section, ordinal: counts[section, default: 0])
            addresses[item.key] = entry
            counts[section, default: 0] += 1
        }
    }
}
