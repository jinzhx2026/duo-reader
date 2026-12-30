import Foundation
@main struct ShelfCategoryOneGraphemeChecks {
    static func main() {
        let two:[String?] = ["文","文 · 2",nil,nil]
        let three:[String?] = ["文","文 · 2","文 · 3",nil]
        let ordinary:[String?] = ["文","文学","天文",nil]
        precondition(String(two[0]!.prefix(2)).utf8.elementsEqual("文".utf8))
        precondition(String(two[1]!.prefix(2)).utf8.elementsEqual("文 ".utf8))
        precondition(!ShelfCategoryBadge.needsCode(labels:two,index:0))
        precondition(!ShelfCategoryBadge.needsCode(labels:two,index:1))
        precondition(!ShelfCategoryBadge.needsCode(labels:three,index:0))
        precondition(ShelfCategoryBadge.needsCode(labels:three,index:1))
        precondition(ShelfCategoryBadge.needsCode(labels:three,index:2))
        precondition(!ShelfCategoryBadge.needsCode(labels:ordinary,index:0))
        print("SHELF_CATEGORY_ONE_GRAPHEME_PRIOR_SCOPE_ONLY_OK")
    }
}
