"""Exact source-only follow-up of the Markdown synthetic milestone host."""
from hashlib import sha256
HOST='6897bf6ed6c90803e7b27b3abbba362d5805a4d6aa0eea4eacbe10b96739d066'
FIX='3aff5fea43738d2078159fdb72aa1902b2ca12ac47500640369016174cdbadeb'
PHASE="dbbaa02c2feefc14167493aead3daf8661d17f7e8bf88ac57a3214438e043029"
ARCHIVE_POST='6837537b89cd5d8e3359ffb3ae68bc6a1a851f99358cb3892d4065c20cfe1c10'
FIXTURE_POST='ec21b72ab4465cc1793b33ccb1057dc6775c42076c30d3b563cc9d04a6d60747'
def sha(v):return sha256(v).hexdigest()
def need(x):
 if not x:raise ValueError("exact no-follow diagnostic")
def bind(raw,phase,guard):
 need(sha(phase)==PHASE and sha(guard)==FIX)
 import types
 fix=types.ModuleType("nofollow");exec(compile(guard,"<pinned-nofollow>","exec"),fix.__dict__)
 md=types.ModuleType("milestones");exec(compile(phase,"<pinned-milestones>","exec"),md.__dict__)
 need(sha(raw)==fix.FIXTURE)
 s=md.derive(raw).decode()
 for old,new in (
    ("import CryptoKit\n","import CryptoKit\nimport Darwin\n"),
    (fix.BEFORE,fix.AFTER),
    ('        rejected { try restore() }\n        let targetAfterFailure',
     '        FileHandle.standardOutput.write(Data("MD_FIXTURE link-ready\\n".utf8))\n'
     '        rejected { try restore() }\n'
     '        FileHandle.standardOutput.write(Data("MD_FIXTURE link-rejected\\n".utf8))\n'
     '        let targetAfterFailure'),
    ('        FileHandle.standardOutput.write(Data("MD_FIXTURE symlink-rejected\\n".utf8))',
     '        FileHandle.standardOutput.write(Data("MD_FIXTURE direct-restored\\n".utf8))\n'
     '        FileHandle.standardOutput.write(Data("MD_FIXTURE symlink-rejected\\n".utf8))'),
 ):
  need(s.count(old)==1);s=s.replace(old,new,1)
 return s.encode()
def transform(host,phase,guard):
 need(sha(host)==HOST and sha(phase)==PHASE and sha(guard)==FIX)
 s=host.decode();anchor="def host(source,work,deadline):\n"
 injected=("nofollow=types.ModuleType('exact_nofollow')\n"
          +"exec(compile("+repr(guard.decode())+",'exact_nofollow.py','exec'),nofollow.__dict__)\n"
          +"def bind_fixture(raw):\n"
          +" p=fixture_phase.derive(raw).decode()\n"
          +" edits=(('import CryptoKit\\n','import CryptoKit\\nimport Darwin\\n'),(nofollow.BEFORE,nofollow.AFTER),\n"
          +" ('        rejected { try restore() }\\n        let targetAfterFailure','        FileHandle.standardOutput.write(Data(\"MD_FIXTURE link-ready\\\\n\".utf8))\\n        rejected { try restore() }\\n        FileHandle.standardOutput.write(Data(\"MD_FIXTURE link-rejected\\\\n\".utf8))\\n        let targetAfterFailure'),\n"
          +" ('        FileHandle.standardOutput.write(Data(\"MD_FIXTURE symlink-rejected\\\\n\".utf8))','        FileHandle.standardOutput.write(Data(\"MD_FIXTURE direct-restored\\\\n\".utf8))\\n        FileHandle.standardOutput.write(Data(\"MD_FIXTURE symlink-rejected\\\\n\".utf8))'))\n"
          +" for a,b in edits:\n  need(p.count(a)==1);p=p.replace(a,b,1)\n"
          +" return p.encode()\n"
          +"fixture_phase.NAMES=fixture_phase.NAMES[:-1]+('link-ready','link-rejected','direct-restored','symlink-rejected')\n")
 edits=[
    (anchor,injected+anchor),
    ("  fixed_fixture=fixture_phase.derive((source/'MarkdownRecoveryChecks.swift').read_bytes())",
     "  fixed_archive=nofollow.archive((source/'MarkdownArchive.swift').read_bytes())\n"
     "  need(hashlib.sha256(fixed_archive).hexdigest()=="+repr(ARCHIVE_POST)+")\n"
     "  archive=work/'MarkdownArchive.swift'\n"
     "  with archive.open('xb') as f:f.write(fixed_archive)\n"
     "  fixed_fixture=bind_fixture((source/'MarkdownRecoveryChecks.swift').read_bytes())"),
    ("c4bf7008a0a8fbe3cfb36482d1a313b4f09a6c2a4dbaf04e0b4cf27882ec856e",FIXTURE_POST),
    ("str(fixture if n=='MarkdownRecoveryChecks.swift' else source/n)",
     "str(fixture if n=='MarkdownRecoveryChecks.swift' else archive if n=='MarkdownArchive.swift' else source/n)"),
    ("  need(fixture.read_bytes()==fixed_fixture)\n","  need(fixture.read_bytes()==fixed_fixture and archive.read_bytes()==fixed_archive)\n"),
 ]
 new=s
 for a,b in edits:
  need(new.count(a)==(2 if a.startswith("  need(fixture.read_bytes") else 1));new=new.replace(a,b)
 rev=new
 for a,b in reversed(edits):rev=rev.replace(b,a)
 need(rev==s)
 compile(new,"nofollow-host.py","exec")
 return new.encode()
