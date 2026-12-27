"""Consolidated exact source-only future integration recipe. Never edits checkout."""
import argparse,difflib,hashlib,importlib.util,itertools,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FREEZE="cf3206349d34e259220dfa3bb4ac1e086d347f37"
TREE="e61215d78d92afebf598718eccf4c262669ae2e3"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
FORMAL="1cede001a6f0767e31b81f4980e47b206ff31c60"
PRIOR_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
FINAL_MAP="3304e1f18cef9161511df6362efb50b56ddfdf0320ee99ab963505a006c86583"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
SOURCES={
 "base":("ci/combined36-purge-filelist-draft/run.py","78e94919ff2500b96f36e271248faf99b0763621","6d0a2ebc1246d6cae466db487b587b5fe17bb7c0","727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75"),
 "group39-a":("ci/combined39-e06-b02-f05-a08-compile-draft/run.py","50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9","82943130b6f1fd8da91910c52c52d6f53389c9c72ab448ab15353aa055e76951"),
 "group39-b-original":("ci/combined39-d01-e01-e04-e05-compile-draft/run.py","7db59178f6ee96f2ef3ad4aa970a75d671dcc18e","c84b3d69ca3acaec09e7c2f5ea93b786f988baef","7c12ee2d3815df50f3b4313d3063ad3ed995b4ac9efc6b21fb15e920106920a4"),
 "group39-b":("ci/e05-reading-window-closure-draft/run.py","c19a19207652c361d0379e5f9e52c277e1e4b26d","6c9135add986f604c646f994739123d0fb82d947","640b57e0cb29adafdece5651391416248b5f67a3fb7b78560a6a86bbc75b7479"),
 "group37":("ci/combined37-a05-a09-c-e02-compile-draft/run.py","912e318a02e55186644d8e95a3070b75edc7b061","071ba86f0fdc7206937dcc96574fe7748d36d039","31787678b4653ed736e89ea23e4656aae922cdf76f0035079d9efcf7d84c3301"),
 "a02":("ci/a02-hint-36-compile-draft/run.py","364d621d90ec510364874c54c4aaef0689ec0064","f4f8fadcb0e6f2fdd136ca5e237da475cfa9be78","6bb60023926db23a9afc036db54ae5ffae323d527e3c38d5673377da8617bcd6"),
 "a06":("ci/a06-precision-36-compile-draft/run.py","7db59178f6ee96f2ef3ad4aa970a75d671dcc18e","c84b3d69ca3acaec09e7c2f5ea93b786f988baef","ffa4f305fa60b319ad963ec29c77fa6b3ca5d73819da17f68b48a84b1457d227"),
 "e06-dependency":("ci/e06-chapter-host-dependency-draft/run.py","f37a9432078a6ac77e05f75cf5f9d5380f5e9a04","efdfeda0ff7b8e5dbc6c93e4e1a07265dc808e40","4d78ebbe64ae54284a8464ffedd6bd1e4cff9302020d6e76eefb9cd8cc1673ad"),
 "d01-a05":("ci/d01-a05-library-integration-draft/check.py","cf3206349d34e259220dfa3bb4ac1e086d347f37","e61215d78d92afebf598718eccf4c262669ae2e3","73f4cdb7e04ee697d292bb2902f419e75c1c372c51a9abe6e80b1521f7c05b97"),
 "e01-e06":("ci/e01-e06-personalshelf-integration-draft/prepare.py","cf3206349d34e259220dfa3bb4ac1e086d347f37","e61215d78d92afebf598718eccf4c262669ae2e3","9d7cd1fccbb2df4da1ccbb614cc8f8e22d634c4eb9d9ca0bf0f3a6998f3923b3"),
 "e02-e05":("ci/e02-e05-knowledge-integration-draft/check.py","cf3206349d34e259220dfa3bb4ac1e086d347f37","e61215d78d92afebf598718eccf4c262669ae2e3","6de8a9d316e413027faf5a8a4b83fe02867fae2272d23918c56a538693163e3d"),
 "e05-f05":("ci/e05-f05-composition-draft/check.py","cf3206349d34e259220dfa3bb4ac1e086d347f37","e61215d78d92afebf598718eccf4c262669ae2e3","4f9dda175175c54696247116498197f315baae0877fc1afb1def40d17216526a"),
}
MAPS={
 "group39-a":"1afdd74549c79f2edd94e0afd8d3b87869a4a3e7de77fc9bb9b1790c93a54544",
 "group39-b":"8d5e82f8e8d502c9fc6a303e1135139400726e8dce8e87e08975e608794e48e2",
 "group37":"68bd283e77b108a645af3f1999307c82685f76625d74ab6616aef5e66034de11",
 "a02":"cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7",
 "a06":"f30753ca175c671a3f477bc0df8dc176b9b10e2b588b23a67c6388130a4a5ec8",
 "d01-a05":"5e0534990a345aa8e33aaaba1cd7f297fab10137adbf46e76d617621c1451aab",
 "e01-e06":"e3f634f2f2825e505e84fe20f743098cc573ea62ba90ad22104da056eef7da46",
 "e02-e05":"5e862604f56df3f1db491bcd67fe6f3f14bdee80d5824e9ae9abf491480cb0d3",
 "e05-f05":"befde8e943323664f82f98db274db8d03b45637ef175266a3ff71ba12a399717",
}
GROUPS=("group39-a","group39-b","group37","a02","a06")
LIB="DuoReader/LibraryView.swift";SHELF="DuoReader/PersonalShelf.swift"
KM="DuoReader/KnowledgeMap.swift";STAR="DuoReader/StarAtlas.swift"
CHAPTER="DuoReader/ChapterSnapshotProvenance.swift";ROUTE="DuoReader/AtlasTopicSourceRoute.swift"
EXACT_CHANGED={
 LIB:"41123808dd93f635581b386c58ab7f727fdb03e8f1d2c82da339281dacbd40c3",
 SHELF:"53d208bbe85929ad1572a2c0387c4c14c0cda4df57a0b04a27c609b3267131b6",
 KM:"65d156751d99000f1974a4a358f49aeb005dcaa1629d2cd4636d4a5f2342f7f8",
 STAR:"a783338bd893861c1df7ac42bdf47c90023ac0cea47325abc50ed191eb7c7386",
 CHAPTER:"8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983",
 ROUTE:"e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2",
 "DuoReader/LibraryThreshold.swift":"36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb",
 "DuoReader/ReaderScreen.swift":"edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3",
 "DuoReader/ReadingNote.swift":"1e09ad63c9bde7b28c5544e0ba9beb859ccfa22a2038226128bcefb034fb6727",
 "DuoReader/Constellation.swift":"51921aba203258d55654a348e300331ed36e49f8d420c8e41b42e86b45e00c77",
 "DuoReader/SpreadReader.swift":"5b29b8eea056e4f0fa2cb6a8b7473de66eb6ef347a53cf7f6ea55e9026421292",
 "DuoReader/ParallelReading.swift":"4339e3a8f694630ae874eb69855206fed5f9eeb30aa01ce93ed4e2e8a96cf477",
 "DuoReader/PaperTools.swift":"eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0",
 "DuoReader/LampSettings.swift":"e5198ef70aea4133968a1df469faf0996f57fcf2eeffc541795c4222bfc24136",
}
OVERLAPS={LIB:("group39-b","group37"),SHELF:("group39-a","group39-b"),
          KM:("group39-b","group37"),STAR:("group39-a","group39-b")}
