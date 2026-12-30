#if DUO_REVIEW_IMPORTED_NOTE_SETTLEMENT
#if !DUO_IMPORTED_NOTE_SETTLEMENT_TYPECHECK_ONLY || !DUO_REVIEW_IMPORTED_POSITION_WRITER || !DUO_IMPORTED_POSITION_WRITER_TYPECHECK_ONLY || !DUO_REVIEW_EXISTING_NOTE_INTENT_EDITOR || !DUO_EXISTING_NOTE_EDITOR_TYPECHECK_ONLY
#error("Held imported note review requires position and editor typecheck reviews")
#endif
import SwiftUI

// These are root-owned review values, never a root issuer/commit service.
// Real root must create and retain a unique presentation after independent
// source admission and actual owner/editor event, outside view/body/task.
@MainActor final class HeldImportedNoteReviewPresentation:ObservableObject,Identifiable {
    let id:UUID
    let mountID:UUID
    let pending:ImportedTextNoteIntent.Pending
    @Published var text:String
    @Published var important:Bool
    @Published var status:String?
    private(set) var retired=false
    func retireReviewMount() { retired=true }
    init(id:UUID,mountID:UUID,pending:ImportedTextNoteIntent.Pending) {
        self.id=id;self.mountID=mountID;self.pending=pending
        text=pending.openedNote.text;important=pending.openedNote.important
    }
}
struct HeldImportedNoteReviewObservation {
    let presentationID:UUID
    let mountID:UUID
    let noteCurrent:ImportedTextNoteIntent.Current
    let positionCurrent:ImportedTextPositionIntent.Current
    // ONE actual current raw observation from the shared root owner.
    // No independent raw read/sidecar or second authority in the view.
    let latestRaw:Data
    fileprivate var sameOwner:Bool {
        let n=noteCurrent,p=positionCurrent
        return n.ownerID==p.ownerID && n.membershipEpoch==p.membershipEpoch &&
            n.key.utf8.elementsEqual(p.key.utf8) && n.sourceIdentity==p.sourceIdentity &&
            n.sourceRevision.utf8.elementsEqual(p.sourceRevision.utf8) &&
            n.paragraphCount==p.paragraphCount && n.kind==p.kind && n.live && p.live &&
            p.positionEpoch>0 && n.editorGeneration>0
    }
}
@MainActor protocol HeldImportedNoteReviewPort:HeldImportedPositionReviewPort {
    // Lookup only. Never issue/reacquire from an address or old callback.
    func alreadyIssuedNote(key:String,page:Int,witness:ReadingAnnotation)->HeldImportedNoteReviewPresentation?
    func retainedNote(id:UUID)->HeldImportedNoteReviewPresentation?
    // Actual same root must independently revalidate exact live mount/editor
    // event/source and common latest raw proof before returning review data.
    func currentNoteForReview(presentationID:UUID)->HeldImportedNoteReviewObservation?
    // Exact retirement only; retain draft for root-owned recovery/discard.
    // No close, save, cancellation or durable outcome inferred.
    func retireNotePresentation(id:UUID,mountID:UUID)
}

