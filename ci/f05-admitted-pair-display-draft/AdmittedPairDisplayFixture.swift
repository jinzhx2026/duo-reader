import Foundation
// Test-only projection; exact StarAtlas snippets inserted by pin-bound generator.
@main struct AdmittedPairDisplayFixture {
    typealias M = KnowledgeMap
    enum Tab { case sky, excerpts, notes }
    struct State {
        var graph: M
        var tab: Tab = .sky
        var selection: Int
        var offset: Int
        var partnerIndex: Int?
        var trail = [1]
        // PAIR
        var pair: (topic: M.Topic, first: Int, other: Int)? { admittedPair }
        var backVisible: Bool {
            // HEADER
            return false
        }
        mutating func directTopic(_ i: Int) {
            // TOPIC
        }
        mutating func previous() {
            let count=graph.topics[selection].sources.count
            let i=min(offset,count-1)
            // PREVIOUS
        }
        mutating func next() {
            let count=graph.topics[selection].sources.count
            let i=min(offset,count-1)
            // NEXT
        }
    }
    static func main() {
        let mistKey="reader.sample.mist",nightKey="reader.sample.night",term="灯塔"
        var mist=ReadingRecord(),night=ReadingRecord()
        mist.bookmarks=[0,2,3];night.bookmarks=[0,2]
        let a=ReadingSource(key:mistKey,title:"雾港来信",text:.harbor,record:mist)
        let b=ReadingSource(key:nightKey,title:"夜行手记",text:.night,record:night)
        func exercise(_ sources:[ReadingSource]) {
            var graph=M(samples:sources,verifiedRows:[])
            graph.focus(on:term)
            precondition(graph.topics.first?.name==term)
            let topic=graph.topics[0]
            precondition(topic.crossesBooks && topic.sources.count==5)
            let primary=topic.sources.firstIndex{$0.address.book==mistKey}!
            let same=topic.sources.firstIndex{$0.address.book==mistKey && $0.address != topic.sources[primary].address}!
            let foreign=topic.sources.firstIndex{$0.address.book==nightKey}!
            let valid=topic.comparisonPartner(to:primary)!
            let focus=topic.sources[primary].address
            let ranking=graph.index.map(\.name)
            var state=State(graph:graph,selection:0,offset:primary,partnerIndex:same)
            precondition(state.partnerIndex != nil && state.pair==nil && state.backVisible)
            precondition(topic.comparisonPartner(to:foreign,preferred:same)==same)
            for _ in 0..<topic.sources.count {
                if state.offset==foreign { break }
                state.next()
                precondition(state.partnerIndex==nil && state.pair==nil && state.backVisible)
            }
            precondition(state.offset==foreign && state.graph.index.map(\.name)==ranking)
            state.offset=primary;state.partnerIndex=same
            state.previous()
            precondition(state.partnerIndex==nil && state.pair==nil && state.backVisible)
            state.offset=primary;state.partnerIndex=same
            state.directTopic(0)
            precondition(state.offset==0 && state.partnerIndex==nil && state.pair==nil && state.backVisible)
            state.offset=primary;state.partnerIndex=valid
            let pair=state.pair!
            precondition(pair.topic.sources[pair.first].address==focus && pair.other==valid && !state.backVisible)
            state.partnerIndex=nil
            precondition(state.pair==nil && state.backVisible)
            state.partnerIndex=valid;state.offset = -1
            precondition(state.pair==nil && state.backVisible)
            state.offset=topic.sources.count
            precondition(state.pair==nil && state.backVisible)
            state.offset=primary;state.selection = -1
            precondition(state.pair==nil && state.backVisible)
            state.selection=0;state.partnerIndex=primary
            precondition(state.pair==nil && state.backVisible)
            state.partnerIndex=valid;state.tab = .notes
            precondition(state.pair==nil && !state.backVisible)
            state.tab = .sky;state.partnerIndex=same;state.trail=[]
            precondition(state.pair==nil && !state.backVisible)
            var scoped=M(samples:[a],verifiedRows:[]);scoped.focus(on:term)
            let one=scoped.topics[0]
            let singlePartner=one.comparisonPartner(to:0)!
            let singleState=State(graph:scoped,selection:0,offset:0,partnerIndex:singlePartner)
            precondition(!one.crossesBooks && singleState.pair?.other==singlePartner && !singleState.backVisible)
            let original=state.graph.index.map(\.name)
            state.graph.restoreGlobal(topic:term,address:focus)
            precondition(state.graph.index.map(\.name)==original && state.graph.topics.contains{$0.name==term && $0.sources.contains{$0.address==focus}})
        }
        exercise([a,b]);exercise([b,a])
        print("F05_ADMITTED_PAIR_DISPLAY_STATE_ONLY_OK")
    }
}
