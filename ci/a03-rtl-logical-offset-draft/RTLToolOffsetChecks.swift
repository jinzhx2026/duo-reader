import Foundation

/// Pure geometry regression for the actual SwiftUI layout boundary.
/// This is not a substitute for native accessibility frames.
@main struct RTLToolOffsetChecks {
    static func renderedCenter(_ region: PaperToolRegion, rtl: Bool, old: Bool = false) -> CGFloat {
        let x = old ? region.offset : region.logicalOffset(rightToLeft: rtl)
        // SwiftUI's positive horizontal placement runs toward the left in RTL.
        return region.containerWidth / 2 + (rtl ? -x : x)
    }
    static func check(_ layout: ReaderLayout, _ leading: CGFloat, _ trailing: CGFloat) {
        for rtl in [false,true] {
            let region = layout.paperToolRegion(leading: leading, trailing: trailing, rightToLeft: rtl)
            precondition(renderedCenter(region,rtl:rtl) == (region.minX+region.maxX)/2)
            precondition(region.logicalOffset(rightToLeft:rtl) == (rtl ? -region.offset : region.offset))
            if region.width >= 88 {
                let center=renderedCenter(region,rtl:rtl)
                precondition(center-44 >= region.minX && center+44 <= region.maxX)
            }
            if region.width >= 58 {
                let capacity=max(1,Int((max(44,region.width-24)+3)/47))
                for count in 1...8 {
                    let rows=max(1,(count+capacity-1)/capacity)
                    let cols=max(1,(count+rows-1)/rows)
                    let width=CGFloat(cols*47-3+14)
                    let center=renderedCenter(region,rtl:rtl)
                    precondition(center-width/2 >= region.minX && center+width/2 <= region.maxX)
                }
            }
        }
    }
    static func main() {
        let phone=ReaderLayout(size:CGSize(width:400,height:360))
        let ltr=phone.paperToolRegion(leading:0,trailing:130,rightToLeft:false)
        let rtl=phone.paperToolRegion(leading:0,trailing:130,rightToLeft:true)
        precondition(ltr.minX==0 && ltr.maxX==270 && ltr.offset == -65)
        precondition(rtl.minX==130 && rtl.maxX==400 && rtl.offset == 65)
        // Real run 51987691904: frame x237, width400, margin width88.
        precondition(237+renderedCenter(ltr,rtl:false,old:true)-44 == 328)
        precondition(237+renderedCenter(rtl,rtl:true,old:true)-44 == 328)
        precondition(237+renderedCenter(ltr,rtl:false)-44 == 328)
        precondition(237+renderedCenter(rtl,rtl:true)-44 == 458)
        precondition(458 >= 237+130 && 458+88 <= 237+400)
        for insets in [(CGFloat(0),CGFloat(130)),(130,0),(30,30),(20,100)] {
            check(phone,insets.0,insets.1)
            let fold=ReaderLayout(size:CGSize(width:700,height:360),division:CGRect(x:400,y:0,width:20,height:360),active:true)
            check(fold,insets.0,insets.1)
            check(fold.pages(for:.notes,second:false),insets.0,insets.1)
            check(fold.pages(for:.notes,second:true),insets.0,insets.1)
            let stack=ReaderLayout(size:CGSize(width:700,height:820),division:CGRect(x:0,y:400,width:700,height:20),active:true)
            check(stack,insets.0,insets.1)
        }
        print("A03_RTL_LOGICAL_TOOL_OFFSET_CHECKS_OK")
    }
}
