#!/usr/bin/env python3
"""Verify exact dormant TXT rejection sources and donor recipes; never builds."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
def check(path,digest):
    b=path.read_bytes()
    if sha(b)!=digest: raise ValueError(str(path)+" digest")
    return b
def swap(raw,old,new):
    if raw.count(old)!=1:raise ValueError("exact donor replacement")
    return raw.replace(old,new)
check(root/"DuoReader/ImportedBook.swift","b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f")
check(root/"DuoReader/CollectionStore.swift","3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d")
check(root/"ci/d09-txt-same-bytes-alias-draft/FilesSameBytesAliasTests.swift","7f630d5766d4182c12094b71b58aaef3bd4dbadab88b1aceb3b3ece18cc7efe1")
check(root/"ci/d09-txt-same-bytes-alias-draft/test_alias.py","11bf2a06c4796888817adb8885608b8c52899a9406b00dcb4270e3c532f96ff0")
donor=check(root/"ci/d09/Donor/Courier.swift","e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0")
project=check(root/"ci/d09/Donor/project.yml","eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157")
check(here/"FilesRejectedTXTTests.swift","c2427693c14eafb053e5d25ce38122b72a9890411a95dabea070643ab9bafb38")
check(here/"test_rejection.py","e3d664de39a5535aeb8c7c4970a891c441009cd8b7df6630c7e204b5ff34db5f")
import re
payload=re.findall(rb"(?m)^private let payload = .+$",donor)
filename=re.findall(rb"(?m)^private let filename = .+$",donor)
if len(payload)!=1 or filename!=[b'private let filename = "OrbitHarbor.txt"']:raise ValueError("source recipe")
for name,line,target in [(b"OrbitInvalidUTF8.txt",b"private let payload = Data([0x41, 0xc3, 0x28, 0x0a])","8083f8c0911572d90accad8fdc52b0c23b71303c02b21f3aa36c0e10d3329459"),(b"OrbitBlankTXT.txt",br'private let payload = Data(" \t\r\n \n".utf8)',"c894cf0f73e0bfcad3423da9b852fb8594b90b30d49abb0ec869b4b9d8fee06f")]:
    edited=swap(swap(donor,payload[0],line),filename[0],b'private let filename = "'+name+b'"')
    if sha(edited)!=target:raise ValueError("donor postimage")
for suffix,digest in [(b"original","f6d7fae54630fc0275d4e538d7826ecf78d92a7d77e215609add5c3732c22904"),(b"invalid","829f1c67575491ced5b0097e51a96f00ba5132c1a57e0bc0531c2972a21dd76c"),(b"blank","cc1e6fbc00903146fe27906d99c028958fd6316d1331ea4f9f4a88057e9bf89f")]:
    if sha(swap(project,b"com.jin.orbitcourier",b"com.jin.duoreject."+suffix))!=digest:raise ValueError("project postimage")
print("Exact source and donor recipes verified; no Swift/App/native")