PATCHES={
 "E02":("ci/e02-original-quote-draft/exact-quote.patch","ec7b8a4138c57de5ef83f987415f6038a29c4d293342ec2ac9de2afa23a3d0c9",{KM}),
 "E05":("ci/e05-scope-caption-draft/scope-caption.patch","0fdb4bd8985d228e6f0501aa7bfda34f790ea79cd83083b22f93221ba2fbd562",{KM,STAR}),
 "F05":("ci/f05-direct-topic-source-draft/topic-source.patch","06871978866bfd5febf61b69d2b33ccb52814d33e19f50ef088e3672566ab8ba",{STAR}),
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def hashes(rows):return {n:sha(b) if b is not None else None for n,b in rows.items()}
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120,umask=0o022)
def regular(p):
    s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,"exact regular source "+str(p))
    return p.read_bytes()
def ancestry(root,ref,commit,tree):
    git(root,"merge-base","--is-ancestor",commit,ref)
    need(git(root,"rev-parse",commit+"^{tree}").decode().strip()==tree,"exact source freeze tree "+commit)
def module(root,ref,name):
    path,commit,tree,h=SOURCES[name];ancestry(root,ref,commit,tree)
    folder=path.rsplit("/",1)[0]
    need(git(root,"ls-tree","-r",ref,"--",folder)==git(root,"ls-tree","-r",commit,"--",folder),"exact frozen package scope "+name)
    files=git(root,"ls-tree","-r","--name-only",commit,"--",folder).decode().splitlines()
    for p in files:
        need(regular(root/p)==git(root,"show",ref+":"+p)==git(root,"show",commit+":"+p),"exact frozen package input "+p)
    need(sha(regular(root/path))==h,"exact pinned entrypoint "+name)
    spec=importlib.util.spec_from_file_location("integrate_"+name.replace("-","_"),root/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def exact_patch(root,ref,name):
    p,h,_=PATCHES[name];data=regular(root/p)
    need(sha(data)==h and data==git(root,"show",ref+":"+p)==git(root,"show",FREEZE+":"+p),"exact original triple patch "+name)
    return data
def delta(base,other):return {n:b for n,b in other.items() if base.get(n)!=b}
def validate_variant(name,initial,final,prior_initial,prior):
    need(set(prior)<=set(final) and set(initial)==set(final),"exact independent source scope "+name)
    need(all(initial[n]==h for n,h in prior_initial.items()),"unchanged original preimages "+name)
    need(mapsha(hashes(final))==MAPS[name],"exact independent source map "+name)
def collision_inventory(prior,variants):
    bypath={}
    for name in GROUPS:
        for n,data in delta(prior,variants[name]).items():bypath.setdefault(n,[]).append(name)
    overlaps={n:tuple(groups) for n,groups in bypath.items() if len(groups)>1}
    need(overlaps==OVERLAPS,"unexpected overlap: "+repr(overlaps))
    need(len(bypath)==len(EXACT_CHANGED) and set(bypath)==set(EXACT_CHANGED),"exact consolidated changed-path inventory")
    return bypath
def write_tree(root,rows):
    root.mkdir()
    for n,data in rows.items():
        if data is None:continue
        p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);p.chmod(0o644)
