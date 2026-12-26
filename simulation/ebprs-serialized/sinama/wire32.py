"""32-byte research codec. No radio simulator or CAM/SCI standard encoder.
The 100 ms report ends one slot before actual transmission. The receiver gets
the notice only if the data block succeeds. Out-of-profile masks are rejected.
Standalone deterministic representation tests, not tests of packet reception.
"""
from random import Random
from itertools import product
STATES=(0,3,12,15,None)  # no decode, lower pair, upper pair, both, own TX
# Split profile: 2-bit type, 8-bit CBR, 233-bit history, 9-bit plan, 4 reserved.
# Filter profile: 8-bit tag, 8-bit CBR, 240-bit Bloom filter.
def pack(history,plan,cbr):
    if len(history)!=100 or not 0<=cbr<=255: raise ValueError()
    h=0
    for state in history:
        h=5*h+STATES.index(state)
    code=0
    if plan is not None:
        offset,c=plan
        if c not in (0,2) or not 1<=offset<=255: raise ValueError()
        code=1+2*(offset-1)+(c//2)
    z=(1<<254)|(cbr<<246)|(h<<13)|(code<<4)
    return z.to_bytes(32,'big')

def unpack(p):
    if len(p)!=32: raise ValueError()
    z=int.from_bytes(p,'big')
    code=(z>>4)&511
    h=(z>>13)&((1<<233)-1)
    if z>>254!=1 or z&15 or h>=5**100 or code==511: raise ValueError()
    plan=None if not code else (1+(code-1)//2,2*((code-1)%2))
    hist=[]
    for _ in range(100):
        h,state=divmod(h,5)
        hist.append(STATES[state])
    return hist[::-1],plan,(z>>246)&255

def pack_filter(filter30,cbr):
    if len(filter30)!=30 or not 0<=cbr<=255: raise ValueError()
    return bytes([128,cbr])+bytes(filter30)

def unpack_filter(p):
    if len(p)!=32 or p[0]!=128: raise ValueError()
    return p[2:],p[1]

def example_sdu(base190,src_xy10,extension):
    # Illustrative fixed envelope only. No assumption of a standard ETSI field.
    # Count of old 16-byte records is zero. Replace the old report area
    # with the extension and a matched traffic load. No old records retained.
    if len(base190)!=190 or len(src_xy10)!=10 or len(extension)!=32:
        raise ValueError()
    return base190+src_xy10+bytes([0])+extension+bytes(128)

def check():
    assert (5**100-1).bit_length()==233
    rng=Random(23011026)
    count=0
    def trial(h,p,c):
        nonlocal count
        buf=example_sdu(bytes(190),bytes(10),pack(h,p,c))
        assert len(buf)==361 and unpack(buf[201:233])==(h,p,c)
        count+=1
    for s in STATES: trial([s]*100,None,0)
    for i,s in product(range(100),STATES):
        hist=[None]*100
        hist[i]=s
        trial(hist,(255,2),255)
    for v in range(511):
        trial(list(STATES)*20,None if not v else (1+(v-1)//2,2*((v-1)%2)),v%256)
    for _ in range(10000):
        trial(rng.choices(STATES,k=100),(rng.randint(1,255),rng.choice((0,2))),rng.randrange(256))
    for cbr in range(256):
        bits=rng.randbytes(30)
        buf=example_sdu(bytes(190),bytes(10),pack_filter(bits,cbr))
        assert len(buf)==361 and unpack_filter(buf[201:233])==(bits,cbr)
    for bad in (bytes(32),bytes(31),((1<<254)|(511<<4)).to_bytes(32,'big'),((1<<254)|(5**100<<13)).to_bytes(32,'big'),((1<<254)|1).to_bytes(32,'big')):
        try: unpack(bad)
        except ValueError: continue
        raise AssertionError('accepted invalid data')
    print(count,'bitmap round trips, 256 filter container checks and 5 invalid input checks passed')
if __name__=='__main__':check()
