// Source controls only; no claim of Swift/UI execution.
const checks = [
["typed save/delete only", s=>s.includes("case save(text: String, important: Bool)")&&s.includes("case delete")&&!/case save\([^\n]*(quote|revision|subject)/.test(s)],
["opaque closure no proof passed", s=>s.includes("let outcome = await submit(intent)")&&s.includes("typealias Submit = @MainActor (Intent) async -> Outcome")],
["full immutable row display", s=>s.includes("let fullRow: String")&&s.includes("Text(fullRow)")&&!/Text\(fullRow\)[\s\S]{0,210}\.lineLimit/.test(s)],
["existing from optional note", s=>s.includes("self.existing = initial != nil")],
["single flight visibility gate", s=>s.includes("guard visible, canWrite else { return }")&&s.includes("pending == nil && !requiresRevalidation")],
["save not implicit delete", s=>s.includes("guard starred || !draft.trimmingCharacters")&&s.includes("start(.save(text: text, important: important))")],
["delete actual confirm only", s=>s.includes('Button("删除笔记", role: .destructive) { confirmRemoval = true }')&&s.includes('Button("删除笔记", role: .destructive) { start(.delete) }')&&s.includes("guard existing else { return }")&&(s.match(/start\(\.delete\)/g)||[]).length===1],
["cancel requests no finish while pending", s=>s.includes("cancellationRequested = true\n            pending.cancel()")&&s.includes("} else if requiresRevalidation {")],
["consume result despite cancellation", s=>s.includes("let outcome = await submit(intent)")&&!/guard !Task\.isCancelled/.test(s)&&s.includes("case .committed:\n                if visible { finish() }")],
["distinct typed uncertain result", s=>s.includes("case reconciliationRequired")&&s.includes('message = "写入结果待核对。草稿保留，请重新打开后查看实际记录。"')],
["failed outcomes forbid reuse", s=>(s.match(/requiresRevalidation = true/g)||[]).length===3],
["draft not rewritten by result", s=>{let result=s.split("switch outcome")[1].split("var body")[0];return !/\b(text|important)\s*=/.test(result)}],
["user recover draft", s=>s.includes(".disabled(pending != nil)")&&s.includes(".alert(\"放弃当前草稿？\"")&&s.includes("Button(\"保留草稿\", role: .cancel) {}")],
["dismiss and cancellation lifecycle", s=>s.includes(".interactiveDismissDisabled(pending != nil || requiresRevalidation)")&&s.includes("visible = false\n            pending?.cancel()")],
["no direct store operations", s=>!["UserDefaults",".annotate(",".remember(",".visit(",".save(key:","CollectionStore","ReadingRecord.load"].some(x=>s.includes(x))]
];
const changes = [
  [
    "case save(text: String, important: Bool)",
    "case save(text: String, important: Bool, quote: String)"
  ],
  [
    "await submit(intent)",
    "await submit(.delete)"
  ],
  [
    "Text(fullRow)",
    "Text(fullRow).lineLimit(4)"
  ],
  [
    "self.existing = initial != nil",
    "self.existing = false"
  ],
  [
    "guard visible, canWrite else { return }",
    "guard visible else { return }"
  ],
  [
    "guard starred || !draft.trimmingCharacters",
    "guard starred && !draft.trimmingCharacters"
  ],
  [
    "{ confirmRemoval = true }",
    "{ start(.delete) }"
  ],
  [
    "cancellationRequested = true\n            pending.cancel()",
    "finish()"
  ],
  [
    "let outcome = await submit(intent)",
    "let outcome = await submit(intent)\n            guard !Task.isCancelled else { return }"
  ],
  [
    "message = \"写入结果待核对。草稿保留，请重新打开后查看实际记录。\"",
    "message = \"尚未写入\""
  ],
  [
    "case .reconciliationRequired:\n                requiresRevalidation = true",
    "case .reconciliationRequired:\n                requiresRevalidation = false"
  ],
  [
    "case .rejected(let reason):",
    "case .rejected(let reason):\n                text = \"\""
  ],
  [
    "Button(\"保留草稿\", role: .cancel) {}",
    "Button(\"保留草稿\", role: .cancel) { finish() }"
  ],
  [
    "visible = false\n            pending?.cancel()",
    "visible = false"
  ],
  [
    "let outcome = await submit(intent)",
    "UserDefaults.standard.set(text, forKey: \"x\")\n            let outcome = await submit(intent)"
  ]
];
export function verify(swift) {
  let passed = 0;
  for (let i=0;i<checks.length;i++) { const [name,check]=checks[i]; if(!check(swift)) throw Error(name); const [before,after]=changes[i]; if(!swift.includes(before)||check(swift.replace(before,after))) throw Error("Mutation survived "+name); passed+=2; }
  return passed;
}

import { readFileSync } from 'node:fs';
console.log(`${verify(readFileSync(new URL('./VerifiedAtlasNoteEditor.swift', import.meta.url), 'utf8'))} source-positive/mutant controls passed; no Swift execution.`);
