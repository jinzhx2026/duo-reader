"""Bounded read-only JSON parser and target identifiers."""
import json
RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
DT='com.apple.CoreSimulator.SimDeviceType.iPhone-Duo'
MODEL='iPhone19,4'
class Blocked(ValueError):pass
class TimedOut(TimeoutError):pass
def need(x):
 if not x:raise Blocked()
def obj(raw):
 need(type(raw) is bytes and 0<len(raw)<=1<<20)
 def pairs(rows):
  x={}
  for k,v in rows:need(k not in x);x[k]=v
  return x
 def invalid(_):raise Blocked()
 try:return json.loads(raw.decode('utf8'),object_pairs_hook=pairs,parse_constant=invalid)
 except (ValueError,UnicodeError,RecursionError):raise Blocked() from None
