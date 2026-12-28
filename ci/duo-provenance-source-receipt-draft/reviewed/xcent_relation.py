"""Pure equality observer. Its caller must first admit actual complete owned observations."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Row:
    role: str
    owner: str               # admitted same-run/job/attempt/lease opaque binding
    artifact: str            # logical same App product including exact target instance
    configuration: str
    platform: str
    architecture: str
    seq: int                 # authenticated order, not text-list or wall clock order
    token: str               # admitted physical xcent ID or final App executable ID
    byte_id: str             # immutable byte identity, not a public result
    variant: str             # independently attributed, never just filename
    section: str = ''
    typed_dict_id: str = ''  # injective typed encoding digest from upstream strict parser

def _opaque(value):
    return type(value) is str and re.fullmatch(r'[0-9a-f]{64}', value) is not None

def observe(rows, *, owner, app_artifact, complete):
    """Return only MATCH/DIFF/UNBOUND; none authorizes anything.

    rows represents all relevant exact App events, not hand-picked rows. Its
    independent owner/observer proves completeness, same trace, no unknown
    competing role, read stability and immutable file/slice IDs before calling.
    Link/sign rows are consumed input facts anchored to executed tasks; the
    final XML row is from the separately strictly admitted final App slice.
    """
    if complete is not True or not _opaque(owner) or not _opaque(app_artifact):
        return 'UNBOUND'
    if type(rows) is not tuple or len(rows) != 5:
        return 'UNBOUND'
    roles = {}
    for r in rows:
        if type(r) is not Row or type(r.role) is not str or r.role in roles:
            return 'UNBOUND'
        if (r.owner != owner or r.artifact != app_artifact or
            (r.configuration,r.platform,r.architecture) != ('Debug','iphonesimulator','arm64') or
            any(type(s) is not str for s in (r.owner,r.artifact,r.configuration,r.platform,
                                           r.architecture,r.variant,r.section,r.typed_dict_id)) or
            type(r.seq) is not int or not 0 <= r.seq < (1 << 63) or
            not _opaque(r.token) or not _opaque(r.byte_id)):
            return 'UNBOUND'
        roles[r.role]=r
    if set(roles) != {'pack-sim','pack-signed','link','sign','final-xml'}:
        return 'UNBOUND'
    p,s,l,c,x = (roles[r] for r in ('pack-sim','pack-signed','link','sign','final-xml'))
    if len({r.seq for r in rows})!=5 or not(p.seq < l.seq < c.seq < x.seq and s.seq < c.seq):
        return 'UNBOUND'
    if (p.variant,s.variant,l.variant,c.variant,x.variant)!=('simulated','signed','simulated','signed','simulated'):
        return 'UNBOUND'
    if (p.section,s.section,l.section,c.section,x.section)!=('','','__TEXT,__entitlements','','__TEXT,__entitlements'):
        return 'UNBOUND'
    if p.token==s.token or x.token in (p.token,s.token):
        return 'UNBOUND'
    if (p.token,p.byte_id)!=(l.token,l.byte_id) or (s.token,s.byte_id)!=(c.token,c.byte_id):
        return 'UNBOUND'
    if any(r.typed_dict_id for r in (s,l,c)) or not (_opaque(p.typed_dict_id) and _opaque(x.typed_dict_id)):
        return 'UNBOUND'
    return 'MATCH' if p.typed_dict_id==x.typed_dict_id else 'DIFF'