def tree_rows(root,allowed):
    inventory={str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() or p.is_symlink()}
    need(inventory<=set(allowed),"unexpected isolated patch output")
    out={}
    for n in allowed:
        p=root/n
        if n not in inventory:out[n]=None;continue
        need(stat.S_IMODE(p.lstat().st_mode)==0o644,"exact isolated product mode");out[n]=regular(p)
    return out
def apply(tree,patch,scope,reverse=False):
    names={x.split(b"\t",2)[2].decode() for x in git(tree,"apply","--numstat","-z",str(patch)).split(b"\0") if x}
    need(names==set(scope),"exact listed patch path scope")
    args=["--reverse"] if reverse else []
    git(tree,"apply",*args,"--check","--whitespace=error",str(patch));git(tree,"apply",*args,"--whitespace=error",str(patch))
def triple(root,ref,km0,star0,a,b,c,pair_02_05,pair_05_05):
    # Real original patches: six forward orders, exact intermediate
    # standalone/pair postimages and six complete inverse orders.
    before={KM:km0,STAR:star0}
    def expected(used):
        km=(pair_02_05[KM] if {"E02","E05"}<=used else c[KM] if "E02" in used else b[KM] if "E05" in used else km0)
        star=(pair_05_05[STAR] if {"E05","F05"}<=used else b[STAR] if "E05" in used else a[STAR] if "F05" in used else star0)
        return {KM:km,STAR:star}
    all_orders=[]
    for order in itertools.permutations(PATCHES):
        with tempfile.TemporaryDirectory(prefix="consolidated-triple-") as folder:
            top=Path(folder);tree=top/"tree";write_tree(tree,before);paths={}
            for n in order:
                paths[n]=top/(n+".patch");paths[n].write_bytes(exact_patch(root,ref,n))
            used=set()
            for n in order:
                apply(tree,paths[n],PATCHES[n][2]);used.add(n)
                need(tree_rows(tree,before)==expected(used),"exact triple intermediate "+repr(order)+"/"+n)
            complete=tree_rows(tree,before)
            need(complete=={KM:pair_02_05[KM],STAR:pair_05_05[STAR]},"exact triple composite postimages")
            for n in reversed(order):
                apply(tree,paths[n],PATCHES[n][2],reverse=True);used.remove(n)
                need(tree_rows(tree,before)==expected(used),"exact triple partial reversal "+repr(order)+"/"+n)
            need(tree_rows(tree,before)==before,"exact triple reverse baseline")
            all_orders.append(list(order))
    need(a[ROUTE]==pair_05_05[ROUTE],"exact unchanged F05 helper")
    return all_orders
