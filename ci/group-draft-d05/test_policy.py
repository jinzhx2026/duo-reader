"""Offline source-bound synthetic contract; not compiled Swift or actual UI."""
from pathlib import Path
import hashlib
import unittest

ROOT=Path(__file__).resolve().parents[2]
POLICY=(ROOT/"DuoReader/GroupDraftPolicy.swift").read_text()
EDITOR=(ROOT/"DuoReader/GroupEditor.swift").read_text()
A=("orbit-d05","星港",("星空",))
B=("orbit-d14","时间档案",("历史",))
INBOX=("inbox","待整理",("HiddenLegacy",))

def plan(current,*,create,original,title,words):
    # Independent synthetic model of explicit identity/order decision. Name
    # fixtures here are ASCII/CJK; not a claim to emulate Foundation locale
    # or Swift grapheme-cluster counting. Swift tests are authoritative there.
    if len({r[0] for r in current})!=len(current):return "ambiguousCatalog"
    id=original[0]
    slots=[i for i,r in enumerate(current) if r[0]==id]
    if create:
        if not id or id=="inbox":return "invalidIdentity"
        if slots:return "identityConflict"
        index=None
    else:
        if not id:return "invalidIdentity"
        if not slots or current[slots[0]]!=original:return "staleEdit"
        index=slots[0]
    title=title.strip()
    if not title:return "emptyName"
    if len(title)>24:return "longName"
    if any(r[0]!=id and r[1].casefold()==title.casefold() for r in current):return "duplicateName"
    row=(id,title,original[2] if id=="inbox" else tuple(words))
    return ("insert",row) if index is None else ("replace",index,row)

class Tests(unittest.TestCase):
    def test_stale_rename_never_creates_or_overwrites(self):
        for current in ([B,INBOX],[("orbit-d05","另名",A[2]),B],[("orbit-d05",A[1],("新",)),B]):
            self.assertEqual(plan(current,create=False,original=A,title="改名",words=()),"staleEdit")

    def test_move_uses_current_position_and_stable_id(self):
        current=[B,INBOX,A]
        result=plan(current,create=False,original=A,title="改名",words=["新"])
        self.assertEqual(result,("replace",2,("orbit-d05","改名",("新",))))
        updated=current.copy()
        updated[result[1]]=result[2]
        self.assertEqual([r[0] for r in updated],[r[0] for r in current])
        # The existing plaque algorithm uses ID bytes, independent of name
        # and placement. No visual source is changed by the candidate.
        def motif(id):
            s=0
            for b in id.encode():s=(s*31+b)%65521
            return s%6,(s//6)%2
        self.assertEqual(motif(A[0]),motif(updated[2][0]))

    def test_creation_is_separate_and_conflict_fails(self):
        new=("new-uuid","",())
        self.assertEqual(plan([B],create=True,original=new,title="新",words=()),("insert",("new-uuid","新",())))
        self.assertEqual(plan([A],create=True,original=A,title="新",words=()),"identityConflict")
        self.assertEqual(plan([A,A],create=False,original=A,title="新",words=()),"ambiguousCatalog")
        self.assertEqual(plan([B],create=True,original=("inbox","",()),title="新",words=()),"invalidIdentity")

    def test_inbox_words_hidden_and_title_rules(self):
        self.assertEqual(plan([A,INBOX],create=False,original=INBOX,title="待归档",words=["ignored"]),
                         ("replace",1,("inbox","待归档",INBOX[2])))
        for name,expected in (("  ","emptyName"),("星"*25,"longName"),(" 时间档案 ","duplicateName")):
            self.assertEqual(plan([A,B],create=False,original=A,title=name,words=()),expected)

    def test_actual_swift_source_guards_and_same_visual_behavior(self):
        self.assertEqual(hashlib.sha256((ROOT/"DuoReader/GroupEditor.swift").read_bytes()).hexdigest(),
                         "b8f701615d7428cfab6754f8ef4e0bb3aa3bc37119fb865c6204254719a8cf8c")
        self.assertEqual(hashlib.sha256((ROOT/"DuoReader/GroupDraftPolicy.swift").read_bytes()).hexdigest(),
                         "475a8d2c521472de1473fa00dd32318c2a93e9f68288e12a6755d2218822aad2")
        for clause in ('case create(id: String)','case edit(original: Row)',
                       'guard !current.contains(where: { $0.id == id })',
                       'current[index] == original','return .rejected(.staleEdit)',
                       'return .ready(.replace(index: position, row: row))',
                       'id == "inbox" ? (existing?.words ?? []) : words(keywords)',
                       'localizedCaseInsensitiveCompare(title)'):
            self.assertIn(clause,POLICY)
        self.assertIn("CategoryDraft(group: group, isNew: false)",EDITOR)
        self.assertIn("isNew: true)",EDITOR)
        self.assertIn("guard case .ready(let mutation) = decision else { return }",EDITOR)
        self.assertIn("case .replace(let index, let row):",EDITOR)
        self.assertIn("data.groups[index] = StackGroup(id: row.id",EDITOR)
        self.assertNotIn("else { data.groups.insert",EDITOR)
        self.assertIn('Button("取消") { dismiss() }',EDITOR)
        self.assertIn('Button("保存", action: save).disabled(!canSave)',EDITOR)
        self.assertIn('withAnimation((reduceMotion || quiet) ? nil',EDITOR)
        self.assertIn('withAnimation(reduced || quiet ? nil',EDITOR)
        plaque=(ROOT/"DuoReader/ArchiveBinding.swift").read_text()
        self.assertIn("let seed = motif.utf8.reduce",plaque)

if __name__=="__main__":unittest.main()
