import SwiftUI
import CoreLocation

enum Territory: String, CaseIterable {
    case automatic = "自动", mainland = "中国大陆", international = "国际"
}
enum CatalogLanguage: String, CaseIterable {
    case automatic = "跟随系统", chinese = "中文", english = "English", all = "全部语言"
}

enum SourcePolicy {
    static func domestic(_ mode: Territory, country: String?, system: String?) -> Bool {
        switch mode {
        case .mainland: return true
        case .international: return false
        case .automatic: return ["CN", ""].contains((country ?? system ?? "").uppercased())
        }
    }

    static func language(_ setting: CatalogLanguage, preferences: [String], country: String?) -> CatalogLanguage {
        guard setting == .automatic else { return setting }
        for identifier in preferences {
            switch Locale(identifier: identifier).language.languageCode?.identifier {
            case "zh": return .chinese
            case "en": return .english
            default: continue
            }
        }
        return country == "CN" ? .chinese : .all
    }
}

@MainActor
final class RegionLocator: NSObject, ObservableObject, @preconcurrency CLLocationManagerDelegate {
    @Published private(set) var country: String?
    @Published private(set) var checking = false
    private let manager = CLLocationManager()
    private let coder = CLGeocoder()
    private var enabled = false
    private var generation = 0

    override init() {
        super.init()
        manager.desiredAccuracy = kCLLocationAccuracyThreeKilometers
        manager.delegate = self
    }

    func refresh(automatic: Bool, ask: Bool = false) {
        enabled = automatic
        generation += 1
        manager.stopUpdatingLocation()
        coder.cancelGeocode()
        checking = false
        country = nil
        guard automatic else { return }
        switch manager.authorizationStatus {
        case .notDetermined:
            if ask { manager.requestWhenInUseAuthorization() }
        case .authorizedAlways, .authorizedWhenInUse:
            checking = true
            manager.requestLocation()
            let request = generation
            Task {
                try? await Task.sleep(for: .seconds(12))
                if request == generation && checking {
                    generation += 1
                    manager.stopUpdatingLocation()
                    coder.cancelGeocode()
                    checking = false
                }
            }
        default: break
        }
    }

    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        if enabled { refresh(automatic: true) }
    }
    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) { checking = false }
    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard enabled, checking, let fix = locations.last, abs(fix.timestamp.timeIntervalSinceNow) < 600 else { return }
        let request = generation
        Task {
            let code = try? await coder.reverseGeocodeLocation(fix).first?.isoCountryCode
            guard enabled, generation == request else { return }
            country = code
            checking = false
        }
    }
}

struct SourceLibrary: View {
    var closeStore: (() -> Void)? = nil
    private static let americanSelection: [(id: Int, title: String, author: String)] = [
        (11, "Alice’s Adventures in Wonderland", "Lewis Carroll"),
        (84, "Frankenstein", "Mary Shelley"),
        (1342, "Pride and Prejudice", "Jane Austen"),
        (1661, "The Adventures of Sherlock Holmes", "Arthur Conan Doyle"),
        (2701, "Moby Dick", "Herman Melville"),
        (2600, "War and Peace", "Leo Tolstoy")
    ]
    @EnvironmentObject private var store: CollectionStore
    @StateObject private var locator = RegionLocator()
    @AppStorage("collection.region") private var mode = Territory.automatic
    @AppStorage("collection.language") private var preference = CatalogLanguage.automatic
    @Environment(\.scenePhase) private var phase
    private var country: String? { locator.country ?? Locale.autoupdatingCurrent.region?.identifier }
    private var mainland: Bool {
        SourcePolicy.domestic(mode, country: locator.country, system: Locale.autoupdatingCurrent.region?.identifier)
    }
    private var language: CatalogLanguage {
        if mainland && preference == .automatic { return .chinese }
        return SourcePolicy.language(preference, preferences: Locale.preferredLanguages, country: country)
    }

