import Foundation
@main struct LegacyDOCChainExtentChecks {
    enum Failure: Error { case refused }
    static func sample(_ sectors: Int, _ size: UInt32) -> Data {
        let free: UInt32 = 0xffffffff, end: UInt32 = 0xfffffffe
        let table = 2 + sectors, total = table + 8
        var b = Data(repeating: 0, count: (total + 1) * 512)
        func put(_ p: Int, _ n: UInt32, _ width: Int) {
            for i in 0..<width { b[p+i] = UInt8(truncatingIfNeeded: n >> UInt32(8*i)) }
        }
        for (i,v) in [UInt8(0xd0),0xcf,0x11,0xe0,0xa1,0xb1,0x1a,0xe1].enumerated() { b[i] = v }
        let header16: [(Int, UInt32)] = [(24,0x3e),(26,3),(28,0xfffe),(30,9),(32,6)]
        let header32: [(Int, UInt32)] = [(44,1),(48,1),(56,4096),(60,end),(68,end),(76,0)]
        for (p,n) in header16 { put(p,n,2) }
        for (p,n) in header32 { put(p,n,4) }
        for i in 1..<109 { put(76+i*4,free,4) }
        for i in 0..<128 { put(512+i*4,free,4) }
        put(512,0xfffffffd,4); put(516,end,4)
        for i in 2..<total { put(512+i*4, (i == table-1 || i == total-1) ? end : UInt32(i+1),4) }
        func entry(_ p:Int,_ s:String,_ type:UInt8,_ color:UInt8,_ l:UInt32,_ r:UInt32,_ c:UInt32,_ start:UInt32,_ length:UInt32) {
            let ch=Array(s.utf16)+[0]
            for (i,u) in ch.enumerated() { put(p+2*i,UInt32(u),2) }
            put(p+64,UInt32(ch.count*2),2); b[p+66]=type; b[p+67]=color
            for (i,n) in [(68,l),(72,r),(76,c),(116,start),(120,length)] { put(p+i,n,4) }
        }
        entry(1024,"Root Entry",5,1,free,free,1,end,0)
        entry(1152,"WordDocument",2,1,2,free,free,2,size)
        entry(1280,"0Table",2,0,free,free,free,UInt32(table),4096)
        for p in [1476,1480,1484] { put(p,free,4) }
        let fib: [(Int, UInt32)] = [(0,0xa5ec),(2,0xc1),(6,0x409),(10,0x1000),(12,0xbf)]
        for (p,n) in fib { put(1536+p,n,2) }
        return b
    }
    static func check(_ sectors:Int,_ size:UInt32,_ accepted:Bool)throws {
        let bytes=sample(sectors,size)
        do { let held=try LegacyDOCShape.inspect(bytes); guard accepted,held == .wordFIBBaseShapeOnly(table:0) else { throw Failure.refused } }
        catch let f as LegacyDOCShape.Fault { guard !accepted,f == .allocation else { throw Failure.refused } }
    }
    static func main()throws {
        try check(8,4097,false); try check(9,4097,true); try check(9,4608,true)
        try check(9,4609,false); try check(9,4096,false)
        print("LEGACY_DOC_CHAIN_EXTENT_HELD_ONLY_OK")
    }
}