def region(raw,start,end):
    need(raw.count(start)==1 and raw.count(end)==1 and raw.index(start)<raw.index(end),"exact semantic boundary "+repr(start))
    return raw[raw.index(start):raw.index(end)]
def semantic_checks(root,ref,g,prior,variants,combined,km0):
    # Source composition claims only: actual API/callback boundaries and
    # independently reviewed exact behavior are kept byte-exact.
    km=combined[KM];star=combined[STAR];e02=variants["group37"][KM];e05=variants["group39-b"][KM]
    scope_start=b"    // Scope text describes evidence";scope_end=b"    private static func edges("
    quote_start=b"    // Verify against the unchanged full page";quote_end=b"    /// Respect Chinese sentence endings"
    need(region(km,scope_start,scope_end)==region(e05,scope_start,scope_end),"exact E05 scope independent methods")
    need(region(km,quote_start,quote_end)==region(e02,quote_start,quote_end),"exact E02 literal quote admission")
    need(region(km,b"        func quote(for term:",b"    struct Topic:")==region(km0,b"        func quote(for term:",b"    struct Topic:"),"shared quote(for:) dispatcher unchanged")
    need(region(km,b"    struct Topic: ",b"    struct Link:")==region(km0,b"    struct Topic: ",b"    struct Link:"),"topic source identities unchanged")
    need(b"KnowledgeMap.offersWholeBook(sources)" in star and b"graph.scopeCaption(sources, whole: whole)" in star and
         b"request.resolve(address, in: graph.topics[selection], root: topicFilter)" in star and b".id(topicSourceRecheck)" in star,
         "exact E05 caption and F05 current topic/address route")
    helper=combined[ROUTE]
    need(b"root == currentRoot" in helper and b"Set(current.sources.map(\\.address)).count == current.sources.count" in helper and
         b"current.sources.firstIndex(where: { $0.address == address })" in helper and b"fixedSourceOriginal" not in helper and b"scopeCaption" not in helper,
         "F05 source identity independent of E02 original/E05 caption")
    # A08 direct entry still owns same editor interface; E04 changes only
    # private decorative policy. PaperMargin and brightness storage unchanged
    # at callers; independent exact fixtures remain untouched.
    reader="DuoReader/ReaderScreen.swift";note="DuoReader/ReadingNote.swift";paper="DuoReader/PaperTools.swift"
    constellation="DuoReader/Constellation.swift";lamp="DuoReader/LampSettings.swift";parallel="DuoReader/ParallelReading.swift"
    note0=prior.get(note) or g.blob(root,ref,note)
    need(region(combined[note],b"    init(title:",b"    var body:")==region(note0,b"    init(title:",b"    var body:"),"exact ReadingNote initializer shared by A08/E04")
    need(region(combined[note],"                    Button(\"保存\")".encode(),b"            .confirmationDialog")==region(note0,"                    Button(\"保存\")".encode(),b"            .confirmationDialog"),"exact note save callback")
    need(b"private func enterComparisonNotes()" in combined[reader] and b"writingPage = anchor" in combined[reader] and
         region(combined[reader],b"    private func editor(",b"    private func returnToShelf(")==region(prior[reader],b"    private func editor(",b"    private func returnToShelf("),"A08 exact direct entry uses unchanged editor")
    c0=prior.get(constellation) or g.blob(root,ref,constellation)
    need(region(combined[constellation],b"struct Constellation:",b"    @Environment(")==region(c0,b"struct Constellation:",b"    @Environment("),"E04 graph view interface unchanged")
    need(region(combined[paper],b"struct PaperMargin:",b'    @AppStorage("reader.marginHint.v1")')==region(prior[paper],b"struct PaperMargin:",b'    @AppStorage("reader.marginHint.v1")'),"A02 existing tool margin interface unchanged")
    need(b'@AppStorage("desk.quiet")' in combined[note] and b'@AppStorage("desk.quiet")' in combined[constellation] and
         b'@AppStorage("desk.dim")' in combined[lamp] and b'@AppStorage("desk.dim")' in combined[reader] and
         b"PaperBrightnessPrecision.step(dim" in combined[lamp] and b"PaperBrightnessPrecision" not in combined[parallel],
         "separate quiet and paper brightness/listening contracts")
    return ["E02 literal quote and E05 scope blocks exact","F05 exact address route independent of caption/quote","A08/E04 note initializer/save/editor unchanged","A02 tool margin interface unchanged","E04 quiet, A06 brightness and C listening remain separate"]
