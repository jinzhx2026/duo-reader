import SwiftUI
import UIKit

struct PageCurlView: UIViewControllerRepresentable {
    let book: Book
    var fontSize: CGFloat = 17
    var paper: Int = 0
    var onClose: () -> Void
    func makeCoordinator() -> Coordinator { Coordinator(book: book, fontSize: fontSize, paper: paper) }
    func makeUIViewController(context: Context) -> UIPageViewController {
        let vc = UIPageViewController(transitionStyle: .pageCurl, navigationOrientation: .horizontal,
                                      options: [.spineLocation: (UIScreen.main.bounds.width > 600 ? UIPageViewController.SpineLocation.mid : UIPageViewController.SpineLocation.max).rawValue])
        vc.isDoubleSided = true
        vc.dataSource = context.coordinator
        vc.delegate = context.coordinator
        let first = context.coordinator.page(at: 0)
        let second = context.coordinator.page(at: 1)
        vc.setViewControllers(UIScreen.main.bounds.width > 600 ? [first, second] : [first], direction: .forward, animated: false)
        vc.view.backgroundColor = UIColor(red:0.985,green:0.98,blue:0.965,alpha:1)
        return vc
    }
    func updateUIViewController(_ vc: UIPageViewController, context: Context) {}
    final class Coordinator: NSObject, UIPageViewControllerDataSource, UIPageViewControllerDelegate {
        let book: Book; let fontSize: CGFloat; let paper: Int
        init(book: Book, fontSize: CGFloat, paper: Int) { self.book=book; self.fontSize=fontSize; self.paper=paper }
        func page(at index: Int) -> UIViewController {
            let vc = UIViewController()
            vc.view.backgroundColor = UIColor(red:0.985,green:0.98,blue:0.965,alpha:1)
            let label = UILabel()
            label.numberOfLines = 0
            label.font = UIFont(name: "STSongti-SC-Regular", size: fontSize) ?? .systemFont(ofSize: 19)
            label.textColor = UIColor(red:0.13,green:0.12,blue:0.11,alpha:1)
            let safe = min(max(index,0), book.pages.count-1)
            label.text = "《\(book.title)》 · \(book.author)\n\n\(book.pages[safe])\n\n\(safe+1) / \(book.pages.count)"
            label.translatesAutoresizingMaskIntoConstraints = false
            vc.view.addSubview(label)
            NSLayoutConstraint.activate([
                label.leadingAnchor.constraint(equalTo: vc.view.leadingAnchor, constant: 32),
                label.trailingAnchor.constraint(equalTo: vc.view.trailingAnchor, constant: -32),
                label.topAnchor.constraint(equalTo: vc.view.topAnchor, constant: 56),
                label.bottomAnchor.constraint(lessThanOrEqualTo: vc.view.bottomAnchor, constant: -32)
            ])
            vc.view.tag = index
            return vc
        }
        func pageViewController(_ pvc: UIPageViewController, viewControllerBefore vc: UIViewController) -> UIViewController? {
            vc.view.tag > 0 ? page(at: vc.view.tag - 1) : nil
        }
        func pageViewController(_ pvc: UIPageViewController, viewControllerAfter vc: UIViewController) -> UIViewController? {
            vc.view.tag < book.pages.count - 1 ? page(at: vc.view.tag + 1) : nil
        }
    }
}
