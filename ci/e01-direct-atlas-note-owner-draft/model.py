#!/usr/bin/env python3
"""Synthetic lifecycle counterexamples. Not SwiftUI callbacks or storage tests."""
from dataclasses import dataclass

@dataclass
class Held:
    ticket: str
    ident: str
    pending: bool = False
    retired: bool = False
    outcome: str | None = None

class Owner:
    def __init__(self):
        self.session = None
        self.opening = None
        self.valid = False
        self.held = None
        self.shown = None
        self.refresh = 0
        self.refreshing = False
        self.needs_refresh = False
        self.baseline = False
        self.accepting = None
        self.revoked = []
        self.cancel_requests = []
        self.consumed = []
        self.begin_count = 0
        self.submit_count = 0

    @property
    def can_begin(self):
        return (self.session is not None and self.held is None and self.opening is None
                and not self.refreshing and not self.needs_refresh and not self.baseline)

    def enter(self, session):
        if self.session is not None:
            self.leave(self.session)
        self.session = session

    def leave(self, session):
        if session != self.session:
            return
        self.valid = False
        if self.shown:
            self.hide(*self.shown)
        self.session = None

    def start(self, session, request):
        if session != self.session or not self.can_begin:
            return False
        self.opening = (session, request)
        self.valid = True
        self.begin_count += 1
        return True

    def complete(self, session, request, ticket, ident, *, first=True, second=True,
                 row=True, route=True):
        if self.opening != (session, request):
            return False
        valid = self.valid and self.session == session and route and first and second and row
        self.valid = False
        self.opening = None
        if not valid:
            if ticket:
                self.revoked.append(ticket)
            return False
        self.held = Held(ticket, ident)
        self.shown = (session, ident)
        return True

    def submit(self, session, ident):
        h = self.held
        if (self.shown != (session, ident) or self.session != session or h is None or
                h.pending or h.retired or h.outcome is not None):
            return False
        h.pending = True
        self.submit_count += 1
        return True

    def hide(self, session, ident):
        if self.session != session or self.shown != (session, ident):
            return False
        self.shown = None
        h = self.held
        if h is None or h.ident != ident:
            return False
        if not h.retired:
            h.retired = True
            if h.pending:
                self.cancel_requests.append(h.ticket)
            elif h.outcome is None:
                self.revoked.append(h.ticket)
        if h.outcome == "committed":
            self.held = None
        return True

    def recover(self, session):
        if self.session != session or self.shown or self.held is None or self.held.pending:
            return False
        self.shown = (session, self.held.ident)
        return True

    def settled(self, ident, result):
        h = self.held
        if h is None or h.ident != ident or not h.pending or h.outcome is not None:
            return False
        h.pending = False
        h.outcome = result
        self.consumed.append((ident,result))
        if result == "uncertain":
            self.baseline = True
        self.reload()
        if result == "committed" and self.shown is None:
            self.held = None
        return True

    def close(self, session, ident):
        h = self.held
        if (self.shown != (session, ident) or self.session != session or h is None or
                h.ident != ident or h.pending):
            return False
        if not h.retired and h.outcome is None:
            self.revoked.append(h.ticket)
        self.shown = None
        self.held = None
        return True

    def reload(self, accept=None):
        self.refresh += 1
        self.needs_refresh = True
        self.refreshing = True
        self.accepting = accept
        return self.refresh

    def accept(self, session):
        if (self.session != session or not self.baseline or self.held is not None or
                self.needs_refresh or self.refreshing or self.opening is not None):
            return None
        return self.reload(accept=session)

    def finish_refresh(self, token, usable):
        if token != self.refresh:
            return False
        self.needs_refresh = not usable
        self.refreshing = False
        if (usable and self.accepting is not None and self.session == self.accepting
                and self.held is None and self.opening is None):
            self.baseline = False
        self.refresh += 1
        self.accepting = None
        return True

def normal():
    o=Owner(); o.enter("A")
    assert o.start("A","r")
    assert o.complete("A","r","t","p")
    return o

def run():
    count=0
    def check(ok):
        nonlocal count
        assert ok, f"control {count+1} failed"
        count += 1

    o=Owner()
    check(not o.start("A","r"))
    o.enter("A")
    check(o.start("A","r") and not o.start("A","other"))
    o.leave("A"); o.enter("B")
    check(not o.start("B","new") and not o.complete("A","r","t","p") and o.revoked==["t"])
    check(o.start("B","new") and o.complete("B","new","nt","np"))
    check(not o.leave("A") and o.session=="B" and o.shown==("B","np"))
    check(not o.hide("A","np") and not o.close("B","p") and o.shown==("B","np"))

    for kw in ("first","second","row","route"):
        q=Owner(); q.enter("A"); q.start("A","r")
        check(not q.complete("A","r","t","p",**{kw:False}) and q.revoked==["t"] and q.held is None)

    o=normal()
    check(o.hide("A","p") and o.revoked==["t"] and o.held.retired)
    o.enter("B")
    check(not o.can_begin and o.recover("B") and not o.submit("B","p"))
    check(not o.close("A","p") and o.close("B","p") and o.can_begin and o.revoked==["t"])

    o=normal(); check(o.submit("A","p") and not o.submit("A","p") and o.submit_count==1)
    check(o.hide("A","p") and o.cancel_requests==["t"] and not o.revoked)
    o.leave("A"); o.enter("B")
    check(not o.can_begin and not o.recover("B") and not o.close("B","p"))
    check(o.settled("p","committed") and o.held is None and o.refreshing)
    check(not o.settled("p","cancelled") and o.consumed==[("p","committed")])
    check(not o.can_begin and o.finish_refresh(o.refresh,True) and o.can_begin)

    for result in ("cancelled","rejected","uncertain"):
        o=normal(); o.submit("A","p"); o.leave("A"); o.enter("B")
        check(o.settled("p",result) and o.held is not None and not o.can_begin)
        check(o.finish_refresh(o.refresh,True) and o.recover("B") and not o.submit("B","p"))
        check(not o.close("A","p") and o.close("B","p") and (o.can_begin == (result!="uncertain")))

    o=normal(); o.submit("A","p"); o.settled("p","uncertain")
    check(o.baseline and o.accept("A") is None and o.close("A","p"))
    check(o.finish_refresh(o.refresh,False) and o.baseline and o.accept("A") is None)
    token=o.reload()
    check(o.finish_refresh(token,True) and o.baseline and not o.can_begin)
    t=o.accept("A")
    check(t is not None and o.refreshing and o.baseline)
    o.leave("A"); o.enter("B")
    check(o.finish_refresh(t,True) and o.baseline and not o.can_begin)
    t=o.accept("B")
    check(o.finish_refresh(t,True) and not o.baseline and o.can_begin and o.submit_count==1)

    o=normal(); o.submit("A","p"); o.settled("p","committed"); o.close("A","p")
    t=o.refresh; new=o.reload()
    check(not o.finish_refresh(t,True) and o.refreshing and o.needs_refresh)
    check(o.finish_refresh(new,True) and o.can_begin)
    o.start("A","new"); o.complete("A","new","nt","np")
    check(not o.settled("p","rejected") and not o.close("A","p") and o.shown==("A","np"))

    print(f"{count}/{count} synthetic owner lifecycle controls")

if __name__=="__main__":
    run()
