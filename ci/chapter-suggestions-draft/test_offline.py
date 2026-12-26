"""Offline structural and independently modeled synthetic checks, not Swift execution."""
import hashlib,subprocess,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
PINS={
"DuoReader/ChapterEvidence.swift":"01de510df6e3a5a8dd5a477cafa1aa74c58fc8ff29abb951d0b0940a5920ec02",
"DuoReader/ChapterLab.swift":"c388769e61358a501456d453834b46059b061091bc3476ee16262a89d761be6d",
"DuoReader/CitationReview.swift":"11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c",
"DuoReader/ReadingRecord.swift":"40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061"}
def sha(b):return hashlib.sha256(b).hexdigest()
def model(text,shown,subjects):
    def off(i):return len(text[:i].encode('utf-16-le'))//2
    start=0;i=0;rank=[]
    while i<len(text):
        if text[i]=='\n':i+=1;start=i;continue
        if text[i] not in '。！？!?':i+=1;continue
        e=i+1
        while e<len(text) and text[e] in '。！？!? ”’」』》）】)]"\''.replace(" ",""):e+=1
        a=start
        while a<e and text[a].isspace():a+=1
        quote=text[a:e]
        if quote and len(quote)<=240 and any(c.isalnum() for c in text[a:i]) and set(range(off(a),off(e)))<=shown:
            rank.append((-sum(x in quote for x in set(subjects)),off(a),quote))
        start=e;i=e
    result=[]
    for _,_,q in sorted(rank):
        if q not in result:result.append(q)
        if len(result)==5:break
    return result
class Offline(unittest.TestCase):
    def test_original_source_pins(self):
        for path,want in PINS.items():self.assertEqual(sha(Path(path).read_bytes()),want,path)
    def test_patch_exact_scope_and_output(self):
        patch=D/'chapter-suggestions.patch'
        self.assertEqual(subprocess.check_output(['git','apply','--numstat','-z',str(patch)]).split(b'\t')[-1],b'DuoReader/ChapterSuggestions.swift\0')
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(['git','-C',t,'apply','--check','--whitespace=error',str(patch)],check=True)
            subprocess.run(['git','-C',t,'apply','--whitespace=error',str(patch)],check=True)
            self.assertEqual((Path(t)/'DuoReader/ChapterSuggestions.swift').read_bytes(),(D/'ChapterSuggestions.swift').read_bytes())
    def test_readonly_contract_source(self):
        s=(D/'ChapterSuggestions.swift').read_text()
        for bad in ('URLSession','FoundationModels','UserDefaults','ReadingRecord','keep(','visit(','scrollTo('):
            self.assertNotIn(bad,s)
        self.assertIn('shown.contains(integersIn:',s);self.assertIn('result.count == 5',s)
        self.assertIn('offeredEnd = true',s);self.assertIn('identity == current',s)
        self.assertIn('text[range].utf8.elementsEqual(quote.utf8)',s)
    def test_synthetic_independent_reference(self):
        text='地图起点。潮水到桥。灯塔亮了。地图起点。风过木桩。岸边有船。邮戳已盖。未完成'
        whole=set(range(len(text.encode('utf-16-le'))//2))
        rows=model(text,whole,['地图','灯塔'])
        self.assertEqual(len(rows),5);self.assertEqual(rows[:2],['地图起点。','灯塔亮了。'])
        self.assertNotIn('未完成',rows)
        emoji='甲🌊乙。\n无句尾\n  “丙？！” 末尾'
        mask=set(range(len(emoji.encode('utf-16-le'))//2));mask.remove(2)
        self.assertEqual(model(emoji,mask,[]),['“丙？！”'])
if __name__=='__main__':unittest.main()
