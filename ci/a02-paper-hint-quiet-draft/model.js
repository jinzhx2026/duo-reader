const fs=require("node:fs");
const old=fs.readFileSync(process.argv[2],"utf8"),post=fs.readFileSync(process.argv[3],"utf8");
function policy(src,system,quiet){
 const hasOR=src.includes("private var reduced: Bool { deviceReduced || quietDesk }");
 if(!hasOR&&!src.includes("@Environment(\\.accessibilityReduceMotion) private var reduced"))throw Error("unexpected rule");
 const reduced=hasOR?(system||quiet):system;
 const show=src.includes("withAnimation(reduced ? nil : .easeOut(duration: 0.2)) { hint = true }");
 const hide=src.includes("withAnimation(reduced ? nil : .easeOut(duration: 0.3)) { hint = false }");
 if(!show||!hide)throw Error("animation branch changed");
 return {show:reduced?null:.2,hide:reduced?null:.3};
}
let cases=[];for(let sys of [false,true])for(let quiet of [false,true]){const expected=sys||quiet?{show:null,hide:null}:{show:.2,hide:.3};cases.push({sys,quiet,before:JSON.stringify(policy(old,sys,quiet))===JSON.stringify(expected),after:JSON.stringify(policy(post,sys,quiet))===JSON.stringify(expected)})}
let invariants=[
"guard PaperHintAdmission.canStart(introduced: introduced, seen: seenBefore) else { return }",
"guard !Task.isCancelled, PaperHintAdmission.canStart(introduced: introduced, seen: seenBefore) else { return }",
".onAppear { seenBefore = true }",
"Task.sleep(for: .milliseconds(380))",
"Task.sleep(for: .milliseconds(2900))",
".onDisappear { if hint { introduced = true } }",
".allowsHitTesting(false).accessibilityHidden(true)",
"Color.clear.frame(width: min(88, max(44, availableWidth)), height: 44).contentShape(Rectangle())",
"LongPressGesture(minimumDuration: 0.42, maximumDistance: 5)",
"UserDefaults.standard.set(true, forKey: \"reader.marginHint.v1\")"
];
let checked=invariants.map(s=>({text:s,unchanged:old.split(s).length===2&&post.split(s).length===2}));if(cases.filter(x=>!x.before).length!==1||cases.some(x=>!x.after)||checked.some(x=>!x.unchanged))throw Error("regression");
console.log({matrix:cases,invariants:checked.length});