def make_patch(before,after):
    need(set(before)==set(after)==set(EXACT_CHANGED),"exact reversible changed path scope")
    chunks=[]
    for n in sorted(before):
        a=before[n];b=after[n]
        need(a!=b and b is not None and b.endswith(b"\n") and (a is None or a.endswith(b"\n")),"exact newline-terminated source recipe")
        need(b"\0" not in b and (a is None or b"\0" not in a),"text-only recipe")
        if a is None:chunks.append(f"diff --git a/{n} b/{n}\nnew file mode 100644\n".encode())
        chunks.extend(difflib.diff_bytes(difflib.unified_diff,[] if a is None else a.splitlines(keepends=True),b.splitlines(keepends=True),
                     fromfile=b"/dev/null" if a is None else ("a/"+n).encode(),tofile=("b/"+n).encode()))
    return b"".join(chunks)
def reverse_recipe(before,after,patch):
    with tempfile.TemporaryDirectory(prefix="consolidated-recipe-") as folder:
        top=Path(folder);tree=top/"tree";write_tree(tree,before);p=top/"integration.patch";p.write_bytes(patch)
        apply(tree,p,before);need(tree_rows(tree,before)==after,"exact consolidated forward recipe")
        apply(tree,p,before,reverse=True);need(tree_rows(tree,before)==before,"exact consolidated inverse recipe")
        apply(tree,p,before);need(tree_rows(tree,before)==after,"exact consolidated recipe reapply")
