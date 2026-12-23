"""Replay measured geometry and binding events. No SwiftUI or real timers."""
from pathlib import Path
import subprocess, tempfile
source = Path("DuoReader/PersonalShelf.swift").read_text()
assert "Task.sleep(for: .milliseconds(1400))" in source
if "// Begin visible reading" in source:
    logic = source.split("// Begin visible reading")[1].split("// End visible reading")[0]
else:
    assert ".task(id: position)" in source and source.count("!closing, position == i") >= 2
    # Existing eligibility, modeled from the task key and guards above.
    logic = """
    enum VisibleReading {
        static func anchor(_ rows: [Int:CGRect], _ viewport: CGRect, _ preferred: Int?) -> Int? { raw }
        static func candidate(_ anchor: Int?, _ active: Bool, _ idle: Bool, _ closing: Bool, _ current: Bool) -> Int? {
            closing ? nil : raw
        }
    }
    """
cases = r"""
var raw: Int? = 0
var failures = 0
let screen = CGRect(x:0,y:62,width:402,height:778)
func run(_ name:String, _ binding:Int, _ y:CGFloat, _ expected:Int?, active:Bool=true, idle:Bool=true, closing:Bool=false, current:Bool=true, preferred:Int?=nil) {
    raw = binding
    let rows = [1:CGRect(x:16,y:y-70,width:364,height:54),
                2:CGRect(x:16,y:y,width:249,height:24),
                3:CGRect(x:16,y:y+40,width:356,height:24)]
    let i = VisibleReading.anchor(rows,screen,preferred)
    let got = VisibleReading.candidate(i,active,idle,closing,current)
    print(name, got == expected ? "PASS" : "FAIL", got as Any, expected as Any)
    if got != expected { failures += 1 }
}
for binding in [1,3] {
    run("transit",1,125,nil,idle:false)
    run("idle-\(binding)",binding,binding == 1 ? 77.667 : 73.667,2)
}
run("rollback",3,125,1)
run("partial",1,98,1)
run("one-readable-line",1,110,1)
run("clipped-tail",1,81.667,2)
run("background",2,70,nil,active:false)
run("close",2,70,nil,closing:true)
run("removed",2,70,nil,current:false)
run("jump",3,70,3,preferred:3)
run("missing-target",0,70,nil,preferred:0)
raw = 1
if VisibleReading.anchor([1:CGRect(x:16,y:-1200,width:300,height:3000)],screen,nil) != 1 { failures += 1 }
if VisibleReading.anchor([1:CGRect(x:16,y:8,width:300,height:54)],screen,nil) != nil { failures += 1 }
var start: Int?
var result:[Int] = []
for (ms,active,idle) in [(0,true,true),(1399,false,true),(3000,false,true),(3100,true,true),(4400,true,false),(4500,true,true),(5899,true,true),(5900,true,true)] {
    raw = 2
    guard VisibleReading.candidate(2,active,idle,false,true) == 2 else { start=nil; continue }
    if start == nil { start=ms }
    if ms-start! >= 1400 { result.append(ms) }
}
print("controlled timer", result)
if result != [5900] { failures += 1 }
exit(failures == 0 ? 0 : 1)
"""
with tempfile.TemporaryDirectory() as d:
    path = Path(d)/"main.swift"
    path.write_text("import Foundation\n"+logic+cases)
    output = str(path.with_suffix(""))
    subprocess.run(["swiftc",str(path),"-o",output],check=True)
    subprocess.run([output],check=True)
