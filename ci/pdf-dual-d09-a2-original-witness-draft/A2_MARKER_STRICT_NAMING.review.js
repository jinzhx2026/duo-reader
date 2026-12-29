// A2 recorder afterimage blob 32dd4d87a4abf7fb48a0f72ade60837f297dc5c0
const pairs=[["    rows = re.findall(r\"^D09 (\" + group + r\") ([^\\r\\n]+)$\", log, re.M)","    rows = re.findall(r\"^D09 (\" + group + r\")(?=[ \\t\\r\\n]|$)([^\\r\\n]*)\\r?$\", log, re.M)"],["    p.require(all(re.fullmatch(r\"[0-9]+(?:\\.[0-9]+)?\", value)","    p.require(all(re.fullmatch(r\" [0-9]+(?:\\.[0-9]+)?\", value)"]];
module.exports=function(s, reverse=false) {
 for(const p of pairs){let [a,b]=reverse?[p[1],p[0]]:p;a+="\n";b+="\n";if(s.split(a).length!==2)throw Error("recorder anchor drift");s=s.replace(a,()=>b);}
 return s;
};