    var body: some View {
        List {
            Section {
                Picker("书源地区", selection: $mode) {
                    ForEach(Territory.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                }.pickerStyle(.segmented).disabled(store.busy)
                if mode == .automatic {
                    Button("使用大致位置判断地区") { locator.refresh(automatic: true, ask: true) }
                        .disabled(locator.checking || store.busy)
                    Text(locator.checking ? "正在判断地区…" :
                            (locator.country == nil ? "按系统地区 · " : "按当前定位 · ") +
                            (mainland ? "中国大陆" : "国际") + "（" + (country ?? "未知") + "）")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Picker("图书语言", selection: $preference) {
                    ForEach(CatalogLanguage.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                }
            } header: { Text("书源设置") } footer: {
                Text("自动模式仅使用已授权的大致位置。无法定位时按系统地区，未知时使用大陆书源。不会保存坐标或探测境外站点。当前书目语言 · " + language.rawValue)
            }
            Section("版权与使用说明") {
                Text("仅导入您有权使用的版本。免费阅览不等于允许复制或传播。原著、译本、注释与插图的权利可能不同，请遵守所在地法律与来源许可。第三方内容及可用性由来源方维护，本应用不授予额外权利，不提供解密或绕过访问限制的服务。")
                    .font(.footnote)
            }
            if let message = store.message { Text(message).foregroundStyle(.cyan).accessibilityIdentifier("source-message") }
            if !locator.checking {
                if language != .english {
                    Section("离线典藏 · 无需联网") {
                        ForEach(OfflineClassic.works, id: \.title) { work in
                            Button { store.install(work) } label: {
                                Label(work.title + " · " + work.author, systemImage: "plus.square.on.square")
                            }.disabled(store.busy).accessibilityIdentifier("classic-" + work.title)
                        }
                        Text("古代诗文原作，自行录入标点，无现代译注。轻点即可入馆。").font(.caption)
                    }
                }
                if mainland {
                    Section("大陆站点 · 官网阅览") {
                        Link("识典古籍", destination: URL(string: "https://www.shidianguji.com/")!)
                        Link("中国国家图书馆", destination: URL(string: "https://www.nlc.cn/")!)
                        Text("部分资源需登录。若官网允许下载，请在「文件」中选择已保存的 EPUB 或 TXT。").font(.caption)
                    }
                } else {
                    Section("免费书源 · 轻点下载") {
                        ForEach(BookSource.catalog.filter { language == .all || $0.language == language }) { source in
                            VStack(alignment: .leading, spacing: 7) {
                                Button { store.download(source) } label: {
                                    Label(source.title, systemImage: "arrow.down.circle")
                                }.buttonStyle(.borderless).disabled(store.busy)
                                Text(source.author + " · " + source.rights).font(.caption)
                                Link(source.site + " ↗", destination: source.page).buttonStyle(.borderless).font(.caption)
                            }
                        }
                    }
                    if country == "US" && language != .chinese {
                        Section("美国 · 英文经典选读") {
                            ForEach(Self.americanSelection, id: \.id) { item in
                                if let url = URL(string: "https://www.gutenberg.org/ebooks/\(item.id)") {
                                    Link(destination: url) {
                                        VStack(alignment: .leading, spacing: 4) {
                                            Text(item.title)
                                            Text(item.author + " · Project Gutenberg").font(.caption)
                                        }
                                    }
                                }
                            }
                            Text("来源页将这些版本列为美国公版。打开详情选择 EPUB，下载后分享到知树阅读。").font(.caption)
                        }
                    }
                    Section("官网选书") {
                        Link("Project Gutenberg · 进入书籍详情页下载", destination: URL(string: "https://www.gutenberg.org/")!)
                    }
                }
            }
        }
        .navigationTitle("免费书源")
        .navigationBarBackButtonHidden()
        .toolbar(.hidden, for: .navigationBar)
        .safeAreaInset(edge: .top, spacing: 0) { CollectionBack(title: "免费书源", close: closeStore) }
        .navigationBarTitleDisplayMode(.inline)
        .onChange(of: mode, initial: true) { locator.refresh(automatic: mode == .automatic) }
        .onChange(of: phase) { if phase == .active { locator.refresh(automatic: mode == .automatic) } }
        .onDisappear { locator.refresh(automatic: false) }
    }
}

struct OfflineClassic {
    let title: String
    let author: String
    let text: String
    static let works = [
        OfflineClassic(title: "陋室铭", author: "刘禹锡", text: """
        山不在高，有仙则名。水不在深，有龙则灵。斯是陋室，惟吾德馨。
        苔痕上阶绿，草色入帘青。谈笑有鸿儒，往来无白丁。
        可以调素琴，阅金经。无丝竹之乱耳，无案牍之劳形。
        南阳诸葛庐，西蜀子云亭。孔子云，何陋之有？
        """),
        OfflineClassic(title: "登鹳雀楼", author: "王之涣", text: "白日依山尽，黄河入海流。\n欲穷千里目，更上一层楼。"),
        OfflineClassic(title: "静夜思", author: "李白", text: "床前明月光，疑是地上霜。\n举头望明月，低头思故乡。")
    ]
}
