from pathlib import Path
import hashlib,sysconfig
root=Path(__file__).resolve().parent
pins={'control/deadline.py':'128fb86e7a97e3914ec18216e8f2fc1f0ce0055f698126275387e4db1f830939','control/test_deadline.py':'483bfdbef420ff9907cc8f4758af7ad51c732d3310fd65554eca6493eb264323'}
for name,digest in pins.items():
 p=root/name
 assert p.resolve()==p and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==digest,name
for p in (root/'replay.py', root/'test_replay.py'):
 compile(p.read_bytes(),str(p),'exec')
print('PDF_REPLAY_PORTABLE_STATIC_OK',sysconfig.get_platform())
