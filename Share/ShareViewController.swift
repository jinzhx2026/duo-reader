import UIKit
import UniformTypeIdentifiers

final class ShareViewController: UIViewController {
    private let status = UILabel()
    private let done = UIButton(type: .system)
    private var accepted = false
    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground
        status.numberOfLines = 0
        status.textAlignment = .center
        status.text = "正在接收图书…"
        done.setTitle("完成", for: .normal)
        done.addTarget(self, action: #selector(finish), for: .touchUpInside)
        done.isEnabled = false
        let stack = UIStackView(arrangedSubviews: [status, done])
        stack.axis = .vertical
        stack.spacing = 20
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor, constant: 24),
            stack.trailingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.trailingAnchor, constant: -24),
            stack.centerYAnchor.constraint(equalTo: view.safeAreaLayoutGuide.centerYAnchor)
        ])
        let items = (extensionContext?.inputItems as? [NSExtensionItem] ?? []).flatMap { $0.attachments ?? [] }
        guard items.count == 1, let provider = items.first, let folder = BookInbox.folder,
              let type = BookInbox.types.first(where: { provider.hasItemConformingToTypeIdentifier($0) })
        else { show(false); return }
        provider.loadFileRepresentation(forTypeIdentifier: type) { [weak self] url, _ in
            let staged = url.flatMap { try? BookInbox.stage($0, into: folder, fallback: type == BookInbox.types[0] ? "epub" : "txt") }
            DispatchQueue.main.async { self?.show(staged != nil) }
        }
    }

    private func show(_ ok: Bool) {
        accepted = ok
        status.text = ok ? "图书已接收。打开知树阅读后自动入馆。" : "无法接收。请将 EPUB 或 TXT 存到「文件」，通过书架导入。"
        done.isEnabled = true
    }
    @objc private func finish() {
        if accepted { extensionContext?.completeRequest(returningItems: nil) }
        else { extensionContext?.cancelRequest(withError: CocoaError(.userCancelled)) }
    }
}
