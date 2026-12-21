import SwiftUI
import CoreLocation

import StoreKit
import Network

enum CatalogScope: String {
    case local = "本地典藏", mainland = "中国大陆", general = "通用书源", us = "美国"
}
enum CatalogLanguage: String, CaseIterable {
    case automatic = "跟随系统", chinese = "中文", english = "English", all = "全部语言"
}

enum SourcePolicy {
    private static let countries = Set(Locale.Region.isoRegions.map { $0.identifier })
    static func valid(_ value: String?) -> String? {
        guard let code = value?.trimmingCharacters(in: .whitespacesAndNewlines).uppercased(),
              code.utf8.count == 2, !["ZZ","EU","UN","QO","XA","XB"].contains(code),
              countries.contains(code) else { return nil }
        return code
    }

    // StoreKit supplies alpha-3. Never promote a system locale to proof of US rights.
    static func scope(shop: String?, fix: String?, system: String?, online: Bool) -> CatalogScope {
        guard online else { return .local }
        let location = valid(fix)
        let fallback = valid(system)
        let account = shop?.uppercased()
        if location == "CN" || account == "CHN" || (location == nil && fallback == "CN") { return .mainland }
        guard let location else { return .local }
        if location == "US" && account == "USA" { return .us }
        return .general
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
    @Published private(set) var shop: String?
    @Published private(set) var online: Bool?
    @Published private(set) var shopReady = false
    private let manager = CLLocationManager()
    private let coder = CLGeocoder()
    private var enabled = false
    private var generation = 0
    private var requestedAt = Date.distantFuture
    private var session = 0
    private var pathMonitor: NWPathMonitor?
    private var expiry: Task<Void, Never>?
    private var authorized: Bool {
        manager.authorizationStatus == .authorizedWhenInUse || manager.authorizationStatus == .authorizedAlways
    }
    #if targetEnvironment(simulator)
    let testingChanges = ProcessInfo.processInfo.arguments.contains("-sourceChanges")
    @Published private(set) var step = 0
    func advance() {
        guard testingChanges, step < 4 else { return }
        step += 1
        inject()
    }
    private var accountProof: Bool { ProcessInfo.processInfo.arguments.contains("-accountProof") }

    private func injectAccount() {
        applyPath(true, token: session)
        if step == 0 {
            applyStore(nil, token: session)
            finish("US", request: generation)
            precondition(shop == nil && SourcePolicy.scope(shop: shop, fix: country, system: "US", online: true) == .general)
        }
        let code = (1...2).contains(step) ? "CHN" : "USA"
        if step < 2 || step == 3 || !shopReady {
            let previous = generation
            applyStore(code, token: session)
            finish("CN", request: previous)
            precondition(checking && country == nil)
        }
        let active = generation
        applyStore("JPN", token: session - 1)
        precondition(active == generation && shop == code && checking)
        if step.isMultiple(of: 2) {
            finish("US", request: active)
            finish("CN", request: active)
            precondition(country == "US" && !checking)
        }
        ArchiveAudit.record("D06-account-\(step)-\(code)-checking-\(checking)")
        ArchiveAudit.record("D06-transition-\(step)-stale-ignored")
    }

    private func inject() {
        if accountProof { injectAccount(); return }
        shop = "USA"
        shopReady = true
        applyPath(step != 3, token: session)
        let stale = generation
        refresh(automatic: true)
        checking = true
        finish("JP", request: stale)
        precondition(checking && country == nil)
        if step <= 1 {
            finish(step == 0 ? "US" : "CN", request: generation)
        } else { finish(nil, request: generation) }
        finish("US", request: stale)
        applyPath(false, token: session - 1)
        precondition(country == (step == 0 ? "US" : step == 1 ? "CN" : nil))
        precondition(online == (step != 3))
        ArchiveAudit.record("D06-transition-\(step)-stale-ignored")
    }
    #endif

    override init() {
        super.init()
        manager.desiredAccuracy = kCLLocationAccuracyThreeKilometers
        manager.delegate = self
    }

    #if targetEnvironment(simulator)
    private func verifySourceRules() {
        let rows: [(String?,String?,String?,CatalogScope)] = [
            ("USA","CN","US",.mainland), ("CHN","US","US",.mainland),
            ("USA","US","CN",.us), ("JPN","JP","US",.general),
            ("USA","DE","US",.general), ("FRA","US","US",.general),
            (nil,"CN","US",.mainland), (nil,"US","US",.general),
            ("USA",nil,"CN",.mainland), ("USA",nil,"US",.local),
            (nil,nil,nil,.local), (nil,"ZZ","001",.local),
            ("CHN",nil,nil,.mainland), ("USA"," cn ","US",.mainland)
        ]
        for (shop, fix, system, expected) in rows {
            precondition(SourcePolicy.scope(shop: shop, fix: fix, system: system, online: true) == expected)
            precondition(SourcePolicy.scope(shop: shop, fix: fix, system: system, online: false) == .local)
        }
        precondition(SourcePolicy.language(.automatic, preferences: ["ja","en-US"], country: "US") == .english)
        precondition(SourcePolicy.language(.english, preferences: ["zh"], country: "CN") == .english)
        precondition(SourcePolicy.language(.automatic, preferences: ["zh-Hans"], country: "JP") == .chinese)
        precondition(OfflineClassic.works.count == 3 && BookSource.catalog.count == 6)
        ArchiveAudit.record("D06-matrix-14x2-language-3")
    }
    #endif

    private func applyPath(_ available: Bool, token: Int) {
        guard session == token else { return }
        if !available || online == false { refresh(automatic: available) }
        online = available
    }

    private func finish(_ code: String?, request: Int) {
        guard enabled, checking, request == generation else { return }
        generation += 1
        country = SourcePolicy.valid(code)
        checking = false
    }

    func observe() async {
        guard !Task.isCancelled else { return }
        clear()
        let token = session
        #if targetEnvironment(simulator)
        if testingChanges { inject(); return }
        #endif
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-regionProof") {
            verifySourceRules()
            shop = "USA"
            country = "CN"
            online = true
            shopReady = true
            return
        }
        #endif
        shopReady = false
        let monitor = NWPathMonitor()
        pathMonitor = monitor
        monitor.pathUpdateHandler = { [weak self] path in
            let available = path.status == .satisfied
            Task { @MainActor in self?.applyPath(available, token: token) }
        }
        monitor.start(queue: DispatchQueue(label: "reader.source.path"))
        defer { if token == session { clear() } }
        refresh(automatic: true)
        let updates = StoreKit.Storefront.updates
        let current = await StoreKit.Storefront.current
        guard token == session, !Task.isCancelled else { return }
        shop = current?.countryCode
        shopReady = true
        for await value in updates {
            guard token == session, !Task.isCancelled else { return }
            applyStore(value.countryCode, token: token)
        }
    }

