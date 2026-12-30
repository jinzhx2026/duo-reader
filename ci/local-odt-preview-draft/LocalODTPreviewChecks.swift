import Foundation

@main struct LocalODTPreviewChecks {
    enum Failure:Error {case refused}
    static func main()throws {
        let args=CommandLine.arguments
        guard args.count==2 else{throw Failure.refused}
        let root=URL(fileURLWithPath:args[1],isDirectory:true)
        var checks=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};checks+=1}
        func read(_ name:String)throws->Data {try Data(contentsOf:root.appendingPathComponent(name+".odt"))}
        let positives:[(String,[LocalODTPreview.Row])]=[
            ("plain",[.init(text:"标题",heading:1),.init(text:"潮汐 & 海风",heading:nil),.init(text:"！？",heading:nil)]),
            ("deflated",[.init(text:"第二本",heading:2),.init(text:"Plain text",heading:nil)])
        ]
        for (name,rows) in positives {
            let raw=try read(name)
            try check(LocalODTPreview.initial(raw) == .originalHeld)
            try check(try LocalODTPreview.adaptive(raw)==rows)
            try check(try LocalODTPreview.initial(raw,requestedAdaptive:true) == .adaptive(rows) && read(name)==raw)
        }
        let negatives=["bad-mimetype","compressed-mimetype","reordered","duplicate","extra-script","uppercase","traversal","local-name","encrypted","descriptor","crc","overlap","trailing","manifest-media","manifest-duplicate","manifest-encryption","manifest-path","foreign-namespace","script","link","object","malformed","dtd","whitespace","heading","namespace-rebind","styles","no-rows","xml-cap","local-extra"]
        for name in negatives {
            let raw=try read(name)
            var refused=false
            do {_=try LocalODTPreview.adaptive(raw)} catch {refused=true}
            try check(try refused && LocalODTPreview.initial(raw) == .originalHeld &&
                      LocalODTPreview.initial(raw,requestedAdaptive:true) == .originalHeld && read(name)==raw)
        }
        try check(try read("plain") != read("deflated"))
        try check(LocalODTPreview.initial(Data(),requestedAdaptive:true) == .originalHeld)
        guard checks==38 else{throw Failure.refused}
        print("LOCAL ODT EXACT PACKAGE ADAPTIVE SYNTHETIC OK 38")
    }
}
