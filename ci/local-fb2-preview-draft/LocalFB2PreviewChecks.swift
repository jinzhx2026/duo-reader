import Foundation

@main struct LocalFB2PreviewChecks {
    enum Failure:Error {case refused}
    static func main()throws {
        let args=CommandLine.arguments
        guard args.count==2 else{throw Failure.refused}
        let root=URL(fileURLWithPath:args[1],isDirectory:true)
        var checks=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};checks+=1}
        func read(_ name:String)throws->Data {try Data(contentsOf:root.appendingPathComponent(name+".fb2"))}
        let positive:[(String,[LocalFB2Preview.Row])]=[
            ("nested",[
                .init(kind:.title,depth:0,text:"Книга"),
                .init(kind:.title,depth:1,text:"Глава 1"),
                .init(kind:.title,depth:2,text:"Подраздел"),
                .init(kind:.paragraph,depth:2,text:"Текст & 海风。"),
                .init(kind:.subtitle,depth:2,text:"小标题"),
                .init(kind:.blank,depth:2,text:""),
                .init(kind:.paragraph,depth:2,text:"！？"),
                .init(kind:.paragraph,depth:1,text:"শেষ")
            ]),
            ("simple",[
                .init(kind:.paragraph,depth:1,text:"第二本 👩‍🚀"),
                .init(kind:.paragraph,depth:1,text:"End.")
            ])
        ]
        for (name,rows) in positive {
            let raw=try read(name)
            try check(LocalFB2Preview.initial(raw) == .originalHeld)
            try check(try LocalFB2Preview.adaptive(raw)==rows)
            try check(try LocalFB2Preview.initial(raw,requestedAdaptive:true) == .adaptive(rows) && read(name)==raw)
        }
        let negative=["wrong-root","wrong-ns","no-namespace","foreign-prefix","nested-rebind","missing-description","bad-order","duplicate-metadata","extra-metadata-url","missing-metadata-leaf","bad-author","metadata-body","duplicate-body","notes-body","mixed-section","empty-section","empty-row","title-late","link","image","binary","stylesheet","poem","table","dtd","custom-entity","numeric-entity","processing","malformed","invalid-utf8","text-cap","depth-cap","package-cap","raw-control"]
        for name in negative {
            let raw=try read(name)
            var rejected=false
            do {_=try LocalFB2Preview.adaptive(raw)} catch {rejected=true}
            try check(try rejected && LocalFB2Preview.initial(raw) == .originalHeld &&
                      LocalFB2Preview.initial(raw,requestedAdaptive:true) == .originalHeld && read(name)==raw)
        }
        try check(try read("nested") != read("simple"))
        try check(LocalFB2Preview.initial(Data(),requestedAdaptive:true) == .originalHeld)
        guard checks==42 else{throw Failure.refused}
        print("LOCAL FB2 STRICT TEXT SUBSET SYNTHETIC OK 42")
    }
}
