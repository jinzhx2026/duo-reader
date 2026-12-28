"""Strict in-process subset for an owned XcodeGen PBX status-only audit."""
import re
MAX_BYTES=4<<20
MAX_NODES=150_000
TOKEN=re.compile(r'''\s+|/\*[^*]*\*+(?:[^/*][^*]*\*+)*/|//[^\n]*|[{}()=;,]|"(?:[^"\\\r\n]|\\["\\tnr])*"|[A-Za-z0-9_./$+<>:@*\-]+''')

class BadGraph(ValueError): pass
def need(ok):
    if not ok: raise BadGraph("unsupported or noncanonical PBX input")

def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES)
    try: text=raw.decode("utf-8","strict")
    except UnicodeError as e: raise BadGraph("encoding") from e
    tokens=[]; i=0
    while i<len(text):
        match=TOKEN.match(text,i);need(match is not None)
        t=match.group()
        need(not t.startswith("/*") or t.endswith("*/"))
        if not(t.isspace() or t.startswith(("/*","//"))):
            tokens.append(t);need(len(tokens)<=MAX_NODES)
        i=match.end()
    pos=0
    def peek(): return tokens[pos] if pos<len(tokens) else ""
    def take():
        nonlocal pos
        t=peek();need(bool(t));pos+=1;return t
    def string(t):
        need(t not in ("{","}","(",")","=",";",","))
        if not t.startswith('"'):return t
        esc={'"':'"','\\':'\\','t':'\t','n':'\n','r':'\r'}
        return re.sub(r'\\(["\\tnr])',lambda m:esc[m[1]],t[1:-1])
    def read(depth):
        need(depth<=40)
        t=take()
        if t=="{":
            value={}
            while peek()!="}":
                key=string(take());need(key not in value);need(take()=="=")
                value[key]=read(depth+1);need(take()==";")
            take();return value
        if t=="(":
            value=[]
            while peek()!=")":
                value.append(read(depth+1))
                if peek()==")":break
                need(take()==",")
            take();return value
        return string(t)
    doc=read(0);need(type(doc) is dict and pos==len(tokens))
    return doc
