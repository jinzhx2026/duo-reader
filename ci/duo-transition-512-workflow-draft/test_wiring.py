"""Exact prior test suite, bounded512 and successor checks only; no native execution."""
import sys
from pathlib import Path
import build_wiring as wrapper
parent=sys.argv[sys.argv.index('--parent')+1]
w=wrapper.old_module(parent)
old=wrapper.OLD_DIR+'/test_wiring.py'
raw=wrapper.git('show',parent+':'+old)
wrapper.need(wrapper.sha(raw)=='a8adcf1533d9330429de372d67c7ca096ec24a59c1d3c72cf4c41f650eea21e1','exact original test')
text=raw.decode()
text=wrapper.once(text,'import build_wiring as w','')
text=wrapper.once(text,'assert w.fetch_depth([1,127])==128 and w.fetch_depth([1,128])==256','assert w.fetch_depth([1,127,128,256,511])==512')
text=wrapper.once(text,'assert w.fetch_depth([255])==256','assert w.fetch_depth([255])==512')
text=wrapper.once(text,'reject_depth([256]);','reject_depth([512]);')
text=wrapper.once(text,'wrong exact baseline distance accepted")','wrong exact baseline distance accepted")\n        if max(distances.values())>=256:\n            short=Path(d)/"depth256"\n            shallow_checkout(dest,short,exact,256)\n            reject_input(shell,short,"insufficient depth256 accepted")')
text=wrapper.once(text,'        depth,distances=w.ancestor_plan(a.parent)','        depth,distances=w.ancestor_plan(a.parent)\n        import os\n        os.chdir(dest)\n        try:wrapper.verify(a.parent,exact)\n        finally:os.chdir(repo)')
# Ensure test generator negative controls also exercise successor's prior path/inventory checks.
text=wrapper.once(text,'        w.build(parent,out)','        wrapper.build(parent,out)')
exec(compile(text,old,'exec'),globals())
