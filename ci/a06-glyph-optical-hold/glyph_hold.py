"""A06 supplementary optical hold on pre-admitted, same-clip pixel measurements."""
from statistics import median

GLYPHS=("北","河","蓝","桥")
def decide(before,after):
    """Each panel is three stable original frames by four exact glyph heights (px).

    Caller independently binds unchanged paper, dim, viewport, dynamic type,
    source identity, clip/stream, monotonic PTS and no scroll. These numbers
    can't establish those facts or measure the font's internal point size.
    """
    def valid(group):
        return (type(group) is tuple and len(group)==3 and all(
            type(row) is tuple and len(row)==4 and all(
                type(n) is int and 8<=n<=256 for n in row) for row in group))
    if not valid(before) or not valid(after):return 'HOLD'
    b=tuple(zip(*before));a=tuple(zip(*after))
    noise=max(max(col)-min(col) for col in (*b,*a))
    if noise>1:return 'HOLD'
    nominal=[(median(x),median(y)) for x,y in zip(b,a)]
    if any(lo>hi for hi,lo in nominal):return 'HOLD'
    # 24→22 nominal is 22/24, not a forced exact pixel ratio. This screen
    # must support meaningful discrimination; ambiguous evidence is HOLD.
    witnessed=sum(hi-lo>=max(2,2*noise+1) and .80<=lo/hi<=.97 for hi,lo in nominal)
    return 'DECREASE-OBSERVED' if witnessed>=3 else 'HOLD'

def self_test():
    b=((45,43,45,44),(45,44,45,44),(45,43,45,44))
    positive=((41,40,41,40),)*3
    cases=((b,positive,'DECREASE-OBSERVED'),(b,b,'HOLD'),(b,((44,42,44,43),)*3,'HOLD'),
           (b,((30,29,31,30),)*3,'HOLD'),(b,((46,40,41,40),)*3,'HOLD'),
           (b,((41,40,41,40),(45,40,41,40),(41,40,41,40)),'HOLD'),
           (b,((True,40,41,40),)*3,'HOLD'),(b,positive[:2],'HOLD'))
    for u,v,want in cases:
        assert decide(u,v)==want
    print('A06 GLYPH HOLD SYNTHETIC 8 OK; NO OPTICAL RECEIPT')
if __name__=='__main__':self_test()
