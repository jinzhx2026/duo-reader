import Foundation

/// Diagnostic only. A matching metadata shape is HELD, never import or renderer authority.
/// No storage activation, file IO, stream extraction, decryption, text parsing or adaptive view.
enum LegacyDOCShape {
    static let byteCap=129*512
    private static let eoc:UInt32=0xfffffffe
    private static let free:UInt32=0xffffffff
    private static let fatSector:UInt32=0xfffffffd
    enum Fault:Error,Equatable {case size,notCompound,unsupportedHeader,allocation,directory,classHold,notWord,protected,unsupportedFIB}
    enum Held:Equatable {case wordFIBBaseShapeOnly(table:Int)}
    static func inspect(_ bytes:Data)throws->Held {
        guard bytes.count>=1536,bytes.count<=byteCap,bytes.count%512==0 else{throw Fault.size}
        let b=Array(bytes),sectorCount=b.count/512-1
        func u16(_ p:Int)->UInt16 {UInt16(b[p]) | UInt16(b[p+1])<<8}
        func u32(_ p:Int)->UInt32 {UInt32(u16(p)) | UInt32(u16(p+2))<<16}
        func zero(_ start:Int,_ end:Int)->Bool {b[start..<end].allSatisfy{$0==0}}
        func sector(_ id:UInt32)throws->Int {
            guard id<UInt32(sectorCount) else{throw Fault.allocation}
            return (Int(id)+1)*512
        }
        guard b.prefix(8).elementsEqual([0xd0,0xcf,0x11,0xe0,0xa1,0xb1,0x1a,0xe1]) else{throw Fault.notCompound}
        // Strict small v3 only: no nonzero header class, miniFAT, DIFAT chain, extra FAT or tx signature.
        guard zero(8,24) else{throw Fault.classHold}
        guard u16(24)==0x003e,u16(26)==3,u16(28)==0xfffe,u16(30)==9,u16(32)==6,
              zero(34,40),u32(40)==0,u32(44)==1,u32(52)==0,u32(56)==4096,
              u32(60)==eoc,u32(64)==0,u32(68)==eoc,u32(72)==0,
              (1..<109).allSatisfy({u32(76+$0*4)==free})
        else{throw Fault.unsupportedHeader}
        let fatID=u32(76),dirID=u32(48)
        let fat=try sector(fatID),dir=try sector(dirID)
        func link(_ id:UInt32)throws->UInt32 {
            _=try sector(id)
            return u32(fat+Int(id)*4)
        }
        guard fatID != dirID,try link(fatID)==fatSector,try link(dirID)==eoc,
              (sectorCount..<128).allSatisfy({u32(fat+$0*4)==free})
        else{throw Fault.allocation}
        var used:Set<UInt32>=[fatID,dirID]
        func claim(_ start:UInt32,_ size:UInt32)throws {
            guard size>=4096,size<=UInt32(sectorCount*512) else{throw Fault.allocation}
            let count=(Int(size)+511)/512
            var id=start
            for j in 0..<count {
                guard used.insert(id).inserted else{throw Fault.allocation}
                let next=try link(id)
                if j==count-1 {guard next==eoc else{throw Fault.allocation}}
                else {guard next<UInt32(sectorCount) else{throw Fault.allocation}}
                id=next
            }
        }
        // Exact 4-entry canonical directory subset. No other storage/stream, including unused slot with residue.
        let root=dir,word=dir+128,table=dir+256,unused=dir+384
        func name(_ p:Int,_ value:String)->Bool {
            let chars=Array(value.utf16)+[0]
            let n=chars.count*2
            return u16(p+64)==UInt16(n) &&
                chars.enumerated().allSatisfy{u16(p+2*$0.offset)==$0.element} &&
                zero(p+n,p+64)
        }
        guard name(root,"Root Entry"),b[root+66]==5,b[root+67]==1,
              u32(root+68)==free,u32(root+72)==free,u32(root+76)==1,
              u32(root+116)==eoc,u32(root+120)==0,u32(root+124)==0
        else{throw Fault.directory}
        // A zero class is valid but is NOT a Word class identity; hold any nonzero class.
        guard zero(root+80,root+96),zero(word+80,word+96),zero(table+80,table+96) else{throw Fault.classHold}
        guard zero(root+96,root+116),zero(word+96,word+116),zero(table+96,table+116),
              zero(unused,unused+68),u32(unused+68)==free,u32(unused+72)==free,u32(unused+76)==free,
              zero(unused+80,unused+128)
        else{throw Fault.directory}
        guard name(word,"WordDocument"),name(table,"0Table")||name(table,"1Table") else{throw Fault.notWord}
        // WordDocument is the black child-tree root; shorter table name its red left leaf.
        guard b[word+66]==2,b[word+67]==1,u32(word+68)==2,u32(word+72)==free,u32(word+76)==free,
              b[table+66]==2,b[table+67]==0,u32(table+68)==free,u32(table+72)==free,u32(table+76)==free,
              u32(word+124)==0,u32(table+124)==0
        else{throw Fault.directory}
        let wordStart=u32(word+116),tableStart=u32(table+116)
        try claim(wordStart,u32(word+120))
        try claim(tableStart,u32(table+120))
        guard used.count==sectorCount else{throw Fault.allocation}
        let fib=try sector(wordStart)
        guard u16(fib)==0xa5ec else{throw Fault.notWord}
        let flags=u16(fib+10)
        // fEncrypted, fWriteReservation, fObfuscated: reject before reading any more FIB metadata.
        guard flags & 0x8900 == 0 else{throw Fault.protected}
        // Only FibBase, not effective nFibNew, full FIB offsets, table contents or document validity.
        guard u16(fib+2)==0x00c1,u16(fib+8)==0,(flags & 0x1000) != 0,
              flags & ~UInt16(0x1600)==0,(u16(fib+12)==0x00bf||u16(fib+12)==0x00c1),
              u32(fib+14)==0
        else{throw Fault.unsupportedFIB}
        let chosen=(flags & 0x0200)==0 ? 0:1
        guard name(table,chosen==0 ? "0Table":"1Table") else{throw Fault.unsupportedFIB}
        return .wordFIBBaseShapeOnly(table:chosen)
    }
}