    private func applyStore(_ code: String?, token: Int) {
        guard token == session else { return }
        shopReady = false
        refresh(automatic: online != false)
        shop = code
        shopReady = true
    }

    func clear() {
        let previous = session
        let request = generation
        session += 1
        pathMonitor?.cancel()
        pathMonitor = nil
        refresh(automatic: false)
        online = nil
        shop = nil
        shopReady = false
        #if targetEnvironment(simulator)
        if accountProof && step == 4 && previous > 0 {
            applyStore("USA", token: previous)
            finish("US", request: request)
            precondition(shop == nil && !shopReady && country == nil && !checking)
            ArchiveAudit.record("D06-account-closed")
        }
        #endif
    }

    func refresh(automatic: Bool, ask: Bool = false) {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-regionProof") { return }
        #endif
        enabled = automatic
        generation += 1
        expiry?.cancel()
        manager.stopUpdatingLocation()
        coder.cancelGeocode()
        checking = false
        country = nil
        guard automatic else { return }
        #if targetEnvironment(simulator)
        if testingChanges { checking = accountProof; return }
        #endif
        switch manager.authorizationStatus {
        case .notDetermined:
            if ask { manager.requestWhenInUseAuthorization() }
        case .authorizedAlways, .authorizedWhenInUse:
            checking = true
            requestedAt = Date()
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
        #if targetEnvironment(simulator)
        if testingChanges { return }
        #endif
        if enabled { refresh(automatic: true) }
    }
    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        guard enabled, checking else { return }
        finish(nil, request: generation)
        coder.cancelGeocode()
    }
    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard enabled, checking, authorized, let fix = locations.last,
              fix.horizontalAccuracy >= 0, fix.timestamp >= requestedAt,
              abs(fix.timestamp.timeIntervalSinceNow) < 15 else { return }
        let request = generation
        Task {
            guard enabled, checking, authorized, generation == request else { return }
            let code = try? await coder.reverseGeocodeLocation(fix).first?.isoCountryCode
            guard enabled, checking, generation == request else { return }
            finish(authorized ? code : nil, request: request)
            guard country != nil else { return }
            let accepted = generation
            expiry = Task { [weak self] in
                do { try await Task.sleep(for: .seconds(300)) } catch { return }
                guard let self, self.generation == accepted, self.enabled else { return }
                self.refresh(automatic: true)
            }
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
    @Environment(\.locale) private var locale
    @AppStorage("collection.language") private var preference = CatalogLanguage.automatic
    @Environment(\.scenePhase) private var phase
    private var country: String? { locator.country ?? SourcePolicy.valid(locale.region?.identifier) }
    private var fallbackRegion: String? {
        #if targetEnvironment(simulator)
        if locator.testingChanges { return "US" }
        #endif
        return locale.region?.identifier
    }
    private var scope: CatalogScope {
        guard phase == .active, locator.shopReady, !locator.checking else { return .local }
        return SourcePolicy.scope(shop: locator.shop, fix: locator.country, system: fallbackRegion,
                                  online: locator.online == true)
    }
    private var directSources: [BookSource] {
        #if targetEnvironment(simulator)
        if DownloadProof.active {
            return [BookSource(title: "远方的钟声", author: "测试作者", site: "自编样本",
                               page: DownloadProof.url, download: DownloadProof.url, rights: "自编测试 EPUB")]
        }
        #endif
        return BookSource.catalog
    }

    #if targetEnvironment(simulator)
    @State private var proofStage = "ready"
    private func checkTransfer(_ notice: String?) {
        guard DownloadProof.active, let notice else { return }
        let expected: Int
        let stage: String
        switch notice {
        case let text where text.hasPrefix("书源暂不可用"): (stage, expected) = ("http", 1)
        case "连接中断，正在重试一次…": (stage, expected) = ("retry", 2)
        case "已入馆 · 远方的钟声": (stage, expected) = ("added", 3)
        case "《远方的钟声》已在馆中": (stage, expected) = ("duplicate", 4)
        default: return
        }
        let books = store.index.volumes
        precondition(DownloadProof.count() == expected)
        precondition(books.map(\.title) == (expected < 3 ? [] : ["远方的钟声"]) + ["文学1", "文学2"])
        if expected >= 3 {
            let book = books[0]
            precondition(book.source?.download == DownloadProof.url && store.directory.byBook["owned." + book.id] != nil)
            precondition(FileManager.default.fileExists(atPath: store.url(book).path))
            ArchiveAudit.record("D07-id-" + book.id)
        }
        proofStage = stage
        ArchiveAudit.record("D07-\(stage)-\(expected)-books-\(books.count)")
    }
    #endif

    private var language: CatalogLanguage {
        if scope == .mainland && preference == .automatic { return .chinese }
        return SourcePolicy.language(preference, preferences: Locale.preferredLanguages, country: country)
    }

    var body: some View {
        List {
            Section {
                #if targetEnvironment(simulator)
                if locator.testingChanges {
                    if DownloadProof.active {
                        Text(proofStage).accessibilityIdentifier("transfer-" + proofStage)
                    }
                    Button("模拟事件 \(locator.step)") {
                        precondition(store.index.volumes.map(\.title) == (DownloadProof.active ? ["远方的钟声", "文学1", "文学2"] : ["文学1", "文学2"]))
                        locator.advance()
                    }.accessibilityIdentifier("signal-\(locator.step)")
                }
                #endif
                Text("自动书源 · " + scope.rawValue).accessibilityIdentifier("scope-" + scope.rawValue)
                Button("使用大致位置判断地区") { locator.refresh(automatic: true, ask: true) }
                    .disabled(locator.checking || store.busy)
                if locator.online == false {
                    Text("当前离线，已入馆的书可在书架阅读。联网后自动更新，也可重新打开书店重试。").accessibilityIdentifier("source-offline")
                } else if locator.checking || !locator.shopReady {
                    Text("正在核对可用书源…")
                } else if scope == .local {
                    Text("暂时无法确认地区，先显示本地内容。已入馆的书仍可在书架阅读。").accessibilityIdentifier("source-unconfirmed")
                }
                Picker("图书语言", selection: $preference) {
                    ForEach(CatalogLanguage.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                }.pickerStyle(.menu).accessibilityIdentifier("source-language")
            } header: { Text("书源设置") } footer: {
                Text("按 App Store 商店地区、已授权的大致位置和网络状态自动更新。系统地区仅用于限制来源。语言不改变地区，站点实际可用性以访问结果为准。当前书目语言 · " + language.rawValue)
            }
            Section("版权与使用说明") {
                Text("地区筛选不保证站点可达或已获授权。仅导入您有权使用的版本。免费阅览不等于允许复制或传播。原著、译本、注释与插图的权利可能不同，请遵守所在地法律与来源许可。第三方内容及可用性由来源方维护，本应用不授予额外权利，不提供解密或绕过访问限制的服务。")
                    .font(.footnote).accessibilityIdentifier("source-rights")
            }
            if let message = store.message { Text(message).foregroundStyle(.cyan).accessibilityIdentifier("source-message") }
            Group {
                if language != .english || scope == .local {
                    Section("离线典藏 · 无需联网") {
                        ForEach(OfflineClassic.works, id: \.title) { work in
                            Button { store.install(work) } label: {
                                Label(work.title + " · " + work.author, systemImage: "plus.square.on.square")
                            }.disabled(store.busy).accessibilityIdentifier("classic-" + work.title)
                        }
                        Text("古代诗文原作，自行录入标点，无现代译注。轻点即可入馆。").font(.caption)
                    }
                }
                if scope == .mainland {
                    Section("大陆站点 · 官网阅览") {
                        Link("识典古籍", destination: URL(string: "https://www.shidianguji.com/")!).accessibilityIdentifier("source-cn")
                        Link("中国国家图书馆", destination: URL(string: "https://www.nlc.cn/")!)
                        Text("部分资源需登录。若官网允许下载，请在「文件」中选择已保存的 EPUB 或 TXT。").font(.caption)
                    }
                } else if scope == .general || scope == .us {
                    Section("免费书源 · 轻点下载") {
                        ForEach(directSources.filter { language == .all || $0.language == language }) { source in
                            VStack(alignment: .leading, spacing: 7) {
                                Button { store.download(source) } label: {
                                    Label(source.title, systemImage: "arrow.down.circle")
                                }.buttonStyle(.borderless).disabled(store.busy).accessibilityIdentifier("direct-" + source.title)
                                Text(source.author + " · " + source.rights).font(.caption)
                                Link(source.site + " ↗", destination: source.page).buttonStyle(.borderless).font(.caption)
                            }
                        }
                    }
                    if scope == .us && language != .chinese {
                        Section("美国 · 英文经典选读") {
                            ForEach(Self.americanSelection, id: \.id) { item in
                                if let url = URL(string: "https://www.gutenberg.org/ebooks/\(item.id)") {
                                    Link(destination: url) {
                                        VStack(alignment: .leading, spacing: 4) {
                                            Text(item.title)
                                            Text(item.author + (item.id == 2600 ? " · Aylmer Maude 与 Louise Maude 英译" : "") + " · Project Gutenberg").font(.caption)
                                        }
                                    }.accessibilityIdentifier("us-detail-\(item.id)")
                                }
                            }
                            Text("来源页列为美国公版。请先核对当地许可，再打开详情选择 EPUB，下载后分享到知树阅读。").font(.caption)
                        }
                    }
                    Section("官网选书") {
                        Link("Project Gutenberg · 进入书籍详情页下载", destination: URL(string: "https://www.gutenberg.org/")!)
                    }
                }
            }
        }
        #if targetEnvironment(simulator)
        .onChange(of: store.message) { checkTransfer(store.message) }
        #endif
        .navigationTitle("免费书源")
        .navigationBarBackButtonHidden()
        .toolbar(.hidden, for: .navigationBar)
        .safeAreaInset(edge: .top, spacing: 0) { CollectionBack(title: "免费书源", close: closeStore) }
        .navigationBarTitleDisplayMode(.inline)
        .task(id: phase) {
            if phase == .active { await locator.observe() }
            else { locator.clear() }
        }
        .onDisappear {
            ArchiveAudit.record("D06-store-disappeared")
            locator.clear()
        }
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
