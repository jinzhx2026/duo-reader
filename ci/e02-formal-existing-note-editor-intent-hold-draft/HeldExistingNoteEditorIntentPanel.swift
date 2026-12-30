#if DUO_REVIEW_EXISTING_NOTE_INTENT_EDITOR
#if !DUO_EXISTING_NOTE_EDITOR_TYPECHECK_ONLY
#error("Held existing-note editor review only")
#endif
import SwiftUI

// Actual issuer and lifetime coordinator intentionally NOT supplied. The real
// root must allocate/retain one exact session only after authoritative admission;
// no construction by the view and no read/close authority by conformance.
@MainActor final class HeldExistingNotePresentation:ObservableObject,Identifiable {
    let id:UUID
    let opened:ExistingNoteEditorIntent.Opened
    let explicitlySelectableSpans:[ExistingNoteEditorIntent.Span]
    @Published var text:String
    @Published var important:Bool
    @Published var choice:ExistingNoteEditorIntent.QuoteChoice = .retainOpened
    @Published var status:String?
    init(id:UUID,opened:ExistingNoteEditorIntent.Opened,explicitlySelectableSpans:[ExistingNoteEditorIntent.Span]) {
        self.id=id;self.opened=opened;self.explicitlySelectableSpans=explicitlySelectableSpans
        text=opened.openedNote.text;important=opened.openedNote.important
    }
}

@MainActor protocol HeldExistingNoteEditorRootPort:AnyObject {
    // Lookup only, never issue/reacquire in view/body/task.
    func alreadyIssued(key:String,page:Int,witness:ReadingAnnotation)->HeldExistingNotePresentation?
    func retainedPresentation(id:UUID)->HeldExistingNotePresentation?
    func current(presentationID:UUID)->ExistingNoteEditorIntent.Current?
    // Must atomically revalidate current exact owner/presentation/source and
    // current retained session text/importance/choice as a typed no-op before
    // identity-qualified root close; no write, no generic dismiss.
    func settleNoChangeAndClose(presentationID:UUID,opened:ExistingNoteEditorIntent.Opened)->Bool
    // Permanently retire this exact mount's write/close rights; retain its
    // draft for explicit recovery/discard. Not a write/close receipt.
    func retirePresentation(id:UUID)
}
private struct HeldExistingNoteEditorRootPortKey:EnvironmentKey {
    static let defaultValue:(any HeldExistingNoteEditorRootPort)?=nil
}
extension EnvironmentValues {
    var heldExistingNoteEditorRootPort:(any HeldExistingNoteEditorRootPort)? {
        get { self[HeldExistingNoteEditorRootPortKey.self] }
        set { self[HeldExistingNoteEditorRootPortKey.self]=newValue }
    }
}

@MainActor struct HeldExistingNoteEditorPanel:View {
    let key:String
    let page:Int
    let witness:ReadingAnnotation?
    @Environment(\.heldExistingNoteEditorRootPort) private var root
    // Keep only the originally mounted identity, not a new session or proof.
    @State private var mountedID:UUID?
    @State private var attempted=false
    @State private var retired=false

    private func matches(_ s:HeldExistingNotePresentation)->Bool {
        guard let witness else { return false }
        return s.opened.bookKey.utf8.elementsEqual(key.utf8) && s.opened.page==page &&
            ExistingNoteEditorIntent.noteExact(s.opened.openedNote,witness)
    }
    var body:some View {
        Group {
            if !retired,let root,let id=mountedID,let session=root.retainedPresentation(id:id),
               session.id==id,matches(session) {
                HeldExistingNoteDraft(session:session,root:root).id(id)
            } else {
                Text("笔记来源暂待核验").accessibilityIdentifier("held-note-unavailable")
            }
        }
        .task {
            guard !attempted,!retired else { return }
            attempted=true
            guard let root,let witness,let issued=root.alreadyIssued(key:key,page:page,witness:witness),
                  matches(issued),
                  let live=root.current(presentationID:issued.id),
                  case .success(.unchanged)=ExistingNoteEditorIntent.propose(issued.opened,live:live,choice:.retainOpened,
                    text:issued.opened.openedNote.text,important:issued.opened.openedNote.important)
            else { return }
            mountedID=issued.id
        }
        .onDisappear {
            guard !retired else { return }
            retired=true
            if let root,let id=mountedID { root.retirePresentation(id:id) }
        }
    }
}