@MainActor struct HeldImportedTextNoteEditorPanel:View {
    let key:String
    let page:Int
    let witness:ReadingAnnotation?
    // Same existing environment root object as position reader; no new
    // environment issuer/authority or independent store.
    @Environment(\.heldImportedPositionReviewPort) private var positionRoot
    @State private var mountedID:UUID?
    @State private var mountedMountID:UUID?
    @State private var mountedRootIdentity:ObjectIdentifier?
    @State private var attempted=false
    @State private var retired=false
    private var root:(any HeldImportedNoteReviewPort)? {
        guard let positionRoot else { return nil }
        return positionRoot as? any HeldImportedNoteReviewPort
    }
    private func matches(_ value:HeldImportedNoteReviewPresentation)->Bool {
        guard let witness else { return false }
        let expected=value.pending.expectedContext
        return expected.key.utf8.elementsEqual(key.utf8) && expected.target==page &&
            ExistingNoteEditorIntent.noteExact(value.pending.openedNote,witness)
    }
    var body:some View {
        Group {
            if !retired,let root,let id=mountedID,let mount=mountedMountID,
               mountedRootIdentity==ObjectIdentifier(root),let session=root.retainedNote(id:id),session.id==id,session.mountID==mount,matches(session) {
                HeldImportedNoteReviewDraft(session:session,root:root).id(id)
            } else {
                Text("导入笔记来源暂待核验").accessibilityIdentifier("held-imported-note-unavailable")
            }
        }
        .task {
            guard !attempted,!retired else { return }
            attempted=true
            guard let root,let witness,let session=root.alreadyIssuedNote(key:key,page:page,witness:witness),
                  matches(session),HeldImportedNoteReviewDraft.current(session,root:root) != nil
            else { return }
            mountedID=session.id;mountedMountID=session.mountID
            mountedRootIdentity=ObjectIdentifier(root)
        }
        .onDisappear {
            guard !retired else { return }
            retired=true
            if let root,let id=mountedID,let mount=mountedMountID,
               mountedRootIdentity==ObjectIdentifier(root) {
                if let retained=root.retainedNote(id:id),retained.id==id,retained.mountID==mount { retained.retireReviewMount() }
                root.retireNotePresentation(id:id,mountID:mount)
            }
        }
    }
}

@MainActor private struct HeldImportedNoteReviewDraft:View {
    @ObservedObject var session:HeldImportedNoteReviewPresentation
    let root:any HeldImportedNoteReviewPort
    @State private var confirmingDelete=false
    typealias N=ImportedTextNoteIntent

    fileprivate static func current(_ session:HeldImportedNoteReviewPresentation,
                                    root:any HeldImportedNoteReviewPort)->HeldImportedNoteReviewObservation? {
        guard !session.retired,root.retainedNote(id:session.id) === session,
              let live=root.currentNoteForReview(presentationID:session.id),
              live.presentationID==session.id,live.mountID==session.mountID,live.sameOwner,
              case .success(.noChange)=N.propose(session.pending,live:live.noteCurrent,latestData:live.latestRaw,
                    command:.personal(text:session.pending.openedNote.text,important:session.pending.openedNote.important))
        else { return nil }
        return live
    }
    private func submit(_ command:N.Command) {
        guard let live=Self.current(session,root:root) else {
            session.status="来源已失效，草稿保留";return
        }
        switch N.propose(session.pending,live:live.noteCurrent,latestData:live.latestRaw,command:command) {
        case .success(.noChange):
            session.status="无变化提案；待正式根确认，未写入"
        case .success(.changed):
            // Do not expose raw proposal to UI, call save, mutate the local
            // record/graph, touch paragraph sidecar or dismiss on dry review.
            session.status="笔记提案已核对；待正式保存确认，草稿保留"
        case .failure(.explicitDeleteRequired):
            session.status="删除需明确确认，草稿保留"
        case .failure:
            session.status="笔记未保存，草稿保留"
        }
    }
    var body:some View {
        NavigationStack {
            Group {
                if Self.current(session,root:root) != nil {
                    ScrollView {
                        VStack(alignment:.leading,spacing:16) {
                            Text(session.pending.openedNote.quote).font(.system(.body,design:.serif))
                                .accessibilityIdentifier("held-imported-note-exact-source")
                            TextEditor(text:$session.text).frame(minHeight:155).accessibilityIdentifier("note-text")
                            Toggle("标为重点",isOn:$session.important).accessibilityIdentifier("note-priority")
                            Button("删除笔记",role:.destructive) { confirmingDelete=true }
                            if let status=session.status { Text(status) }
                        }.padding()
                    }
                    .toolbar {
                        ToolbarItem(placement:.confirmationAction) {
                            Button("保存") { submit(.personal(text:session.text,important:session.important)) }
                                .accessibilityIdentifier("note-save")
                        }
                    }
                    .confirmationDialog("删除这条笔记？",isPresented:$confirmingDelete,titleVisibility:.visible) {
                        Button("删除笔记",role:.destructive) { submit(.deleteExplicitly) }
                    }
                } else {
                    Text("来源已失效，草稿保留").accessibilityIdentifier("held-imported-note-unavailable")
                }
            }.navigationTitle("我的笔记")
        }
        .onDisappear { session.retireReviewMount() }
    }
}
#endif
