import Foundation

@main struct ChapterSuggestionsTests {
    static func need(_ ok: @autoclosure () -> Bool, _ label: String) {
        if !ok() { fatalError(label) }
    }
    static func main() {
        let id = ChapterSuggestions.Identity(edition:"synthetic",chapter:"one",revision:"v1")
        let text = "地图起点。潮水到桥。灯塔亮了。地图起点。风过木桩。岸边有船。邮戳已盖。未完成"
        let full = IndexSet(integersIn:0..<text.utf16.count)
        let rows = ChapterSuggestions.entries(identity:id,text:text,shown:full,subjects:["灯塔","地图"])
        need(rows.count == 5,"cap")
        need(rows.map(\.quote).prefix(2).elementsEqual(["地图起点。","灯塔亮了。"]),"stable ranking")
        need(rows.filter{$0.quote=="地图起点。"}.count==1,"dedup exact bytes")
        need(!rows.contains{$0.quote.contains("未完成")},"omit fragment")
        let exact=ChapterSuggestions.entries(identity:id,text:text,shown:full,subjects:["灯塔","地图"])
        need(rows==exact,"determinism")
        need(rows.allSatisfy{$0.isCurrent(in:text,identity:id,shown:full)},"exact source/visit")

        let emoji="甲🌊乙。\n无句尾\n  “丙？！” 末尾"
        var visited=IndexSet(integersIn:0..<emoji.utf16.count)
        visited.remove(2) // one UTF-16 unit inside the emoji
        let limited=ChapterSuggestions.entries(identity:id,text:emoji,shown:visited,subjects:[])
        need(limited.map(\.quote)==["“丙？！”"],"partial UTF16 and newline rejection")
        let first=rows[0]
        let stale=ChapterSuggestions.Identity(edition:"synthetic",chapter:"one",revision:"v2")
        need(!first.isCurrent(in:text,identity:stale,shown:full),"revision")
        need(!first.isCurrent(in:"地形起点。"+String(text.dropFirst(5)),identity:id,shown:full),"same length edit")
        need(!first.isCurrent(in:text,identity:id,shown:IndexSet()),"unvisited")
        let invalid=ChapterSuggestions.Identity(edition:"",chapter:"one",revision:"v1")
        need(ChapterSuggestions.entries(identity:invalid,text:text,shown:full,subjects:[]).isEmpty,"missing identity")

        var session=ChapterSuggestions.Session()
        let final=NSRange(location:text.utf16.count-3,length:3)
        session.offer(.chapterEnd,identity:id,text:text,shown:full,subjects:[])
        need(session.visible.isEmpty,"actual last range required")
        session.offer(.chapterEnd,identity:id,text:text,shown:full,subjects:[],finalRange:NSRange(location:0,length:1))
        need(session.visible.isEmpty,"not actual last")
        session.offer(.chapterEnd,identity:id,text:text,shown:full,subjects:[],finalRange:final)
        need(!session.visible.isEmpty,"first end offer")
        session.ignore()
        session.offer(.chapterEnd,identity:id,text:text,shown:full,subjects:[],finalRange:final)
        need(session.visible.isEmpty,"ignore suppresses auto")
        session.offer(.explicitRequest,identity:id,text:text,shown:full,subjects:[])
        need(!session.visible.isEmpty,"explicit regeneration")
        session.refresh(identity:id,text:text,shown:IndexSet())
        need(session.visible.isEmpty,"revoke visit evidence")
        session.offer(.explicitRequest,identity:id,text:text,shown:full,subjects:[])
        session.refresh(identity:stale,text:text,shown:full)
        need(session.visible.isEmpty,"invalidate revision")
        session.offer(.chapterEnd,identity:stale,text:text,shown:full,subjects:[],finalRange:final)
        need(!session.visible.isEmpty,"new revision end")
        session.dismiss()
        need(session.visible.isEmpty && full.count==text.utf16.count,"read only dismissal")
        print("CHAPTER SUGGESTIONS LOCAL PASS")
    }
}