def derive(root,ref):
    root=Path(root).resolve();need(re.fullmatch("[0-9a-f]{40}",ref) is not None and git(root,"rev-parse","HEAD").decode().strip()==ref,"exact real source ref")
    ancestry(root,ref,FREEZE,TREE);ancestry(root,ref,ACTUAL,ACTUAL_TREE)
    need(not git(root,"diff","--name-only",FORMAL,ref,"--",*SCOPE),"formal product history changed")
    need(not git(root,"diff","--name-only",ref,"--",*SCOPE) and not git(root,"ls-files","--others","--exclude-standard","--",*SCOPE),"clean formal scope required; no prepared product checkout")
    saved=Path.cwd()
    try:
        os.chdir(root)
        mods={name:module(root,ref,name) for name in SOURCES}
        _,_,_,_,_,previous,_,prior_map,g,_,_=mods["base"].load(root,ref)
        prior_initial,prior=previous.reconstruct(root,ref)
        need(len(prior_initial)==len(prior)==36 and hashes(prior)==prior_map and mapsha(prior_map)==PRIOR_MAP,"exact actually compiled36 baseline")
        variants={};initials={}
        for name in GROUPS:
            if name=="group39-b":
                # Official corrected host dependency adapter reuses exactly
                # the old product map and verifies complete source closure.
                _,ctx,_=mods[name].load(root,ref,"group39-b")
                follow=ctx[3]
            else:follow=mods[name].load(root,ref)[3]
            initial,final=follow.reconstruct(root,ref)
            validate_variant(name,initial,final,prior_initial,prior)
            initials[name]=initial;variants[name]=final
        bypath=collision_inventory(prior,variants)
        # Every independent original map has run its original exact reversible
        # source validation above, including group37 corrected host closure.
        # E06 dependency source declaration is checked without any host/ZIP run.
        mods["e06-dependency"].load(root,ref)
        _,i1,p1,_=mods["d01-a05"].load(root,ref)
        _,follow,_,expected,_=mods["e01-e06"].load(root,ref);i2,p2=follow.reconstruct(root,ref)
        need(hashes(p2)==expected,"exact E01/E06 pair declared map")
        _,i3,p3,_=mods["e02-e05"].load(root,ref)
        m4,i4,p4,_,_=mods["e05-f05"].load(root,ref)
        # This source-only pair exports its new-path preimages separately
        # rather than extending its old initial map. Bind both explicitly.
        need(i4==prior_initial and sha(g.blob(root,ref,KM))==m4["pre"][KM] and g.blob(root,ref,ROUTE,True) is None,
             "exact E05/F05 new-path preimages")
        i4={**i4,KM:m4["pre"][KM],ROUTE:None}
        for n,i,v in (("d01-a05",i1,p1),("e01-e06",i2,p2),("e02-e05",i3,p3),("e05-f05",i4,p4)):
            validate_variant(n,i,v,prior_initial,prior)
        pairs={LIB:("d01-a05",p1),SHELF:("e01-e06",p2),KM:("e02-e05",p3),STAR:("e05-f05",p4)}
        a=variants["group39-a"];b=variants["group39-b"];c=variants["group37"]
        need(delta(prior,p1).keys()=={LIB} and delta(prior,p2).keys()=={SHELF,CHAPTER}
             and delta(prior,p3).keys()=={KM,STAR} and delta(prior,p4).keys()=={KM,STAR,ROUTE},
             "exact known pair delta inventory")
        need(p2[CHAPTER]==a[CHAPTER] and p3[STAR]==b[STAR] and p4[KM]==b[KM] and p4[ROUTE]==a[ROUTE],
             "unchanged nonoverlap pair bytes equal own standalone path")
        km0=g.blob(root,ref,KM)
        orders=triple(root,ref,km0,prior[STAR],a,b,c,p3,p4)
        combined=dict(prior)
        for n,owners in bypath.items():
            if len(owners)==1:combined[n]=variants[owners[0]][n]
            else:combined[n]=pairs[n][1][n]
        need(len(combined)==42 and hashes(delta(prior,combined))==EXACT_CHANGED and len(set(prior)&set(combined)-set(EXACT_CHANGED))==28 and mapsha(hashes(combined))==FINAL_MAP,"exact canonical consolidated42 scope")
        need(set(n for n in combined if n.startswith("DuoReaderUITests/"))==set(n for n in prior if n.startswith("DuoReaderUITests/")) and all(combined[n]==prior[n] for n in prior if n.startswith("DuoReaderUITests/")),"no added or changed UI diagnostic")
        semantics=semantic_checks(root,ref,g,prior,variants,combined,km0)
        before={}
        for n in EXACT_CHANGED:
            if n in prior:before[n]=prior[n]
            else:
                before[n]=g.blob(root,ref,n,True)
                for name in GROUPS:
                    if n in initials[name]:need((sha(before[n]) if before[n] is not None else None)==initials[name][n],"exact introduced audit-path preimage "+n)
        need({n for n,v in before.items() if v is None}=={CHAPTER,ROUTE},"exact two genuinely new source files")
        after={n:combined[n] for n in EXACT_CHANGED}
        patch=make_patch(before,after);reverse_recipe(before,after,patch)
        report={
          "version":"CONSOLIDATED-42-FUTURE-SOURCE-1","sourceFreeze":FREEZE,"sourceTree":TREE,
          "formalBase":FORMAL,"actualBaseline":ACTUAL,"actualBaselineTree":ACTUAL_TREE,
          "priorActualMap":PRIOR_MAP,"independentSourceMaps":MAPS,
          "finalMapSHA256":mapsha(hashes(combined)),"finalMap":hashes(combined),
          "recipeBaseSHA256":hashes(before),"recipePostSHA256":hashes(after),"recipeSHA256":sha(patch),
          "overlapPairs":{n:label for n,(label,_) in pairs.items()},
          "pathCount":42,"changedPaths":14,"unchangedPriorPaths":28,
          "newAuditedPaths":sorted(set(combined)-set(prior)),"newFiles":sorted(n for n,b in before.items() if b is None),
          "tripleForwardAndReverseOrders":orders,"sourceSemanticChecks":semantics,
          "sourceOnly":True,"actualIntegratedCompile":False,"actualIntegratedUI":False,"formalMerge":False,
        }
        return report,patch
    finally:os.chdir(saved)
def bytes_manifest(report):
    return (json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,default=Path.cwd());p.add_argument("--ref",required=True);p.add_argument("--out",type=Path);a=p.parse_args()
    report,patch=derive(a.repo,a.ref)
    need(regular(HERE/"manifest.json")==bytes_manifest(report) and regular(HERE/"integration.patch")==patch,"exact committed source-only recipe")
    if a.out:
        out=a.out.resolve();root=a.repo.resolve();need(out!=root and root not in out.parents and not out.exists(),"fresh isolated recipe output outside checkout")
        out.mkdir(mode=0o700)
        for n,b in (("manifest.json",bytes_manifest(report)),("integration.patch",patch)):
            with (out/n).open("xb") as f:f.write(b)
    print("CONSOLIDATED_42_SOURCE_ONLY_OK",report["finalMapSHA256"],report["recipeSHA256"],flush=True)
if __name__=="__main__":main()
