// Synthetic exact-grant relation only; ready proof must come from independently admitted issuer.
// No authentication, clock or expiry proof; production compare/check-and-consume must be atomic
// in the case owner. The local Set models one synchronous serialized consumer only.
const fields = ["lease","uid","attempt","test","caseNonce","recorderBirth","display"];
const grant = {lease:"L",uid:"U",attempt:"a1",test:"testShelfPage2FontNativeUnfold",caseNonce:"N",recorderBirth:"B",display:"LCD-1"};
function consume(armed,proof,used){
  if(!fields.every(k=>typeof armed[k]==="string"&&armed[k]!==""&&proof[k]===armed[k])||
     armed.test!=="testShelfPage2FontNativeUnfold"||armed.display!=="LCD-1"||
     used.has(armed.caseNonce))return false;
  used.add(armed.caseNonce);
  return true;
}
const u=new Set();
const checks=[consume(grant,grant,u),!consume(grant,grant,u),
  ...fields.map(k=>!consume(grant,{...grant,[k]:"old"},new Set()))];
if(!checks.every(Boolean))throw Error("provenance controls failed");
console.log("provenance controls: "+checks.length);
