import Foundation

@main struct CrossEditionPartnerEligibilityFixture {
    typealias M=KnowledgeMap
    static func main() {
        let mistKey="reader.sample.mist",nightKey="reader.sample.night",term="灯塔"
        let otherA="owned."+String(repeating:"a",count:64),otherB="owned."+String(repeating:"b",count:64)
        var mist=ReadingRecord(),night=ReadingRecord()
        mist.bookmarks=[0,2,3];night.bookmarks=[0,2]
        let a=ReadingSource(key:mistKey,title:"雾港来信",text:.harbor,record:mist)
        let b=ReadingSource(key:nightKey,title:"夜行手记",text:.night,record:night)
        let rowA="灯塔照着远处。河道绕过村庄。",rowA2="灯塔照着石阶。"
        let rowB="灯塔的光掠过海面。",rowB2="灯塔旁边能看到星光。"
        func row(_ key:String,_ p:Int,_ text:String)->M.VerifiedRow {
            M.VerifiedRow(address:PageAddress(book:key,page:p),title:"同名合成书",
                revision:"import-1:"+String(key.dropFirst(6)),fullRow:text,bookmarked:true,note:nil)
        }
        // Actual bundled sources + already-admitted synthetic graph rows.
        // The latter are not actual imported file or identity authority.
        let rows=[row(otherA,0,rowA),row(otherA,2,rowA2),row(otherB,0,rowB),row(otherB,2,rowB2)]
        let all=["\(mistKey)#0","\(mistKey)#2","\(mistKey)#3","\(nightKey)#0","\(nightKey)#2",
                 "\(otherA)#0","\(otherA)#2","\(otherB)#0","\(otherB)#2"]
        let wanted=Set(all)
        let sourceRows=[PageAddress(book:otherA,page:0):rowA,PageAddress(book:otherA,page:2):rowA2,
                        PageAddress(book:otherB,page:0):rowB,PageAddress(book:otherB,page:2):rowB2]
        func exercise(_ samples:[ReadingSource],_ admitted:[M.VerifiedRow]) {
            var map=M(samples:samples,verifiedRows:admitted)
            let ranking=map.index.map(\.name)
            guard let topic=map.index.first(where:{$0.name==term}),topic.crossesBooks,topic.bookCount==4,
                  Set(topic.sources.map(\.id))==wanted else { preconditionFailure("actual source membership") }
            for i in topic.sources.indices {
                let primary=topic.sources[i],address=primary.address
                let expected=Set(topic.sources.filter{$0.address.book != address.book}.map(\.address))
                guard let first=topic.comparisonPartner(to:i) else { preconditionFailure("eligible partner") }
                precondition(topic.sources[first].address.book != address.book && topic.comparison(to:i)==first)
                // Stock StarAtlas 'change-source' increments the index and
                // skips only primary row. It inevitably visits same-book page.
                var old=first,oldWrong=false
                for _ in 0..<topic.sources.count {
                    let next=(old+1)%topic.sources.count
                    old=next==i ? (next+1)%topic.sources.count : next
                    if topic.sources[old].address.book==address.book { oldWrong=true }
                }
                precondition(oldWrong)
                let same=topic.sources.firstIndex{$0.address.book==address.book && $0.address != address}!
                precondition(topic.comparisonPartner(to:i,preferred:same)==nil)
                precondition(topic.nextComparisonPartner(to:i,current:same)==nil)
                precondition(topic.comparisonPartner(to:i,preferred:i)==nil)
                var current=first,actual=Set<PageAddress>()
                for _ in 0..<expected.count {
                    let hit=topic.sources[current],target=hit.address
                    precondition(actual.insert(target).inserted && target.book != address.book)
                    precondition(topic.comparisonPartner(to:i,preferred:current)==current)
                    let literal=hit.quote(for:term)
                    if let original=sourceRows[target] {
                        precondition(hit.verifiedRow?.fullRow.utf8.elementsEqual(original.utf8)==true &&
                                     original.range(of:literal,options:.literal) != nil && literal.contains(term) && hit.book=="同名合成书")
                    } else {
                        let original=target.book==mistKey ? LibraryText.harbor.pages[target.page] : LibraryText.night.pages[target.page]
                        precondition(original.range(of:literal,options:.literal) != nil && literal.contains(term))
                    }
                    current=topic.nextComparisonPartner(to:i,current:current)!
                }
                precondition(actual==expected && current==first)
            }
            precondition(topic.comparisonPartner(to:-1)==nil && topic.nextComparisonPartner(to:topic.sources.count,current:0)==nil)
            let sameTitle=topic.sources.filter{$0.book=="同名合成书"}
            precondition(sameTitle.count==4 && Set(sameTitle.map{$0.address.book}).count==2)
            let keeper=PageAddress(book:otherB,page:2)
            map.focus(on:term)
            precondition(map.topics.first?.name==term)
            precondition(map.links.allSatisfy{ link in
                link.sources.allSatisfy{$0.subjects.contains(map.topics[link.a].name) && $0.subjects.contains(map.topics[link.b].name)}
            })
            map.restoreGlobal(topic:term,address:keeper)
            precondition(map.index.map(\.name)==ranking &&
                map.topics.contains{$0.name==term && $0.sources.contains{$0.address==keeper && $0.quote(for:term)==rowB2}})
            // Duplicate exact address is ambiguous, not a different edition.
            let duplicate=M.Topic(name:term,sources:topic.sources+[topic.sources[0]])
            precondition(duplicate.comparisonPartner(to:0)==nil)
        }
        exercise([a,b],rows)
        exercise([b,a],Array(rows.reversed()))
        let one=M(samples:[a],verifiedRows:[])
        let single=one.index.first{$0.name==term}!
        precondition(!single.crossesBooks && single.sources.count==3)
        for i in single.sources.indices {
            let first=single.comparisonPartner(to:i)!
            let next=single.nextComparisonPartner(to:i,current:first)!
            precondition(first != i && next != i && first != next &&
                single.sources[first].address.book==mistKey && single.sources[next].address.book==mistKey &&
                single.nextComparisonPartner(to:i,current:next)==first)
        }
        let two=M.Topic(name:term,sources:Array(single.sources.prefix(2)))
        precondition(two.comparisonPartner(to:0)==1 && two.nextComparisonPartner(to:0,current:1)==nil)
        let oneOnly=M.Topic(name:term,sources:Array(single.sources.prefix(1)))
        precondition(oneOnly.comparisonPartner(to:0)==nil)
        print("F05_CROSS_EDITION_PARTNER_ELIGIBILITY_ONLY_OK")
    }
}
