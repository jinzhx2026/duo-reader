import Foundation

@main struct LegacyDOCShapeChecks {
    enum Failure:Error {case refused}
    static func main()throws {
        let args=CommandLine.arguments
        guard args.count==2 else{throw Failure.refused}
        let root=URL(fileURLWithPath:args[1],isDirectory:true)
        let a=try Data(contentsOf:root.appendingPathComponent("table0.cfb"))
        let b=try Data(contentsOf:root.appendingPathComponent("table1.cfb"))
        var n=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};n+=1}
        func mutate(_ changes:[(Int,UInt8)])->Data {
            var raw=a
            for (i,v) in changes {raw[i]=v}
            return raw
        }
        func word(_ p:Int,_ v:UInt32)->[(Int,UInt8)] {
            (0..<4).map{(p+$0,UInt8(truncatingIfNeeded:v>>UInt32($0*8)))}
        }
        func half(_ p:Int,_ v:UInt16)->[(Int,UInt8)] {
            (0..<2).map{(p+$0,UInt8(truncatingIfNeeded:v>>UInt16($0*8)))}
        }
        func deny(_ bytes:Data,_ fault:LegacyDOCShape.Fault)throws {
            do {_=try LegacyDOCShape.inspect(bytes);throw Failure.refused}
            catch let e as LegacyDOCShape.Fault {try check(e==fault)}
        }
        try check(try LegacyDOCShape.inspect(a) == .wordFIBBaseShapeOnly(table:0))
        try check(try LegacyDOCShape.inspect(b) == .wordFIBBaseShapeOnly(table:1))
        // Metadata shape is deliberately insufficient: arbitrary payload after the
        // fixed FIB base does not establish full document or rendering validity.
        try check(try LegacyDOCShape.inspect(mutate([(1600,0x7b)])) == .wordFIBBaseShapeOnly(table:0))
        try deny(Data(),.size)
        try deny(Data(a.dropLast()),.size)
        try deny(Data(repeating:0,count:LegacyDOCShape.byteCap+512),.size)
        try deny(mutate([(0,0)]),.notCompound)
        try deny(mutate([(8,1)]),.classHold)
        try deny(mutate(half(26,4)),.unsupportedHeader)
        try deny(mutate(half(30,12)),.unsupportedHeader)
        try deny(mutate(word(44,2)),.unsupportedHeader)
        try deny(mutate(word(64,1)),.unsupportedHeader)
        try deny(mutate(word(72,1)),.unsupportedHeader)
        try deny(mutate(word(80,3)),.unsupportedHeader)
        try deny(mutate(word(76,128)),.allocation)
        try deny(mutate(word(512,0xfffffffe)),.allocation)
        try deny(mutate(word(516,2)),.allocation)
        try deny(mutate(word(512+4*2,2)),.allocation)
        try deny(mutate(word(512+4*2,10)),.allocation)
        try deny(mutate(word(512+4*9,0xffffffff)),.allocation)
        try deny(mutate(word(512+4*17,3)),.allocation)
        try deny(mutate(word(1280+116,2)),.allocation)
        try deny(mutate(word(1152+120,4095)),.allocation)
        try deny(mutate(word(1280+124,1)),.directory)
        try deny(mutate(word(1024+76,0xffffffff)),.directory)
        try deny(mutate([(1024+80,1)]),.classHold)
        try deny(mutate([(1152+80,1)]),.classHold)
        try deny(mutate([(1408+66,1)]),.directory)
        try deny(mutate([(1152,88)]),.notWord)
        try deny(mutate([(1280,50)]),.notWord)
        try deny(mutate(half(1536,0x1234)),.notWord)
        try deny(mutate(half(1546,0x1100)),.protected)
        try deny(mutate(half(1546,0x1800)),.protected)
        try deny(mutate(half(1546,0x9000)),.protected)
        try deny(mutate(half(1546,0x1200)),.unsupportedFIB)
        try deny(mutate(half(1546,0x1001)),.unsupportedFIB)
        try deny(mutate(half(1538,0x0101)),.unsupportedFIB)
        try deny(mutate(half(1544,1)),.unsupportedFIB)
        try deny(mutate(half(1548,0)),.unsupportedFIB)
        try deny(mutate(word(1550,1)),.unsupportedFIB)
        var orphan=a;orphan.append(Data(repeating:0,count:512))
        try deny(orphan,.allocation)
        try check(try Data(contentsOf:root.appendingPathComponent("table0.cfb"))==a)
        try check(try Data(contentsOf:root.appendingPathComponent("table1.cfb"))==b)
        guard n==43 else{throw Failure.refused}
        print("LEGACY DOC FIB BASE SHAPE HELD SYNTHETIC OK 43")
    }
}