@MainActor private struct HeldExistingNoteDraft:View {
    @ObservedObject var session:HeldExistingNotePresentation
    let root:any HeldExistingNoteEditorRootPort
    typealias E=ExistingNoteEditorIntent

    private func live()->E.Current? {
        guard root.retainedPresentation(id:session.id) === session,
              let current=root.current(presentationID:session.id),
              case .success(.unchanged)=E.propose(session.opened,live:current,choice:.retainOpened,
                   text:session.opened.openedNote.text,important:session.opened.openedNote.important)
        else { return nil }
        return current
    }
    private func quote(_ choice:E.QuoteChoice,live:E.Current)->String? {
        switch E.propose(session.opened,live:live,choice:choice,text:session.opened.openedNote.text,
                         important:session.opened.openedNote.important) {
        case .success(.unchanged):return session.opened.exactQuote
        case .success(.explicitQuote(_,let replacement,_)):return replacement.quote
        default:return nil
        }
    }
    private func choose(_ choice:E.QuoteChoice) {
        guard let current=live(),quote(choice,live:current) != nil else {
            session.status="原文选择已失效，草稿保留";return
        }
        session.choice=choice;session.status=nil
    }
    private func submit() {
        guard let current=live() else { session.status="来源已失效，草稿保留";return }
        switch E.propose(session.opened,live:current,choice:session.choice,text:session.text,important:session.important) {
        case .success(.unchanged):
            if !root.settleNoChangeAndClose(presentationID:session.id,opened:session.opened) {
                session.status="尚未确认关闭，草稿保留"
            }
        case .success(.personalOnly),.success(.explicitQuote):
            // Never call stock annotate/save, optimistic local graph mutation,
            // a generic close callback, or infer commit from a proposal.
            session.status="待正式保存服务核验，草稿保留"
        case .failure:
            session.status="笔记暂未保存，草稿保留"
        }
    }
    var body:some View {
        NavigationStack {
            Group {
                if let current=live(),let display=quote(session.choice,live:current) {
                    ScrollView {
                        VStack(alignment:.leading,spacing:16) {
                            Text(display).font(.system(.body,design:.serif))
                                .accessibilityIdentifier("held-note-exact-source")
                            if session.explicitlySelectableSpans.count<=64 {
                                Menu {
                                    Button("保留原有引文") { choose(.retainOpened) }
                                    ForEach(Array(session.explicitlySelectableSpans.enumerated()),id:\.offset) { entry in
                                        if let candidate=quote(.explicitSourceSpan(entry.element),live:current) {
                                            Button(candidate) { choose(.explicitSourceSpan(entry.element)) }
                                        }
                                    }
                                } label: { Label("明确选择原文范围",systemImage:"text.quote") }
                            }
                            TextEditor(text:$session.text).frame(minHeight:155).accessibilityIdentifier("note-text")
                            Toggle("标为重点",isOn:$session.important).accessibilityIdentifier("note-priority")
                            if let status=session.status { Text(status) }
                        }.padding()
                    }
                    .toolbar {
                        ToolbarItem(placement:.confirmationAction) {
                            Button("保存",action:submit).accessibilityIdentifier("note-save")
                        }
                    }
                } else {
                    Text("来源已失效，草稿保留").accessibilityIdentifier("held-note-unavailable")
                }
            }.navigationTitle("我的笔记")
        }
    }
}
#endif
