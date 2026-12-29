// Dormant review transformer. No I/O. Verifier must separately pin stock blob.
function tighten(s) {
  const sites = [
    ['        ready(a, "a-inventory")\n        ready(b, "b-inventory")\n','        ready(a, "a-inventory")\n        ready(b, "b-inventory")\n        try requireUniqueOwnedRows()\n'],
    ['        let b = reader.buttons["owned-Harbor-text"]\n','        let b = reader.buttons["owned-Harbor-text"]\n        func requireUniqueOwnedRows() throws {\n            guard reader.buttons.matching(identifier: "owned-HarborMixed").count == 1,\n                  reader.buttons.matching(identifier: "owned-Harbor-text").count == 1 else {\n                XCTFail("dual-owned-row-identity")\n                throw NSError(domain: "dual-owned-row-identity", code: 1)\n            }\n        }\n'],
    ...["open-b","reopen-a","reopen-b","reopen-a-original"].map(name=>{
      const x='        tap('+(name.endsWith('-b')?'b':'a')+', "'+name+'")\n';
      return [x,"        try requireUniqueOwnedRows()\n"+x];
    })
  ];
  for(const [a,b] of sites){ if(s.split(a).length!==2)throw Error("source drift"); s=s.replace(a,b); }
  return s;
}
if(typeof module!=="undefined")module.exports=tighten;
