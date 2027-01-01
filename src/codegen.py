import random
import string
import secrets
from crypto import CHACHA_CONST, CHACHA_ROUNDS, MASK32

WEAK_VERSION = "2.5"
WEAK_REPO_URL = "https://github.com/Melodieshusband/Weak-Lua-Obfuscator"

_used_names = set()
_name_rng = None

_CONFUSABLES = ["l", "I", "O", "o", "0", "1"]
_LUA_KEYWORDS = {
    'and','break','continue','do','else','elseif','end','false','for','function',
    'if','in','local','nil','not','or','repeat','return','then','true',
    'until','while',
}

def reset_names():
    global _used_names, _name_rng
    _used_names = set()
    _name_rng = random.Random(secrets.randbits(128))

def gen_name(rng=None):
    r = rng or _name_rng or random
    while True:
        length = r.randint(3, 5)
        first = r.choice(string.ascii_letters + "_")
        rest = "".join(r.choice(_CONFUSABLES) for _ in range(length - 1))
        name = first + rest
        if name not in _used_names and name not in _LUA_KEYWORDS:
            _used_names.add(name)
            return name

def loader_expr():
    """Lua expression that evaluates to a string->function loader.

    Garry's Mod does not expose loadstring/load to Lua; it provides
    CompileString(code, identifier, handleError) instead. Prefer that when it
    exists, fall back to loadstring/load everywhere else. The CompileString
    wrapper raises on syntax errors so callers that test for a failed compile
    keep working.
    """
    return (
        "((type(CompileString)=='function') and function(s,n) "
        "local f,e=CompileString(s,n or '=(obf)',false) "
        "if type(f)~='function' then error(e or '',0) end "
        "return f end) or loadstring or load"
    )

DEFLATE_LEN_BASE = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258]
DEFLATE_LEN_EXTRA = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0]
DEFLATE_DIST_BASE = [1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577]
DEFLATE_DIST_EXTRA = [0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13]
DEFLATE_CLEN_ORDER = [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15]

def deflate_tables_blob():
    segs = [DEFLATE_LEN_BASE, DEFLATE_LEN_EXTRA, DEFLATE_DIST_BASE, DEFLATE_DIST_EXTRA, DEFLATE_CLEN_ORDER]
    return ";".join(",".join(str(v) for v in seg) for seg in segs)

_SHA256_K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]
_SHA256_H = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]


def build_sha256_hmac_runtime(target="luau"):
    band_fn = gen_name()
    bor_fn = gen_name()
    bxor_fn = gen_name()
    lshift_fn = gen_name()
    rshift_fn = gen_name()

    if target in ("lua53", "lua54", "lua55", "fivem"):
        header_defs = (
            f"local function {band_fn}(a,b) return a&b end "
            f"local function {bor_fn}(a,b) return a|b end "
            f"local function {bxor_fn}(a,b) return a~b end "
            f"local function {lshift_fn}(a,b) return (a<<b)&4294967295 end "
            f"local function {rshift_fn}(a,b) return (a&4294967295)>>b end "
        )
    elif target in ("luajit", "glua"):
        header_defs = (
            f"local {band_fn},{bor_fn},{bxor_fn},{lshift_fn},{rshift_fn}="
            f"bit.band,bit.bor,bit.bxor,bit.lshift,bit.rshift "
        )
    elif target == "lua51":
        header_defs = (
            f"local function {band_fn}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 and b>0 do if a%2==1 and b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bor_fn}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 or b>0 do if a%2==1 or b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bxor_fn}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 or b>0 do local ab,bb=a%2,b%2 if ab~=bb then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {lshift_fn}(a,b) return ((a%4294967296)*(2^b))%4294967296 end "
            f"local function {rshift_fn}(a,b) return math.floor((a%4294967296)/(2^b)) end "
        )
    else:
        header_defs = (
            f"local {band_fn},{bor_fn},{bxor_fn},{lshift_fn},{rshift_fn}="
            f"bit32.band,bit32.bor,bit32.bxor,bit32.lshift,bit32.rshift "
        )

    rrot_fn = gen_name()
    header_defs += f"local function {rrot_fn}(x,n) return {bor_fn}({rshift_fn}(x,n),{lshift_fn}(x,32-n)) end "

    ch_fn = gen_name()
    maj_fn = gen_name()
    bs0_fn = gen_name()
    bs1_fn = gen_name()
    ls0_fn = gen_name()
    ls1_fn = gen_name()
    header_defs += (
        f"local function {ch_fn}(x,y,z) return {bxor_fn}({band_fn}(x,y),{band_fn}(4294967295-x,z)) end "
        f"local function {maj_fn}(x,y,z) return {bxor_fn}({bxor_fn}({band_fn}(x,y),{band_fn}(x,z)),{band_fn}(y,z)) end "
        f"local function {bs0_fn}(x) return {bxor_fn}({bxor_fn}({rrot_fn}(x,2),{rrot_fn}(x,13)),{rrot_fn}(x,22)) end "
        f"local function {bs1_fn}(x) return {bxor_fn}({bxor_fn}({rrot_fn}(x,6),{rrot_fn}(x,11)),{rrot_fn}(x,25)) end "
        f"local function {ls0_fn}(x) return {bxor_fn}({bxor_fn}({rrot_fn}(x,7),{rrot_fn}(x,18)),{rshift_fn}(x,3)) end "
        f"local function {ls1_fn}(x) return {bxor_fn}({bxor_fn}({rrot_fn}(x,17),{rrot_fn}(x,19)),{rshift_fn}(x,10)) end "
    )

    kt_v = gen_name()
    header_defs += f"local {kt_v}={{{','.join(str(v) for v in _SHA256_K)}}} "

    sha_fn = gen_name()
    msg_v = gen_name(); ml_v = gen_name(); padded_v = gen_name(); i_v = gen_name()
    bl_v = gen_name(); hi_v = gen_name(); lo_v = gen_name(); h_v = gen_name()
    chunk_v = gen_name(); w_v = gen_name(); j_v = gen_name()
    a_v = gen_name(); b_v = gen_name(); c_v = gen_name(); d_v = gen_name()
    e_v = gen_name(); f_v = gen_name(); g_v = gen_name(); hh_v = gen_name()
    t1_v = gen_name(); t2_v = gen_name(); outb_v = gen_name(); hv_v = gen_name()

    header_defs += (
        f"local function {sha_fn}({msg_v}) "
        f"local {ml_v}=#{msg_v} "
        f"local {padded_v}={{}} "
        f"for {i_v}=1,{ml_v} do {padded_v}[{i_v}]={msg_v}[{i_v}] end "
        f"{padded_v}[#{padded_v}+1]=128 "
        f"while (#{padded_v}%64)~=56 do {padded_v}[#{padded_v}+1]=0 end "
        f"local {bl_v}={ml_v}*8 "
        f"local {hi_v}=math.floor({bl_v}/4294967296) "
        f"local {lo_v}={bl_v}%4294967296 "
        f"for {i_v}=3,0,-1 do {padded_v}[#{padded_v}+1]={rshift_fn}({hi_v},{i_v}*8)%256 end "
        f"for {i_v}=3,0,-1 do {padded_v}[#{padded_v}+1]={rshift_fn}({lo_v},{i_v}*8)%256 end "
        f"local {h_v}={{{','.join(str(v) for v in _SHA256_H)}}} "
        f"for {chunk_v}=1,#{padded_v},64 do "
        f"local {w_v}={{}} "
        f"for {i_v}=0,15 do "
        f"local {j_v}={chunk_v}+{i_v}*4 "
        f"{w_v}[{i_v}+1]={padded_v}[{j_v}]*16777216+{padded_v}[{j_v}+1]*65536+{padded_v}[{j_v}+2]*256+{padded_v}[{j_v}+3] "
        f"end "
        f"for {i_v}=17,64 do "
        f"{w_v}[{i_v}]=({ls1_fn}({w_v}[{i_v}-2])+{w_v}[{i_v}-7]+{ls0_fn}({w_v}[{i_v}-15])+{w_v}[{i_v}-16])%4294967296 "
        f"end "
        f"local {a_v},{b_v},{c_v},{d_v},{e_v},{f_v},{g_v},{hh_v}={h_v}[1],{h_v}[2],{h_v}[3],{h_v}[4],{h_v}[5],{h_v}[6],{h_v}[7],{h_v}[8] "
        f"for {i_v}=1,64 do "
        f"local {t1_v}=({hh_v}+{bs1_fn}({e_v})+{ch_fn}({e_v},{f_v},{g_v})+{kt_v}[{i_v}]+{w_v}[{i_v}])%4294967296 "
        f"local {t2_v}=({bs0_fn}({a_v})+{maj_fn}({a_v},{b_v},{c_v}))%4294967296 "
        f"{hh_v}={g_v} {g_v}={f_v} {f_v}={e_v} {e_v}=({d_v}+{t1_v})%4294967296 "
        f"{d_v}={c_v} {c_v}={b_v} {b_v}={a_v} {a_v}=({t1_v}+{t2_v})%4294967296 "
        f"end "
        f"{h_v}[1]=({h_v}[1]+{a_v})%4294967296 {h_v}[2]=({h_v}[2]+{b_v})%4294967296 "
        f"{h_v}[3]=({h_v}[3]+{c_v})%4294967296 {h_v}[4]=({h_v}[4]+{d_v})%4294967296 "
        f"{h_v}[5]=({h_v}[5]+{e_v})%4294967296 {h_v}[6]=({h_v}[6]+{f_v})%4294967296 "
        f"{h_v}[7]=({h_v}[7]+{g_v})%4294967296 {h_v}[8]=({h_v}[8]+{hh_v})%4294967296 "
        f"end "
        f"local {outb_v}={{}} "
        f"for {i_v}=1,8 do "
        f"local {hv_v}={h_v}[{i_v}] "
        f"{outb_v}[#{outb_v}+1]={rshift_fn}({hv_v},24)%256 "
        f"{outb_v}[#{outb_v}+1]={rshift_fn}({hv_v},16)%256 "
        f"{outb_v}[#{outb_v}+1]={rshift_fn}({hv_v},8)%256 "
        f"{outb_v}[#{outb_v}+1]={hv_v}%256 "
        f"end "
        f"return {outb_v} "
        f"end "
    )

    hmac_fn = gen_name()
    key_v = gen_name(); hmsg_v = gen_name(); kb_v = gen_name(); hi2_v = gen_name()
    ip_v = gen_name(); op_v = gen_name(); inner_v = gen_name(); outer_v = gen_name(); cat_v = gen_name()
    header_defs += (
        f"function {hmac_fn}({key_v},{hmsg_v}) "
        f"local {kb_v}={{}} "
        f"for {hi2_v}=1,64 do {kb_v}[{hi2_v}]={key_v}[{hi2_v}] or 0 end "
        f"local {ip_v}={{}} local {op_v}={{}} "
        f"for {hi2_v}=1,64 do {ip_v}[{hi2_v}]={bxor_fn}({kb_v}[{hi2_v}],54) {op_v}[{hi2_v}]={bxor_fn}({kb_v}[{hi2_v}],92) end "
        f"local {cat_v}={{}} "
        f"for {hi2_v}=1,64 do {cat_v}[{hi2_v}]={ip_v}[{hi2_v}] end "
        f"for {hi2_v}=1,#{hmsg_v} do {cat_v}[64+{hi2_v}]={hmsg_v}[{hi2_v}] end "
        f"local {inner_v}={sha_fn}({cat_v}) "
        f"local {outer_v}={{}} "
        f"for {hi2_v}=1,64 do {outer_v}[{hi2_v}]={op_v}[{hi2_v}] end "
        f"for {hi2_v}=1,32 do {outer_v}[64+{hi2_v}]={inner_v}[{hi2_v}] end "
        f"return {sha_fn}({outer_v}) "
        f"end "
    )

    return f"local {hmac_fn} do " + header_defs + " end ", hmac_fn


def build_inflate_runtime(target="luau"):
    band_fn = gen_name()
    bor_fn = gen_name()
    lshift_fn = gen_name()
    rshift_fn = gen_name()

    if target in ("lua53", "lua54", "lua55", "fivem"):
        header_defs = (
            f"local function {band_fn}(a,b) return a&b end "
            f"local function {bor_fn}(a,b) return a|b end "
            f"local function {lshift_fn}(a,b) return (a<<b)&4294967295 end "
            f"local function {rshift_fn}(a,b) return ((a&4294967295)>>b)&4294967295 end "
        )
    elif target in ("luajit", "glua"):
        header_defs = (
            f"local {band_fn},{bor_fn},{lshift_fn},{rshift_fn}=bit.band,bit.bor,bit.lshift,bit.rshift "
        )
    elif target == "lua51":
        header_defs = (
            f"local function {band_fn}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 and b>0 do if a%2==1 and b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bor_fn}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 or b>0 do if a%2==1 or b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {lshift_fn}(a,b) return ((a%4294967296)*(2^b))%4294967296 end "
            f"local function {rshift_v if False else rshift_fn}(a,b) return math.floor((a%4294967296)/(2^b)) end "
        )
    else:
        header_defs = (
            f"local {band_fn},{bor_fn},{lshift_fn},{rshift_fn}=bit32.band,bit32.bor,bit32.lshift,bit32.rshift "
        )

    band, bor = band_fn, bor_fn
    lshift, rshift = lshift_fn, rshift_fn


    names = {}
    for key in (
        "reader", "getbit", "getbits", "construct", "decodesym", "inflateblock",
        "inflatedynamic", "inflatestored", "inflatemain", "buildfixed",
        "fixedlit", "fixeddist", "lenbase", "lenextra", "distbase", "distextra",
        "clenorder", "r1", "bval", "n1", "i1", "count1", "sym1", "offs1", "len1",
        "symbol1", "h1", "code1", "first1", "index1", "cnt1", "len2", "out1",
        "littree1", "disttree1", "sym2", "idx1", "length1", "dsym1", "dist1",
        "start1", "i2", "litlen1", "i3", "dist2", "i4", "hlit1", "hdist1",
        "hclen1", "clenlen1", "i5", "clentree1", "lengths1", "n2", "sym3",
        "rep1", "prev1", "i6", "litlen2", "i7", "distlen1", "i8", "littree2",
        "disttree2", "data1", "out2", "len3", "i9", "bfinal1", "btype1", "out3",
        "fl1", "fd1", "data2", "splitv", "ssep", "sres", "spos", "sidx",
        "parsetables", "pblob", "psegs", "pout", "pi", "pnums", "parr", "pj",
    ):
        names[key] = gen_name()

    n = names

    src = (
        f"local function {n['getbit']}({n['r1']}) "
        f"if {n['r1']}.n==0 then {n['r1']}.b={n['r1']}.d[{n['r1']}.p] {n['r1']}.p={n['r1']}.p+1 {n['r1']}.n=8 end "
        f"local {n['bval']}={band}({n['r1']}.b,1) {n['r1']}.b={rshift}({n['r1']}.b,1) {n['r1']}.n={n['r1']}.n-1 "
        f"return {n['bval']} end "
        f"local function {n['getbits']}({n['r1']},{n['n1']}) "
        f"local {n['bval']}=0 "
        f"for {n['i1']}=0,{n['n1']}-1,1 do {n['bval']}={bor}({n['bval']},{lshift}({n['getbit']}({n['r1']}),{n['i1']})) end "
        f"return {n['bval']} end "
        f"local function {n['construct']}({n['len1']},{n['n1']}) "
        f"local {n['count1']}={{}} for {n['i1']}=0,15,1 do {n['count1']}[{n['i1']}]=0 end "
        f"for {n['sym1']}=1,{n['n1']},1 do {n['count1']}[{n['len1']}[{n['sym1']}]]={n['count1']}[{n['len1']}[{n['sym1']}]]+1 end "
        f"{n['count1']}[0]=0 "
        f"local {n['offs1']}={{}} {n['offs1']}[1]=0 "
        f"for {n['i1']}=1,14,1 do {n['offs1']}[{n['i1']}+1]={n['offs1']}[{n['i1']}]+{n['count1']}[{n['i1']}] end "
        f"local {n['symbol1']}={{}} "
        f"for {n['sym1']}=1,{n['n1']},1 do "
        f"local {n['len2']}={n['len1']}[{n['sym1']}] "
        f"if {n['len2']}~=0 then {n['offs1']}[{n['len2']}]={n['offs1']}[{n['len2']}]+1 {n['symbol1']}[{n['offs1']}[{n['len2']}]]={n['sym1']}-1 end "
        f"end "
        f"return {{count={n['count1']},symbol={n['symbol1']}}} end "
        f"local function {n['decodesym']}({n['r1']},{n['h1']}) "
        f"local {n['code1']}=0 local {n['first1']}=0 local {n['index1']}=0 "
        f"for {n['len2']}=1,15,1 do "
        f"{n['code1']}={bor}({n['code1']},{n['getbit']}({n['r1']})) "
        f"local {n['cnt1']}={n['h1']}.count[{n['len2']}] "
        f"if {n['code1']}-{n['first1']}<{n['cnt1']} then return {n['h1']}.symbol[{n['index1']}+({n['code1']}-{n['first1']})+1] end "
        f"{n['index1']}={n['index1']}+{n['cnt1']} {n['first1']}={n['first1']}+{n['cnt1']} "
        f"{n['first1']}={lshift}({n['first1']},1) {n['code1']}={lshift}({n['code1']},1) "
        f"end "
        f"error('',0) end "
        f"local function {n['splitv']}({n['pblob']},{n['ssep']}) "
        f"local {n['sres']}={{}} local {n['spos']}=1 "
        f"while true do "
        f"local {n['sidx']}=string.find({n['pblob']},{n['ssep']},{n['spos']},true) "
        f"if not {n['sidx']} then {n['sres']}[#{n['sres']}+1]=string.sub({n['pblob']},{n['spos']}) break end "
        f"{n['sres']}[#{n['sres']}+1]=string.sub({n['pblob']},{n['spos']},{n['sidx']}-1) {n['spos']}={n['sidx']}+1 "
        f"end return {n['sres']} end "
        f"function {n['parsetables']}({n['pblob']}) "
        f"local {n['psegs']}={n['splitv']}({n['pblob']},';') "
        f"local {n['pout']}={{}} "
        f"for {n['pi']}=1,#{n['psegs']},1 do "
        f"local {n['pnums']}={n['splitv']}({n['psegs']}[{n['pi']}],',') "
        f"local {n['parr']}={{}} "
        f"for {n['pj']}=1,#{n['pnums']},1 do {n['parr']}[{n['pj']}]=tonumber({n['pnums']}[{n['pj']}]) end "
        f"{n['pout']}[{n['pi']}]={n['parr']} end "
        f"return {n['pout']} end "
        f"local function {n['inflateblock']}({n['r1']},{n['out1']},{n['littree1']},{n['disttree1']}) "
        f"while true do "
        f"local {n['sym2']}={n['decodesym']}({n['r1']},{n['littree1']}) "
        f"if {n['sym2']}<256 then {n['out1']}[#{n['out1']}+1]={n['sym2']} "
        f"elseif {n['sym2']}==256 then return "
        f"else "
        f"local {n['idx1']}={n['sym2']}-257 "
        f"local {n['length1']}={n['lenbase']}[{n['idx1']}+1]+{n['getbits']}({n['r1']},{n['lenextra']}[{n['idx1']}+1]) "
        f"local {n['dsym1']}={n['decodesym']}({n['r1']},{n['disttree1']}) "
        f"local {n['dist1']}={n['distbase']}[{n['dsym1']}+1]+{n['getbits']}({n['r1']},{n['distextra']}[{n['dsym1']}+1]) "
        f"local {n['start1']}=#{n['out1']}-{n['dist1']}+1 "
        f"for {n['i2']}=0,{n['length1']}-1,1 do {n['out1']}[#{n['out1']}+1]={n['out1']}[{n['start1']}+{n['i2']}] end "
        f"end end end "
        f"local function {n['inflatedynamic']}({n['r1']},{n['out1']}) "
        f"local {n['hlit1']}={n['getbits']}({n['r1']},5)+257 "
        f"local {n['hdist1']}={n['getbits']}({n['r1']},5)+1 "
        f"local {n['hclen1']}={n['getbits']}({n['r1']},4)+4 "
        f"local {n['clenlen1']}={{}} for {n['i3']}=1,19,1 do {n['clenlen1']}[{n['i3']}]=0 end "
        f"for {n['i3']}=1,{n['hclen1']},1 do {n['clenlen1']}[{n['clenorder']}[{n['i3']}]+1]={n['getbits']}({n['r1']},3) end "
        f"local {n['clentree1']}={n['construct']}({n['clenlen1']},19) "
        f"local {n['lengths1']}={{}} local {n['n2']}=0 "
        f"while {n['n2']}<{n['hlit1']}+{n['hdist1']} do "
        f"local {n['sym3']}={n['decodesym']}({n['r1']},{n['clentree1']}) "
        f"if {n['sym3']}<16 then {n['n2']}={n['n2']}+1 {n['lengths1']}[{n['n2']}]={n['sym3']} "
        f"elseif {n['sym3']}==16 then "
        f"local {n['rep1']}={n['getbits']}({n['r1']},2)+3 local {n['prev1']}={n['lengths1']}[{n['n2']}] "
        f"for {n['i4']}=1,{n['rep1']},1 do {n['n2']}={n['n2']}+1 {n['lengths1']}[{n['n2']}]={n['prev1']} end "
        f"elseif {n['sym3']}==17 then "
        f"local {n['rep1']}={n['getbits']}({n['r1']},3)+3 "
        f"for {n['i4']}=1,{n['rep1']},1 do {n['n2']}={n['n2']}+1 {n['lengths1']}[{n['n2']}]=0 end "
        f"else "
        f"local {n['rep1']}={n['getbits']}({n['r1']},7)+11 "
        f"for {n['i4']}=1,{n['rep1']},1 do {n['n2']}={n['n2']}+1 {n['lengths1']}[{n['n2']}]=0 end "
        f"end end "
        f"local {n['litlen1']}={{}} for {n['i3']}=1,{n['hlit1']},1 do {n['litlen1']}[{n['i3']}]={n['lengths1']}[{n['i3']}] end "
        f"local {n['distlen1']}={{}} for {n['i3']}=1,{n['hdist1']},1 do {n['distlen1']}[{n['i3']}]={n['lengths1']}[{n['hlit1']}+{n['i3']}] end "
        f"local {n['littree2']}={n['construct']}({n['litlen1']},{n['hlit1']}) "
        f"local {n['disttree2']}={n['construct']}({n['distlen1']},{n['hdist1']}) "
        f"{n['inflateblock']}({n['r1']},{n['out1']},{n['littree2']},{n['disttree2']}) end "
        f"local function {n['inflatestored']}({n['r1']},{n['out1']}) "
        f"{n['r1']}.b=0 {n['r1']}.n=0 "
        f"local {n['len3']}={n['r1']}.d[{n['r1']}.p]+{n['r1']}.d[{n['r1']}.p+1]*256 "
        f"{n['r1']}.p={n['r1']}.p+4 "
        f"for {n['i9']}=0,{n['len3']}-1,1 do {n['out1']}[#{n['out1']}+1]={n['r1']}.d[{n['r1']}.p+{n['i9']}] end "
        f"{n['r1']}.p={n['r1']}.p+{n['len3']} end "
        f"local function {n['buildfixed']}() "
        f"local {n['litlen2']}={{}} "
        f"for {n['i6']}=1,144,1 do {n['litlen2']}[{n['i6']}]=8 end "
        f"for {n['i6']}=145,256,1 do {n['litlen2']}[{n['i6']}]=9 end "
        f"for {n['i6']}=257,280,1 do {n['litlen2']}[{n['i6']}]=7 end "
        f"for {n['i6']}=281,288,1 do {n['litlen2']}[{n['i6']}]=8 end "
        f"local {n['dist2']}={{}} for {n['i7']}=1,30,1 do {n['dist2']}[{n['i7']}]=5 end "
        f"return {n['construct']}({n['litlen2']},288),{n['construct']}({n['dist2']},30) end "
        f"local {n['fixedlit']},{n['fixeddist']}={n['buildfixed']}() "
        f"function {n['inflatemain']}({n['data2']}) "
        f"local {n['r1']}={{d={n['data2']},p=1,b=0,n=0}} "
        f"local {n['out3']}={{}} "
        f"while true do "
        f"local {n['bfinal1']}={n['getbit']}({n['r1']}) "
        f"local {n['btype1']}={n['getbits']}({n['r1']},2) "
        f"if {n['btype1']}==0 then {n['inflatestored']}({n['r1']},{n['out3']}) "
        f"elseif {n['btype1']}==1 then {n['inflateblock']}({n['r1']},{n['out3']},{n['fixedlit']},{n['fixeddist']}) "
        f"elseif {n['btype1']}==2 then {n['inflatedynamic']}({n['r1']},{n['out3']}) "
        f"else error('',0) end "
        f"if {n['bfinal1']}==1 then break end end "
        f"return {n['out3']} end "
    )
    table_info = {
        "lenbase": n['lenbase'],
        "lenextra": n['lenextra'],
        "distbase": n['distbase'],
        "distextra": n['distextra'],
        "clenorder": n['clenorder'],
        "parsetables": n['parsetables'],
    }
    fwd = (
        f"local {n['lenbase']},{n['lenextra']},{n['distbase']},{n['distextra']},{n['clenorder']} "
        f"local {n['parsetables']} local {n['inflatemain']} "
    )
    return fwd + "do " + header_defs + src + " end ", n['inflatemain'], table_info

def build_runtime_header(seeds, var_k, var_Q, var_G, var_B, var_f, var_V, wm_var, target="luau", no_hmac=False, detect_var=None, use_loadstring=False):
    inflate_src, inflate_fn_v, inflate_tables = build_inflate_runtime(target=target)
    if no_hmac:
        hmac_src, hmac_fn_v = "", None
    else:
        hmac_src, hmac_fn_v = build_sha256_hmac_runtime(target=target)
    flag_v  = gen_name()
    body_v  = gen_name()
    bi_v    = gen_name()
    decv_v  = gen_name()
    chars_v = gen_name()
    ci2_v   = gen_name()
    qr_v    = gen_name()
    blk_v   = gen_name()
    ks_v    = gen_name()
    shuffle = gen_name()
    alpha_v = gen_name()
    N_v     = gen_name()
    RA_v    = gen_name()
    g3      = gen_name()
    xorb_v  = gen_name()
    CC_v    = gen_name()
    sb      = gen_name()
    sc      = gen_name()
    key_v   = gen_name()
    nb_v    = gen_name()
    w_v     = gen_name()
    st_v    = gen_name()
    floor_v = gen_name()
    outw_v  = gen_name()
    outks_v = gen_name()
    cnt_v   = gen_name()
    pos_v   = gen_name()
    words_v = gen_name()
    wv_v    = gen_name()
    ci_v    = gen_name()
    anw_v   = gen_name()
    ksh_v   = gen_name()
    base_v  = gen_name()
    valv_v  = gen_name()
    jv_v    = gen_name()
    iw_v    = gen_name()
    iout_v  = gen_name()
    iks_v   = gen_name()
    ishuf_v = gen_name()
    ishuf2_v = gen_name()
    al_v    = gen_name()
    hh_v    = gen_name()
    ll_v    = gen_name()
    kk_v    = gen_name()
    cc_v    = gen_name()
    dd_v    = gen_name()
    ig3_v   = gen_name()
    ck_v    = gen_name()
    nwords_v = gen_name()
    nlo_v   = gen_name()
    nhi_v   = gen_name()
    nv_v    = gen_name()
    lu_v    = gen_name()
    ri_v    = gen_name()
    par_a   = gen_name()
    par_b   = gen_name()
    par_c   = gen_name()
    par_d   = gen_name()
    par_counter = gen_name()
    par_n1  = gen_name()
    par_n2  = gen_name()
    par_n3  = gen_name()
    par_outlen = gen_name()
    par_ga  = gen_name()
    par_ka_a  = gen_name()
    par_ka_b1 = gen_name()
    par_ka_b2 = gen_name()
    par_ka_b3 = gen_name()
    par_ka_b4 = gen_name()
    par_ka_d1 = gen_name()
    par_ka_d2 = gen_name()
    result_v  = gen_name()
    wm_q_v    = gen_name()

    key = seeds["KEY"]
    nonce_base = seeds["NONCE_BASE"]
    c0, c1, c2, c3 = seeds.get("CC", CHACHA_CONST)
    rot1, rot2, rot3, rot4 = seeds.get("ROT", (16, 12, 8, 7))

    key_rng = random.Random(secrets.randbits(64))

    drv_v = gen_name()
    drv_acc_v = gen_name()
    drv_tick_v = gen_name()
    drv_salt_v = gen_name()
    drv_seed = key_rng.randint(0, MASK32)
    drv_mix  = key_rng.randint(0, MASK32) | 1

    is_native_ops = target in ("lua53", "lua54", "lua55", "fivem")
    is_luajit = target in ("luajit", "glua")
    is_lua51 = (target == "lua51")

    if is_native_ops:
        header_prims = ""
        def emit_xor(a, b): return f"(({a})~({b}))"
        drv_prologue = (
            f"local {drv_acc_v}={drv_seed} local {drv_tick_v}=0 "
            f"local function {drv_v}({drv_salt_v}) "
            f"{drv_tick_v}=({drv_tick_v}+1)&4294967295 "
            f"{drv_acc_v}=((({drv_acc_v}+{drv_salt_v}+{drv_tick_v}+{drv_mix})&4294967295)~(((({drv_acc_v}<<7)&4294967295)|(({drv_acc_v}&4294967295)>>25))&4294967295)) "
            f"return {drv_acc_v} end "
        )
    elif is_luajit:
        bitlib_v = gen_name()
        band_v = gen_name(); bxor_v = gen_name(); rol_v = gen_name(); bor_v = gen_name(); lshift_v = gen_name(); rshift_v = gen_name()
        header_prims = f"local {bitlib_v}=bit local {band_v},{bor_v},{bxor_v},{rol_v},{lshift_v},{rshift_v}={bitlib_v}.band,{bitlib_v}.bor,{bitlib_v}.bxor,{bitlib_v}.rol,{bitlib_v}.lshift,{bitlib_v}.rshift "
        def emit_xor(a, b): return f"{bxor_v}({a},{b})"
        drv_prologue = (
            f"local {drv_acc_v}={drv_seed} local {drv_tick_v}=0 "
            f"local function {drv_v}({drv_salt_v}) "
            f"{drv_tick_v}=({drv_tick_v}+1)%4294967296 "
            f"{drv_acc_v}={bxor_v}(({drv_acc_v}+{drv_salt_v}+{drv_tick_v}+{drv_mix})%4294967296,{rol_v}({drv_acc_v},7)%4294967296) "
            f"return {drv_acc_v} end "
        )
    elif is_lua51:
        band_v = gen_name(); bxor_v = gen_name(); lrot_v = gen_name(); bor_v = gen_name(); lshift_v = gen_name(); rshift_v = gen_name()
        header_prims = (
            f"local function {band_v}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 and b>0 do if a%2==1 and b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bor_v}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 or b>0 do if a%2==1 or b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bxor_v}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 or b>0 do local ra,rb=a%2,b%2 if ra~=rb then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {lshift_v}(a,b) return ((a%4294967296)*(2^b))%4294967296 end "
            f"local function {rshift_v}(a,b) return math.floor((a%4294967296)/(2^b)) end "
            f"local function {lrot_v}(a,n) n=n%32 if n==0 then return a%4294967296 end return {bor_v}({lshift_v}(a,n),{rshift_v}(a,32-n)) end "
        )
        def emit_xor(a, b): return f"{bxor_v}({a},{b})"
        drv_prologue = (
            f"local {drv_acc_v}={drv_seed} local {drv_tick_v}=0 "
            f"local function {drv_v}({drv_salt_v}) "
            f"{drv_tick_v}=({drv_tick_v}+1)%4294967296 "
            f"{drv_acc_v}={bxor_v}(({drv_acc_v}+{drv_salt_v}+{drv_tick_v}+{drv_mix})%4294967296,{lrot_v}({drv_acc_v},7)) "
            f"return {drv_acc_v} end "
        )
    else:
        header_prims = ""
        def emit_xor(a, b): return f"bit32.bxor({a},{b})"
        drv_prologue = (
            f"local {drv_acc_v}={drv_seed} local {drv_tick_v}=0 "
            f"local function {drv_v}({drv_salt_v}) "
            f"{drv_tick_v}=({drv_tick_v}+1)%4294967296 "
            f"{drv_acc_v}=bit32.bxor(({drv_acc_v}+{drv_salt_v}+{drv_tick_v}+{drv_mix})%4294967296,bit32.lrotate({drv_acc_v},7)) "
            f"return {drv_acc_v} end "
        )

    drv_state = {"acc": drv_seed, "tick": 0}

    def drv_predict(salt):
        drv_state["tick"] = (drv_state["tick"] + 1) & MASK32
        old_acc = drv_state["acc"]
        left = (old_acc + salt + drv_state["tick"] + drv_mix) & MASK32
        rot = ((old_acc << 7) | (old_acc >> 25)) & MASK32
        new_acc = left ^ rot
        drv_state["acc"] = new_acc
        return new_acc

    def scatter_value(value, rot_pool):
        n_parts = key_rng.randint(4, 7)
        use_xor_terms = key_rng.random() < 0.5
        shares = [key_rng.randint(0, MASK32) for _ in range(n_parts - 1)]
        if use_xor_terms:
            acc = 0
            for s in shares:
                acc ^= s
            last = acc ^ value
        else:
            acc = 0
            for s in shares:
                acc = (acc + s) & MASK32
            last = (value - acc) & MASK32
        shares.append(last)
        key_rng.shuffle(shares)

        terms = []
        decls = []
        local_pool = {}
        drv_idx = key_rng.randrange(len(shares))
        for i, sv in enumerate(shares):
            if i == drv_idx and i != 0:
                salt = key_rng.randint(0, MASK32)
                output = drv_predict(salt)
                dn = gen_name()
                decls.append(f"local {dn}={drv_v}({salt}) ")
                if use_xor_terms:
                    fixup = output ^ sv
                    terms.append(emit_xor(dn, fixup))
                else:
                    fixup = (sv - output) & MASK32
                    terms.append(f"({dn}+{fixup})%4294967296")
                continue
            mode = key_rng.randint(0, 2)
            if mode == 0 or i == 0:
                terms.append(str(sv))
            elif mode == 1:
                pre = (sv ^ key_rng.randint(0, MASK32)) & MASK32
                mask = pre ^ sv
                terms.append(emit_xor(pre, mask))
            else:
                prev_sv = local_pool.get(i - 1, 0)
                delta = (sv - prev_sv) & MASK32
                local_pool[i] = sv
                terms.append(f"({delta}+{prev_sv})%4294967296")

        if use_xor_terms:
            combine = terms[0]
            for tm in terms[1:]:
                combine = f"{emit_xor(combine, tm)}"
        else:
            combine = "(" + "+".join(terms) + ")%4294967296"
        return "".join(decls), combine

    rot_pool = {}
    key_field_exprs = []

    decoy_pool = []

    def make_decoy():
        never = key_rng.randint(1, MASK32 - 1)
        guard = (never + 1) & MASK32
        if key_rng.random() < 0.35:
            salt = key_rng.randint(0, MASK32)
            target = key_rng.randint(0, MASK32)
            output = drv_predict(salt)
            fixup = (target - output) & MASK32
            first = f"({drv_v}({salt})+{fixup})%4294967296"
        else:
            first = str(key_rng.randint(0, MASK32))
        second = str(key_rng.randint(0, MASK32))
        da_v = gen_name()
        db_v = gen_name()
        dsv_v = gen_name()
        return (
            f"do local {da_v}={first} local {db_v}={second} "
            f"local {dsv_v}=({emit_xor(da_v, db_v)}+{never})%4294967296 "
            f"if {dsv_v}=={guard} then error('',0) end end "
        )

    def make_decoy_sink():
        return ""

    interleaved = []
    for val in key[:-1]:
        n_here = key_rng.randint(0, 2)
        for _ in range(n_here):
            interleaved.append(make_decoy())
            if key_rng.random() < 0.6:
                interleaved.append(make_decoy_sink())
        decl, expr = scatter_value(val, rot_pool)
        interleaved.append(decl)
        key_field_exprs.append(expr)

    def scatter_value_standalone(value):
        n_parts = key_rng.randint(4, 7)
        use_xor_terms = key_rng.random() < 0.5 if not is_lua51 else False
        shares = [key_rng.randint(0, MASK32) for _ in range(n_parts - 1)]
        if use_xor_terms:
            acc = 0
            for s in shares:
                acc ^= s
            last = acc ^ value
        else:
            acc = 0
            for s in shares:
                acc = (acc + s) & MASK32
            last = (value - acc) & MASK32
        shares.append(last)
        key_rng.shuffle(shares)

        names = [gen_name() for _ in shares]
        decls = []
        for i, (nm, sv) in enumerate(zip(names, shares)):
            mode = key_rng.randint(0, 1) if not is_lua51 else 0
            if mode == 0:
                decls.append(f"local {nm}={sv} ")
            else:
                pre = (sv ^ key_rng.randint(0, MASK32)) & MASK32
                mask = pre ^ sv
                if is_native_ops:
                    decls.append(f"local {nm}=(({pre})~({mask})) ")
                elif is_luajit:
                    decls.append(f"local {nm}=bit.bxor({pre},{mask}) ")
                else:
                    decls.append(f"local {nm}=bit32.bxor({pre},{mask}) ")

        if use_xor_terms:
            combine = names[0]
            for nm in names[1:]:
                if is_native_ops:
                    combine = f"(({combine})~({nm}))"
                elif is_luajit:
                    combine = f"bit.bxor({combine},{nm})"
                else:
                    combine = f"bit32.bxor({combine},{nm})"
        else:
            combine_terms = "+".join(names)
            combine = f"({combine_terms})%4294967296"
        return "".join(decls), combine

    boot_last_val = key[-1]
    boot_decl, boot_expr = scatter_value_standalone(boot_last_val)

    boot_src = f"{boot_decl}return {boot_expr}"

    boot_cipher_state0 = key_rng.randint(0, 255)
    boot_cipher_prev0 = key_rng.randint(0, 255)
    boot_cipher_bytes = []
    _bst, _bpv = boot_cipher_state0, boot_cipher_prev0
    for _bb in boot_src.encode("utf-8"):
        _bst = (_bst * 1103515245 + 12345) % 256
        _bmask = (_bst ^ ((_bpv * 31) % 256)) % 256
        boot_cipher_bytes.append((_bb ^ _bmask) % 256)
        _bpv = _bb
    boot_cipher_literal = ",".join(str(b) for b in boot_cipher_bytes)

    boot_ls_v   = gen_name()
    boot_buf_v  = gen_name()
    boot_i_v    = gen_name()
    boot_fn_v   = gen_name()
    boot_err_v  = gen_name()
    boot_bytes_v = gen_name()
    boot_st_v   = gen_name()
    boot_pv_v   = gen_name()
    boot_mask_v = gen_name()
    boot_rv_v   = gen_name()
    boot_dok_v  = gen_name()
    boot_dsrc_v = gen_name()

    if use_loadstring:
        boot_loader = (
            f"local {boot_ls_v}={loader_expr()} "
            f"if type({boot_ls_v})~='function' then error('',0) end "
            f"if (islclosure and islclosure({boot_ls_v})) or (is_synapse_function and is_synapse_function({boot_ls_v})) then error('',0) end "
            f"if debug and debug.info then local {boot_dok_v},{boot_dsrc_v}=pcall(debug.info,{boot_ls_v},'s') if not {boot_dok_v} or {boot_dsrc_v}~='[C]' then error('',0) end end "
            f"local {boot_bytes_v}={{{boot_cipher_literal}}} "
            f"local {boot_buf_v}={{}} "
            f"local {boot_st_v}={boot_cipher_state0} "
            f"local {boot_pv_v}={boot_cipher_prev0} "
            f"for {boot_i_v}=1,#{boot_bytes_v},1 do "
            f"{boot_st_v}=({boot_st_v}*1103515245+12345)%256 "
            f"local {boot_mask_v}={emit_xor(boot_st_v, f'({boot_pv_v}*31)%256')}%256 "
            f"local {boot_rv_v}={emit_xor(f'{boot_bytes_v}[{boot_i_v}]', boot_mask_v)}%256 "
            f"{boot_buf_v}[{boot_i_v}]={sc}({boot_rv_v}) "
            f"{boot_pv_v}={boot_rv_v} "
            f"end "
            f"local {boot_fn_v},{boot_err_v}={boot_ls_v}(table.concat({boot_buf_v})) "
            f"{boot_bytes_v}=nil {boot_buf_v}=nil "
            f"if not {boot_fn_v} then error({boot_err_v} or '',0) end "
        )

        boot_result_v = gen_name()
        boot_call = f"local {boot_result_v}={boot_fn_v}() "
    else:
        boot_loader = ""
        boot_result_v = gen_name()
        boot_call = f"local {boot_result_v} do {boot_decl}{boot_result_v}={boot_expr} end "

    if detect_var:
        key_field_exprs.append(f"(({boot_result_v})+(({detect_var}) and 2654435761 or 0))%4294967296")
    else:
        key_field_exprs.append(boot_result_v)
    n_trailing = key_rng.randint(2, 6)
    for _ in range(n_trailing):
        interleaved.append(make_decoy())

    key_field_decls = "".join(interleaved)

    key_table_decl = f"local {key_v}={{{','.join(key_field_exprs)}}} "

    if target == "roblox":
        from datetime import datetime, timezone
        env_a0 = key_rng.randint(0x10000000, 0xFFFFFFFF)
        env_mul = key_rng.randrange(0x10001, 0x1FFFFF, 2)
        env_rot = key_rng.randint(3, 29)
        pre_ts = key_rng.randint(1400000000, 1900000000)
        pre_dt = datetime.fromtimestamp(pre_ts, tz=timezone.utc)
        pre_ymd = pre_dt.year * 10000 + pre_dt.month * 100 + pre_dt.day
        pre_bits = key_rng.randint(1, 31)
        pre_lz = key_rng.randint(1, 20)
        pre_clz_in = (1 << (31 - pre_lz)) | key_rng.randint(0, (1 << (31 - pre_lz)) - 1)
        ed_v = gen_name()
        ed_m_v = gen_name()
        ed_r_v = gen_name()
        ed_b_v = gen_name()
        ed_cf_v = gen_name()
        ed_utc_v = gen_name()
        ed_cnt_v = gen_name()
        pre_checks = [
            (-217950, f"{ed_m_v}(math.round(math.noise(1.234,5.678,9.012)*1000000)) "),
            (638848, f"{ed_m_v}({ed_r_v}:NextInteger(1,1000000)) "),
            (5, f"{ed_m_v}(vector.magnitude(vector.create(3,4,0))) "),
            (pre_lz, f"{ed_m_v}(bit32.countlz({hex(pre_clz_in)})) "),
            (26910, f"{ed_m_v}(math.round(PhysicalProperties.new(Enum.Material.Granite).Density*10000)) "),
            (pre_ymd, f"{ed_m_v}({ed_utc_v}.Year*10000+{ed_utc_v}.Month*100+{ed_utc_v}.Day) "),
            (36423, f"{ed_m_v}(math.round({ed_cf_v}[4]*100000)) "),
            (pre_bits, f"{ed_m_v}(buffer.readbits({ed_b_v},0,5)) "),
        ]
        key_rng.shuffle(pre_checks)
        py_ed = env_a0
        for ev, _ in pre_checks:
            en = int(ev) % 4294967296
            py_ed = ((py_ed ^ en) & 0xFFFFFFFF)
            py_ed = (((py_ed << env_rot) | (py_ed >> (32 - env_rot))) & 0xFFFFFFFF)
            py_ed = (py_ed * env_mul) & 0xFFFFFFFF
        nb_decl_body, nb_expr = scatter_value(nonce_base ^ py_ed, rot_pool)
        pre_calls_lua = "".join(lua_stmt for _, lua_stmt in pre_checks)
        env_bind_lua = (
            f"do local {ed_v}=bit32.bxor({hex(env_a0 ^ 0x5A3C9617)},0x5A3C9617) "
            f"local function {ed_m_v}(v) local n=math.floor(v)%4294967296 "
            f"local x=bit32.lrotate(bit32.bxor({ed_v},n),{env_rot}) "
            f"local xl=bit32.band(x,0xFFFF) local xh=bit32.rshift(x,16) "
            f"{ed_v}=((xl*{env_mul})+(((xh*{env_mul})%65536)*65536))%4294967296 end "
            f"local {ed_r_v}=Random.new(133742) "
            f"local {ed_b_v}=buffer.create(4) buffer.writebits({ed_b_v},0,5,{pre_bits}) "
            f"local {ed_cf_v}={{CFrame.fromAxisAngle(Vector3.new(1,2,3).Unit,1.25):GetComponents()}} "
            f"local {ed_utc_v}=DateTime.fromUnixTimestamp({pre_ts}):ToUniversalTime() "
            f"local {ed_cnt_v}=0 {ed_cnt_v}+=1 "
            f"{pre_calls_lua}"
            f"{nb_v}=bit32.bxor({nb_v},{ed_v}) end "
        )
    else:
        nb_decl_body, nb_expr = scatter_value(nonce_base, rot_pool)
        env_bind_lua = ""
    nb_decl = f"{nb_decl_body}local {nb_v}={nb_expr} "

    if no_hmac:
        mac_bytes_v = ""
        mac_field_decls = ""
        mac_boot_loader = ""
        mac_boot_call = ""
        mac_words_table_decl = ""
        mac_bytes_build = ""

        mac_tag_param_v = gen_name()
        mac_arr_param_v = gen_name()
        mac_verify_v = gen_name()
        mac_verify_code = (
            f"local function {mac_verify_v}({mac_tag_param_v},{mac_arr_param_v}) "
            f"return {mac_arr_param_v} end "
        )
    else:
        mac_key_bytes = seeds["MACKEY"]
        mac_words = [
            int.from_bytes(mac_key_bytes[i:i + 4], "big")
            for i in range(0, 32, 4)
        ]

        mac_interleaved = []
        mac_field_exprs = []
        for val in mac_words[:-1]:
            n_here = key_rng.randint(0, 2)
            for _ in range(n_here):
                mac_interleaved.append(make_decoy())
                if key_rng.random() < 0.6:
                    mac_interleaved.append(make_decoy_sink())
            decl, expr = scatter_value(val, rot_pool)
            mac_interleaved.append(decl)
            mac_field_exprs.append(expr)

        mac_boot_last_val = mac_words[-1]
        mac_boot_decl, mac_boot_expr = scatter_value_standalone(mac_boot_last_val)
        mac_boot_src = f"{mac_boot_decl}return {mac_boot_expr}"

        mac_boot_cipher_state0 = key_rng.randint(0, 255)
        mac_boot_cipher_prev0 = key_rng.randint(0, 255)
        mac_boot_cipher_bytes = []
        _mbst, _mbpv = mac_boot_cipher_state0, mac_boot_cipher_prev0
        for _mbb in mac_boot_src.encode("utf-8"):
            _mbst = (_mbst * 1103515245 + 12345) % 256
            _mbmask = (_mbst ^ ((_mbpv * 31) % 256)) % 256
            mac_boot_cipher_bytes.append((_mbb ^ _mbmask) % 256)
            _mbpv = _mbb
        mac_boot_cipher_literal = ",".join(str(b) for b in mac_boot_cipher_bytes)

        mac_boot_ls_v = gen_name()
        mac_boot_buf_v = gen_name()
        mac_boot_i_v = gen_name()
        mac_boot_fn_v = gen_name()
        mac_boot_err_v = gen_name()
        mac_boot_bytes_v = gen_name()
        mac_boot_st_v = gen_name()
        mac_boot_pv_v = gen_name()
        mac_boot_mask_v = gen_name()
        mac_boot_rv_v = gen_name()
        mac_boot_dok_v = gen_name()
        mac_boot_dsrc_v = gen_name()

        if use_loadstring:
            mac_boot_loader = (
                f"local {mac_boot_ls_v}={loader_expr()} "
                f"if type({mac_boot_ls_v})~='function' then error('',0) end "
                f"if (islclosure and islclosure({mac_boot_ls_v})) or (is_synapse_function and is_synapse_function({mac_boot_ls_v})) then error('',0) end "
                f"if debug and debug.info then local {mac_boot_dok_v},{mac_boot_dsrc_v}=pcall(debug.info,{mac_boot_ls_v},'s') if not {mac_boot_dok_v} or {mac_boot_dsrc_v}~='[C]' then error('',0) end end "
                f"local {mac_boot_bytes_v}={{{mac_boot_cipher_literal}}} "
                f"local {mac_boot_buf_v}={{}} "
                f"local {mac_boot_st_v}={mac_boot_cipher_state0} "
                f"local {mac_boot_pv_v}={mac_boot_cipher_prev0} "
                f"for {mac_boot_i_v}=1,#{mac_boot_bytes_v},1 do "
                f"{mac_boot_st_v}=({mac_boot_st_v}*1103515245+12345)%256 "
                f"local {mac_boot_mask_v}={emit_xor(mac_boot_st_v, f'({mac_boot_pv_v}*31)%256')}%256 "
                f"local {mac_boot_rv_v}={emit_xor(f'{mac_boot_bytes_v}[{mac_boot_i_v}]', mac_boot_mask_v)}%256 "
                f"{mac_boot_buf_v}[{mac_boot_i_v}]={sc}({mac_boot_rv_v}) "
                f"{mac_boot_pv_v}={mac_boot_rv_v} "
                f"end "
                f"local {mac_boot_fn_v},{mac_boot_err_v}={mac_boot_ls_v}(table.concat({mac_boot_buf_v})) "
                f"{mac_boot_bytes_v}=nil {mac_boot_buf_v}=nil "
                f"if not {mac_boot_fn_v} then error({mac_boot_err_v} or '',0) end "
            )

            mac_boot_result_v = gen_name()
            mac_boot_call = f"local {mac_boot_result_v}={mac_boot_fn_v}() "
        else:
            mac_boot_loader = ""
            mac_boot_result_v = gen_name()
            mac_boot_call = f"local {mac_boot_result_v} do {mac_boot_decl}{mac_boot_result_v}={mac_boot_expr} end "

        if detect_var:
            mac_field_exprs.append(f"(({mac_boot_result_v})+(({detect_var}) and 1797285236 or 0))%4294967296")
        else:
            mac_field_exprs.append(mac_boot_result_v)
        n_trailing_mac = key_rng.randint(2, 6)
        for _ in range(n_trailing_mac):
            mac_interleaved.append(make_decoy())

        mac_field_decls = "".join(mac_interleaved)

        mac_words_v = gen_name()
        mac_words_table_decl = f"local {mac_words_v}={{{','.join(mac_field_exprs)}}} "

        mac_bytes_v = gen_name()
        mac_bi_v = gen_name()
        mac_bw_v = gen_name()
        mac_bytes_build = (
            f"local {mac_bytes_v}={{}} "
            f"for {mac_bi_v}=1,8,1 do "
            f"local {mac_bw_v}={mac_words_v}[{mac_bi_v}] "
            f"{mac_bytes_v}[({mac_bi_v}-1)*4+1]=math.floor({mac_bw_v}/16777216)%256 "
            f"{mac_bytes_v}[({mac_bi_v}-1)*4+2]=math.floor({mac_bw_v}/65536)%256 "
            f"{mac_bytes_v}[({mac_bi_v}-1)*4+3]=math.floor({mac_bw_v}/256)%256 "
            f"{mac_bytes_v}[({mac_bi_v}-1)*4+4]={mac_bw_v}%256 "
            f"end "
            f"{mac_words_v}=nil "
        )

        mac_tag_param_v = gen_name()
        mac_arr_param_v = gen_name()
        mac_out_param_v = gen_name()
        mac_got_v = gen_name()
        mac_ok_v = gen_name()
        mac_j_v = gen_name()
        mac_pos_v = gen_name()
        mac_salt1 = key_rng.randint(0, MASK32)
        mac_salt2 = key_rng.randint(0, MASK32)
        mac_verify_v = gen_name()
        mac_verify_code = (
            f"local function {mac_verify_v}({mac_tag_param_v},{mac_arr_param_v},{mac_out_param_v}) "
            f"local {mac_got_v}={hmac_fn_v}({mac_bytes_v},{mac_arr_param_v}) "
            f"if {mac_out_param_v} then {mac_got_v}={hmac_fn_v}({mac_got_v},{mac_out_param_v}) end "
            f"local {mac_ok_v}=true "
            f"for {mac_j_v}=1,32 do if {mac_got_v}[{mac_j_v}]~={mac_tag_param_v}[{mac_j_v}] then {mac_ok_v}=false end end "
            f"if not {mac_ok_v} then "
            f"local {mac_pos_v}=({drv_v}({mac_salt1})%#{mac_arr_param_v})+1 "
            f"{mac_arr_param_v}[{mac_pos_v}]=({mac_arr_param_v}[{mac_pos_v}]+{drv_v}({mac_salt2}))%256 "
            f"end "
            f"return {mac_arr_param_v} end "
        )

    if is_native_ops:
        xorb_code = f"local function {xorb_v}({par_a},{par_b}) return (({par_a})~({par_b})) end "
        qr_code = (
            f"local function {qr_v}({st_v},{par_a},{par_b},{par_c},{par_d}) "
            f"{st_v}[{par_a}]=({st_v}[{par_a}]+{st_v}[{par_b}])&4294967295 "
            f"local x1={st_v}[{par_d}]~{st_v}[{par_a}] "
            f"{st_v}[{par_d}]=((x1<<{rot1})|((x1&4294967295)>>(32-{rot1})))&4294967295 "
            f"{st_v}[{par_c}]=({st_v}[{par_c}]+{st_v}[{par_d}])&4294967295 "
            f"local x2={st_v}[{par_b}]~{st_v}[{par_c}] "
            f"{st_v}[{par_b}]=((x2<<{rot2})|((x2&4294967295)>>(32-{rot2})))&4294967295 "
            f"{st_v}[{par_a}]=({st_v}[{par_a}]+{st_v}[{par_b}])&4294967295 "
            f"local x3={st_v}[{par_d}]~{st_v}[{par_a}] "
            f"{st_v}[{par_d}]=((x3<<{rot3})|((x3&4294967295)>>(32-{rot3})))&4294967295 "
            f"{st_v}[{par_c}]=({st_v}[{par_c}]+{st_v}[{par_d}])&4294967295 "
            f"local x4={st_v}[{par_b}]~{st_v}[{par_c}] "
            f"{st_v}[{par_b}]=((x4<<{rot4})|((x4&4294967295)>>(32-{rot4})))&4294967295 "
            f"end "
        )
        g3_code = (
            f"local function {g3}({par_ga}) "
            f"if type({par_ga})~='string' then return nil end "
            f"local {al_v}=#{par_ga} "
            f"local {hh_v}=0 local {ll_v}=0 local {kk_v}=-1 "
            f"local {ig3_v}={{}} "
            f"for {iw_v}=1,{al_v},1 do "
            f"local {cc_v}={RA_v}[{sb}({par_ga},{iw_v})] "
            f"if not {cc_v} then return nil end "
            f"{cc_v}={cc_v}-1 "
            f"if {kk_v}<0 then {kk_v}={cc_v} else "
            f"{kk_v}={kk_v}+{cc_v}*91 "
            f"{hh_v}=({hh_v}|(({kk_v}<<{ll_v})&4294967295))&4294967295 "
            f"if ({kk_v}&8191)>88 then {ll_v}={ll_v}+13 else {ll_v}={ll_v}+14 end "
            f"while {ll_v}>=8 do "
            f"{ig3_v}[#{ig3_v}+1]={hh_v}&255 "
            f"{hh_v}=((({hh_v}&4294967295)>>8)&4294967295) "
            f"{ll_v}={ll_v}-8 "
            f"end "
            f"{kk_v}=-1 "
            f"end end "
            f"if {kk_v}>=0 then {ig3_v}[#{ig3_v}+1]=({hh_v}|(({kk_v}<<{ll_v})&4294967295))&255 end "
            f"return {ig3_v} end "
        )
    elif is_luajit:
        xorb_code = f"local function {xorb_v}({par_a},{par_b}) return {bxor_v}({par_a},{par_b})%4294967296 end "
        qr_code = (
            f"local function {qr_v}({st_v},{par_a},{par_b},{par_c},{par_d}) "
            f"{st_v}[{par_a}]=({st_v}[{par_a}]+{st_v}[{par_b}])%4294967296 "
            f"{st_v}[{par_d}]={rol_v}({bxor_v}({st_v}[{par_d}],{st_v}[{par_a}]),{rot1})%4294967296 "
            f"{st_v}[{par_c}]=({st_v}[{par_c}]+{st_v}[{par_d}])%4294967296 "
            f"{st_v}[{par_b}]={rol_v}({bxor_v}({st_v}[{par_b}],{st_v}[{par_c}]),{rot2})%4294967296 "
            f"{st_v}[{par_a}]=({st_v}[{par_a}]+{st_v}[{par_b}])%4294967296 "
            f"{st_v}[{par_d}]={rol_v}({bxor_v}({st_v}[{par_d}],{st_v}[{par_a}]),{rot3})%4294967296 "
            f"{st_v}[{par_c}]=({st_v}[{par_c}]+{st_v}[{par_d}])%4294967296 "
            f"{st_v}[{par_b}]={rol_v}({bxor_v}({st_v}[{par_b}],{st_v}[{par_c}]),{rot4})%4294967296 "
            f"end "
        )
        g3_code = (
            f"local function {g3}({par_ga}) "
            f"if type({par_ga})~='string' then return nil end "
            f"local {al_v}=#{par_ga} "
            f"local {hh_v}=0 local {ll_v}=0 local {kk_v}=-1 "
            f"local {ig3_v}={{}} "
            f"for {iw_v}=1,{al_v},1 do "
            f"local {cc_v}={RA_v}[{sb}({par_ga},{iw_v})] "
            f"if not {cc_v} then return nil end "
            f"{cc_v}={cc_v}-1 "
            f"if {kk_v}<0 then {kk_v}={cc_v} else "
            f"{kk_v}={kk_v}+{cc_v}*91 "
            f"{hh_v}={bor_v}({hh_v},{lshift_v}({kk_v},{ll_v})) "
            f"if {band_v}({kk_v},8191)>88 then {ll_v}={ll_v}+13 else {ll_v}={ll_v}+14 end "
            f"while {ll_v}>=8 do "
            f"{ig3_v}[#{ig3_v}+1]={band_v}({hh_v},255) "
            f"{hh_v}={rshift_v}({hh_v},8) "
            f"{ll_v}={ll_v}-8 "
            f"end "
            f"{kk_v}=-1 "
            f"end end "
            f"if {kk_v}>=0 then {ig3_v}[#{ig3_v}+1]={band_v}({bor_v}({hh_v},{lshift_v}({kk_v},{ll_v})),255) end "
            f"return {ig3_v} end "
        )
    elif is_lua51:
        xorb_code = f"local function {xorb_v}({par_a},{par_b}) return {bxor_v}({par_a},{par_b})%4294967296 end "
        qr_code = (
            f"local function {qr_v}({st_v},{par_a},{par_b},{par_c},{par_d}) "
            f"{st_v}[{par_a}]=({st_v}[{par_a}]+{st_v}[{par_b}])%4294967296 "
            f"{st_v}[{par_d}]={lrot_v}({bxor_v}({st_v}[{par_d}],{st_v}[{par_a}]),{rot1}) "
            f"{st_v}[{par_c}]=({st_v}[{par_c}]+{st_v}[{par_d}])%4294967296 "
            f"{st_v}[{par_b}]={lrot_v}({bxor_v}({st_v}[{par_b}],{st_v}[{par_c}]),{rot2}) "
            f"{st_v}[{par_a}]=({st_v}[{par_a}]+{st_v}[{par_b}])%4294967296 "
            f"{st_v}[{par_d}]={lrot_v}({bxor_v}({st_v}[{par_d}],{st_v}[{par_a}]),{rot3}) "
            f"{st_v}[{par_c}]=({st_v}[{par_c}]+{st_v}[{par_d}])%4294967296 "
            f"{st_v}[{par_b}]={lrot_v}({bxor_v}({st_v}[{par_b}],{st_v}[{par_c}]),{rot4}) "
            f"end "
        )
        g3_code = (
            f"local function {g3}({par_ga}) "
            f"if type({par_ga})~='string' then return nil end "
            f"local {al_v}=#{par_ga} "
            f"local {hh_v}=0 local {ll_v}=0 local {kk_v}=-1 "
            f"local {ig3_v}={{}} "
            f"for {iw_v}=1,{al_v},1 do "
            f"local {cc_v}={RA_v}[{sb}({par_ga},{iw_v})] "
            f"if not {cc_v} then return nil end "
            f"{cc_v}={cc_v}-1 "
            f"if {kk_v}<0 then {kk_v}={cc_v} else "
            f"{kk_v}={kk_v}+{cc_v}*91 "
            f"{hh_v}={bor_v}({hh_v},{lshift_v}({kk_v},{ll_v})) "
            f"if {band_v}({kk_v},8191)>88 then {ll_v}={ll_v}+13 else {ll_v}={ll_v}+14 end "
            f"while {ll_v}>=8 do "
            f"{ig3_v}[#{ig3_v}+1]={band_v}({hh_v},255) "
            f"{hh_v}={rshift_v}({hh_v},8) "
            f"{ll_v}={ll_v}-8 "
            f"end "
            f"{kk_v}=-1 "
            f"end end "
            f"if {kk_v}>=0 then {ig3_v}[#{ig3_v}+1]={band_v}({bor_v}({hh_v},{lshift_v}({kk_v},{ll_v})),255) end "
            f"return {ig3_v} end "
        )
    else:
        xorb_code = f"local function {xorb_v}({par_a},{par_b}) return bit32.bxor({par_a},{par_b}) end "
        qr_code = (
            f"local function {qr_v}({st_v},{par_a},{par_b},{par_c},{par_d}) "
            f"{st_v}[{par_a}]=bit32.band({st_v}[{par_a}]+{st_v}[{par_b}],0xFFFFFFFF) "
            f"{st_v}[{par_d}]=bit32.lrotate(bit32.bxor({st_v}[{par_d}],{st_v}[{par_a}]),{rot1}) "
            f"{st_v}[{par_c}]=bit32.band({st_v}[{par_c}]+{st_v}[{par_d}],0xFFFFFFFF) "
            f"{st_v}[{par_b}]=bit32.lrotate(bit32.bxor({st_v}[{par_b}],{st_v}[{par_c}]),{rot2}) "
            f"{st_v}[{par_a}]=bit32.band({st_v}[{par_a}]+{st_v}[{par_b}],0xFFFFFFFF) "
            f"{st_v}[{par_d}]=bit32.lrotate(bit32.bxor({st_v}[{par_d}],{st_v}[{par_a}]),{rot3}) "
            f"{st_v}[{par_c}]=bit32.band({st_v}[{par_c}]+{st_v}[{par_d}],0xFFFFFFFF) "
            f"{st_v}[{par_b}]=bit32.lrotate(bit32.bxor({st_v}[{par_b}],{st_v}[{par_c}]),{rot4}) "
            f"end "
        )
        g3_code = (
            f"local function {g3}({par_ga}) "
            f"if type({par_ga})~='string' then return nil end "
            f"local {al_v}=#{par_ga} "
            f"local {hh_v}=0 local {ll_v}=0 local {kk_v}=-1 "
            f"local {ig3_v}={{}} "
            f"for {iw_v}=1,{al_v},1 do "
            f"local {cc_v}={RA_v}[{sb}({par_ga},{iw_v})] "
            f"if not {cc_v} then return nil end "
            f"{cc_v}={cc_v}-1 "
            f"if {kk_v}<0 then {kk_v}={cc_v} else "
            f"{kk_v}={kk_v}+{cc_v}*91 "
            f"{hh_v}=bit32.bor({hh_v},bit32.lshift({kk_v},{ll_v})) "
            f"if bit32.band({kk_v},8191)>88 then {ll_v}={ll_v}+13 else {ll_v}={ll_v}+14 end "
            f"while {ll_v}>=8 do "
            f"{ig3_v}[#{ig3_v}+1]=bit32.band({hh_v},255) "
            f"{hh_v}=bit32.rshift({hh_v},8) "
            f"{ll_v}={ll_v}-8 "
            f"end "
            f"{kk_v}=-1 "
            f"end end "
            f"if {kk_v}>=0 then {ig3_v}[#{ig3_v}+1]=bit32.band(bit32.bor({hh_v},bit32.lshift({kk_v},{ll_v})),255) end "
            f"return {ig3_v} end "
        )

    return (
        f"--[[\n"
        f"  Protected by Weak Obfuscator v{WEAK_VERSION}\n"
        f"\n"
        f"{WEAK_REPO_URL}\n"
        f"]]\n"
        f'do ("Protected by Melotens Weak Obfuscator."):gsub(".+",function({wm_q_v}){wm_var}={wm_q_v} end) end '
        f"return (function(...) return(function({var_Q},{var_G},{var_B},{var_f},{var_k},{var_V}) "
        + (f"local {detect_var}=false " if detect_var else "")
        + f"{header_prims}"
        f"{drv_prologue}"
        f"{key_field_decls}"
        f"local {sc}=string.char "
        f"{boot_loader}"
        f"{boot_call}"
        f"{key_table_decl}"
        f"{nb_decl}"
        f"{env_bind_lua}"
        f"local {floor_v}=math.floor local {sb}=string.byte local {sc}=string.char "
        f"{xorb_code}"
        f"{qr_code}"
        f"local function {blk_v}({par_counter},{par_n1},{par_n2},{par_n3}) "
        f"local {st_v}={{{c0},{c1},{c2},{c3},"
        f"{key_v}[1],{key_v}[2],{key_v}[3],{key_v}[4],{key_v}[5],{key_v}[6],{key_v}[7],{key_v}[8],"
        f"{par_counter},{par_n1},{par_n2},{par_n3}}} "
        f"local {w_v}={{}} for {iw_v}=1,16,1 do {w_v}[{iw_v}]={st_v}[{iw_v}] end "
        f"for {lu_v}=1,{CHACHA_ROUNDS // 2},1 do "
        f"{qr_v}({w_v},1,5,9,13) {qr_v}({w_v},2,6,10,14) {qr_v}({w_v},3,7,11,15) {qr_v}({w_v},4,8,12,16) "
        f"{qr_v}({w_v},1,6,11,16) {qr_v}({w_v},2,7,12,13) {qr_v}({w_v},3,8,9,14) {qr_v}({w_v},4,5,10,15) "
        f"end "
        f"local {outw_v}={{}} for {iout_v}=1,16,1 do {outw_v}[{iout_v}]=({w_v}[{iout_v}]+{st_v}[{iout_v}])%4294967296 end "
        f"return {outw_v} end "
        f"local function {ks_v}({par_n1},{par_n2},{par_outlen}) "
        f"local {outks_v}={{}} local {cnt_v}=0 local {pos_v}=0 "
        f"while {pos_v}<{par_outlen} do "
        f"local {words_v}={blk_v}({cnt_v},0,{par_n1},{par_n2}) "
        f"for {iks_v}=1,16,1 do "
        f"local {wv_v}={words_v}[{iks_v}] "
        f"{outks_v}[{pos_v}+1]={wv_v}%256 "
        f"{outks_v}[{pos_v}+2]={floor_v}({wv_v}/256)%256 "
        f"{outks_v}[{pos_v}+3]={floor_v}({wv_v}/65536)%256 "
        f"{outks_v}[{pos_v}+4]={floor_v}({wv_v}/16777216)%256 "
        f"{pos_v}={pos_v}+4 "
        f"if {pos_v}>={par_outlen} then break end "
        f"end "
        f"{cnt_v}=({cnt_v}+1)%4294967296 "
        f"end "
        f"return {outks_v} end "
        f"local function {shuffle}() "
        f"local {ci_v}={{}} for {ishuf_v}=33,126,1 do if {ishuf_v}~=34 and({ishuf_v}~=39 and {ishuf_v}~=92) then {ci_v}[#{ci_v}+1]=string.char({ishuf_v}) end end "
        f"local {anw_v}={blk_v}({seeds.get('AS', 2779096485)},{nb_v},{seeds.get('NC', (3266489909, 2654435769))[0]},{seeds.get('NC', (3266489909, 2654435769))[1]}) "
        f"local {ksh_v}={ks_v}({anw_v}[1],{anw_v}[2],#{ci_v}*4) "
        f"for {ishuf2_v}=#{ci_v},2,-1 do "
        f"local {base_v}=({ishuf2_v}-1)*4 "
        f"local {valv_v}={ksh_v}[{base_v}+1]+{ksh_v}[{base_v}+2]*256+{ksh_v}[{base_v}+3]*65536+{ksh_v}[{base_v}+4]*16777216 "
        f"local {jv_v}={valv_v}%{ishuf2_v}+1 "
        f"{ci_v}[{ishuf2_v}],{ci_v}[{jv_v}]={ci_v}[{jv_v}],{ci_v}[{ishuf2_v}] "
        f"end "
        f"return table.concat({ci_v}) end "
        f"local {alpha_v}={shuffle}() "
        f"local {N_v}=#{alpha_v} "
        f"local {RA_v}={{}} "
        f"for {ri_v}=1,{N_v},1 do {RA_v}[{sb}({alpha_v},{ri_v})]={ri_v} end "
        f"{g3_code}"
        f"{inflate_src}"
        f"{hmac_src}"
        f"{mac_field_decls}"
        f"{mac_boot_loader}"
        f"{mac_boot_call}"
        f"{mac_words_table_decl}"
        f"{mac_bytes_build}"
        f"{mac_verify_code}"
        f"{var_k}=function({par_ka_a},{par_ka_b1},{par_ka_b2},{par_ka_b3},{par_ka_b4},{par_ka_d1},{par_ka_d2}) "
        f"local {dd_v}={g3}({par_ka_a}) if not {dd_v} then return nil end "
        f"local {nwords_v}={blk_v}(({par_ka_b3}+{par_ka_b2}*1000003+{par_ka_d1}*7919+{par_ka_d2}*104729)%4294967296,{nb_v},{seeds.get('NC', (3266489909, 2654435769))[0]},{seeds.get('NC', (3266489909, 2654435769))[1]}) "
        f"local {nlo_v}={nwords_v}[1] local {nhi_v}={nwords_v}[2] "
        f"local {ksh_v}={ks_v}({nlo_v},{nhi_v},#{dd_v}) "
        f"local {ig3_v}={{}} for {iw_v}=1,#{dd_v},1 do {ig3_v}[{iw_v}]={xorb_v}({dd_v}[{iw_v}],{ksh_v}[{iw_v}])%256 end "
        f"local {flag_v}={ig3_v}[1] "
        f"local {body_v}={{}} for {bi_v}=2,#{ig3_v},1 do {body_v}[{bi_v}-1]={ig3_v}[{bi_v}] end "
        f"local {decv_v} if {flag_v}==1 then {decv_v}={inflate_fn_v}({body_v}) else {decv_v}={body_v} end "
        f"local {chars_v}={{}} for {ci2_v}=1,#{decv_v},1 do {chars_v}[{ci2_v}]={sc}({decv_v}[{ci2_v}]) end "
        f"local {valv_v}=table.concat({chars_v}) local {result_v} if {par_ka_b1}==1 then {result_v}={valv_v} elseif {par_ka_b1}==2 then local {nv_v}=tonumber({valv_v}) {result_v}={nv_v}==nil and 0 or {nv_v} elseif {par_ka_b1}==3 then {result_v}={valv_v}=='1' end return {result_v} end "
    ), {"ks": ks_v, "xorb": xorb_v, "nb": nb_v, "sc": sc, "blk": blk_v, "inflate_tables": inflate_tables, "g3": g3, "key": key_v, "hmac256": hmac_fn_v, "mac_verify": mac_verify_v, "mac_bytes": mac_bytes_v}

def build_luajit_polyfill():
    return ""

def build_lua51_polyfill():
    return ""

def build_lua52_polyfill():
    return ""

def build_lua53_polyfill():
    return ""

def build_lua54_polyfill():
    return ""

def build_lua55_polyfill():
    return ""

def build_fivem_polyfill():
    return ""

def build_glua_polyfill():
    return ""

def build_vm_dispatch(rng):
    import re
    ops = {
        "add":    ("s,m", "s+m"),
        "sub":    ("s,m", "s-m"),
        "mul":    ("s,m", "s*m"),
        "div":    ("s,m", "s/m"),
        "mod":    ("s,m", "s%m"),
        "pow":    ("s,m", "s^m"),
        "unm":    ("s",   "-s"),
        "len":    ("s",   "#s"),
        "concat": ("s,m", "s..m"),
        "eq":     ("s,m", "s==m"),
        "ne":     ("s,m", "s~=m"),
        "lt":     ("s,m", "s<m"),
        "le":     ("s,m", "s<=m"),
        "gt":     ("s,m", "s>m"),
        "ge":     ("s,m", "s>=m"),
        "not":    ("s",   "not s"),
        "index":  ("s,m", "s[m]"),
        "tostr":  ("s",   'tostring(s) or s..""'),
        "toadd0": ("s",   "s+0"),
        "isnan":  ("s,m", "m==m"),
        "ternary":("s,m", "s~=nil and s or m"),
    }

    seen_hashes = set()
    all_keys = []
    hashes = {}
    op_of_entries = []
    canary_add_hash = None
    canary_concat_hash = None
    for op_name, (params, expr) in ops.items():
        count = rng.randint(3, 8)
        for _ in range(count):
            h = rng.randint(0x10000000, 0xFFFFFFFF)
            while h in seen_hashes:
                h = rng.randint(0x10000000, 0xFFFFFFFF)
            seen_hashes.add(h)
            all_keys.append(h)
            hashes[op_name] = h
            op_of_entries.append(f"[{h}]='{op_name}'")
            if op_name == "add":
                canary_add_hash = h
            elif op_name == "concat":
                canary_concat_hash = h

    expected_count = len(all_keys)
    expected_sum = sum(all_keys) % 0x100000000
    expected_xor = 0
    for k in all_keys:
        expected_xor ^= k
    hashes["__meta__"] = (expected_count, expected_sum, expected_xor)

    rng.shuffle(op_of_entries)

    op_of_v   = gen_name()
    xorb_v    = gen_name()
    mk_v      = gen_name()
    proxy_v   = gen_name()
    verify_v  = gen_name()
    op_v      = gen_name()
    cnt_v     = gen_name()
    sum_v     = gen_name()
    xorv_v    = gen_name()
    kk_v      = gen_name()
    fok_v     = gen_name()
    h1ok_v    = gen_name()
    h1r_v     = gen_name()
    h2ok_v    = gen_name()
    h2r_v     = gen_name()
    xa_v      = gen_name()
    xb_v      = gen_name()
    xr_v      = gen_name()
    xbit_v    = gen_name()
    xda_v     = gen_name()
    xdb_v     = gen_name()

    mk_cases = []
    for op_name, (params, expr) in ops.items():
        ps = gen_name()
        pm = gen_name()
        real_params = ps if params == "s" else f"{ps},{pm}"
        real_expr = re.sub(r'\bs\b', ps, expr)
        if params != "s":
            real_expr = re.sub(r'\bm\b', pm, real_expr)
        mk_cases.append(
            f"if {op_v}=='{op_name}' then return function({real_params}) return {real_expr} end "
        )
    mk_body = "end ".join(mk_cases) + "end "

    dispatch_expr = (
        f"(function() "
        f"local {op_of_v}={{{';'.join(op_of_entries)}}} "
        f"local function {xorb_v}({xa_v},{xb_v}) "
        f"local {xr_v},{xbit_v}=0,1 "
        f"while {xa_v}>0 or {xb_v}>0 do "
        f"local {xda_v},{xdb_v}={xa_v}%2,{xb_v}%2 "
        f"if {xda_v}~={xdb_v} then {xr_v}={xr_v}+{xbit_v} end "
        f"{xa_v}=({xa_v}-{xda_v})/2 {xb_v}=({xb_v}-{xdb_v})/2 {xbit_v}={xbit_v}*2 "
        f"end "
        f"return {xr_v} end "
        f"local function {mk_v}({op_v}) "
        f"{mk_body}"
        f"end "
        f"local {proxy_v}=setmetatable({{}},{{__index=function(_,{kk_v}) "
        f"local {op_v}={op_of_v}[{kk_v}] "
        f"if {op_v}==nil then return nil end "
        f"return {mk_v}({op_v}) end}}) "
        f"local function {verify_v}() "
        f"local {cnt_v},{sum_v},{xorv_v}=0,0,0 "
        f"for {kk_v} in pairs({op_of_v}) do "
        f"{cnt_v}={cnt_v}+1 "
        f"{sum_v}=({sum_v}+{kk_v})%4294967296 "
        f"{xorv_v}={xorb_v}({xorv_v},{kk_v}) "
        f"end "
        f"local {fok_v}=true "
        f"local {h1ok_v},{h1r_v}=pcall(function() return {proxy_v}[{canary_add_hash}](7,5) end) "
        f"if not {h1ok_v} or {h1r_v}~=12 then {fok_v}=false end "
        f"local {h2ok_v},{h2r_v}=pcall(function() return {proxy_v}[{canary_concat_hash}]('ab','cd') end) "
        f"if not {h2ok_v} or {h2r_v}~='abcd' then {fok_v}=false end "
        f"return {cnt_v},{sum_v},{xorv_v},{fok_v} end "
        f"return {proxy_v},{verify_v} "
        f"end)()"
    )
    return dispatch_expr, hashes

def build_anti_tamper_v1(seeds, rng, var_k, encode_fn, detect_var=None, level="full"):
    if level not in ("full", "minimal", "none"):
        level = "full"
    if level == "none":
        return ""

    kill_v  = gen_name()
    db_v    = gen_name()
    t0_v    = gen_name()
    t1_v    = gen_name()
    ti_v    = gen_name()
    acc_v   = gen_name()
    loop2_v = gen_name()
    ev_v    = gen_name()
    mt_v    = gen_name()
    tb_v    = gen_name()
    trap_v  = gen_name()
    nstr_v  = gen_name()
    fnparam_x_v = gen_name()
    ok_v    = gen_name()
    er_v    = gen_name()
    fn_v    = gen_name()
    ch_v    = gen_name()
    hk_v    = gen_name()
    le_v    = gen_name()
    lok1_v  = gen_name()
    lenv1_v = gen_name()
    lok2_v  = gen_name()
    lenv2_v = gen_name()
    lfn_v   = gen_name()
    ln_v    = gen_name()
    lk_v    = gen_name()
    lreq_v  = gen_name()
    lres_v  = gen_name()
    sus_v   = gen_name()
    dc_v    = gen_name()
    otype_v = gen_name()
    opcall_v = gen_name()
    oerror_v = gen_name()
    ostr_v  = gen_name()
    odbg_v  = gen_name()
    dfn_v   = gen_name()
    dmp_v   = gen_name()

    m1 = rng.randint(0x2000, 0xEFFF)
    m2 = rng.randint(0x2000, 0xEFFF)
    m3 = rng.randint(0x2000, 0xEFFF)
    timing_limit = 3.0
    loop_count   = 100000

    executor_globals = [
    ]

    debugger_names = [
        "MobDebug", "remdebug", "RemDebug", "LuaSocket",
        "ldb", "__debugger", "BreakpointHook",
    ]

    lune_modules = [
        "@lune/datetime", "@lune/fs", "@lune/luau", "@lune/net",
        "@lune/process", "@lune/regex", "@lune/roblox", "@lune/serde",
        "@lune/stdio", "@lune/task",
        "datetime", "fs", "luau", "net",
        "process", "regex", "roblox", "serde", "stdio", "task",
        "@lune/date", "@lune/fs/promises", "@lune/stream", "@lune/url",
        "@lune/path", "@lune/child_process", "@lune/encoding",
        "@lune/compression", "@lune/base64", "@lune/random", "@lune/utf8",
        "@lune/hex", "@lune/format", "@lune/fetch", "@lune/timer",
        "@lune/cli", "@lune/ini", "@lune/toml", "@lune/yaml",
        "@lune/discord", "@lune/scheduler", "@lune/cors", "@lune/profiler",
        "@lune/repl", "@lune/terminal", "@lune/assert", "@lune/bench",
        "@lune/buffer", "@lune/cache", "@lune/clipboard", "@lune/color",
        "@lune/config", "@lune/datastore", "@lune/diff", "@lune/dns",
        "@lune/env", "@lune/event", "@lune/expect", "@lune/glob",
        "@lune/html", "@lune/http", "@lune/jwt", "@lune/log",
        "@lune/markdown", "@lune/mime", "@lune/mysql", "@lune/robot",
        "@lune/semver", "@lune/shell", "@lune/signal", "@lune/socket",
        "@lune/sqlite", "@lune/test", "@lune/uuid", "@lune/worker",
        "@lune/crypto",
    ]

    lute_modules = [
        "@lute/fs", "@lute/net", "@lute/task", "@lute/process",
        "@lute/crypto", "@lute/luau", "@lute/vm", "@lute/time",
        "@std/fs", "@std/net", "@std/task", "@std/process",
        "@std/crypto", "@std/luau", "@std/io", "@std/testing",
        "@std/assert", "@std/lint",
        "@lute/date", "@lute/stream", "@lute/url", "@lute/path",
        "@lute/encoding", "@lute/compression", "@lute/serde",
        "@lute/base64", "@lute/random", "@lute/utf8", "@lute/hex",
        "@lute/format", "@lute/timer", "@lute/cli", "@lute/ini",
        "@lute/toml", "@lute/yaml", "@lute/discord", "@lute/scheduler",
        "@lute/cors", "@lute/profiler", "@lute/repl", "@lute/terminal",
        "@lute/roblox", "@lute/assert", "@lute/bench", "@lute/buffer",
        "@lute/cache", "@lute/clipboard", "@lute/color", "@lute/config",
        "@lute/datastore", "@lute/diff", "@lute/dns", "@lute/env",
        "@lute/event", "@lute/expect", "@lute/glob", "@lute/html",
        "@lute/http", "@lute/jwt", "@lute/log", "@lute/markdown",
        "@lute/mime", "@lute/mysql", "@lute/regex", "@lute/robot",
        "@lute/semver", "@lute/shell", "@lute/signal", "@lute/socket",
        "@lute/sqlite", "@lute/test", "@lute/uuid", "@lute/worker",
        "@testez", "@jsdotlua/jest",
    ]

    js_env_globals = [
        "wally", "rojo", "selene", "darklua", "luau_lsp", "remodel",
        "tarmac", "stylua", "lemur", "busted", "luaunit", "telescope",
        "plugin", "fetch", "console", "setTimeout", "setInterval",
        "Buffer", "AbortController", "AbortSignal", "clearInterval",
        "clearTimeout", "crypto", "performance", "global", "Headers",
        "Request", "Response", "TextDecoder", "TextEncoder",
        "atob", "btoa", "self", "FormData", "Blob", "File",
        "URLSearchParams", "Event", "CustomEvent", "structuredClone",
        "__dirname", "__filename", "alert", "confirm", "prompt",
        "navigator", "location", "history", "window", "document",
        "XMLHttpRequest", "EventTarget", "MessageChannel",
        "BroadcastChannel", "queueMicrotask", "reportError",
        "DOMException", "requestAnimationFrame", "cancelAnimationFrame",
        "matchMedia", "postMessage", "Worker", "SharedWorker",
        "ServiceWorker", "IndexedDB", "localStorage", "sessionStorage",
        "caches", "Cache", "CacheStorage", "globalThis", "URL",
        "FileReader", "FileList", "FileSystem", "DirectoryEntry",
        "DOMError", "DOMImplementation", "DOMTokenList",
        "DocumentFragment", "Element", "HTMLElement", "HTMLDocument",
        "Node", "NodeList", "MouseEvent", "KeyboardEvent", "FocusEvent",
        "UIEvent", "WheelEvent", "CompositionEvent", "DragEvent",
        "ClipboardEvent", "PointerEvent", "TouchEvent", "GamepadEvent",
        "MediaQueryList", "MediaQueryListEvent",
        "Screen", "History", "Location", "Navigator", "BarProp",
        "External", "ApplicationCache", "Storage", "StorageEvent",
        "CloseEvent", "MessageEvent", "ErrorEvent", "PopStateEvent",
        "HashChangeEvent", "PageTransitionEvent", "PromiseRejectionEvent",
        "BeforeUnloadEvent", "SecurityPolicyViolationEvent",
        "XMLHttpRequestEventTarget", "XMLHttpRequestUpload", "FetchEvent",
        "ServiceWorkerRegistration", "ServiceWorkerGlobalScope",
        "WorkerGlobalScope", "DedicatedWorkerGlobalScope",
        "SharedWorkerGlobalScope", "Worklet", "AudioWorklet",
        "PaintWorklet", "LayoutWorklet", "AnimationWorklet",
        "CSS", "CSSStyleDeclaration", "CSSStyleSheet", "StyleSheet",
        "StyleSheetList", "StyleMedia", "MediaList", "MediaError",
        "MediaSource", "SourceBuffer", "SourceBufferList", "TextTrack",
        "TextTrackList", "TextTrackCue", "VTTCue", "VTTRegion",
        "CanvasRenderingContext2D", "CanvasGradient", "CanvasPattern",
        "ImageBitmap", "ImageBitmapRenderingContext", "OffscreenCanvas",
        "HTMLCanvasElement", "HTMLImageElement", "HTMLVideoElement",
        "HTMLAudioElement", "HTMLMediaElement", "HTMLSourceElement",
        "HTMLTrackElement", "HTMLFormElement", "HTMLInputElement",
        "HTMLButtonElement", "HTMLSelectElement", "HTMLOptionElement",
        "HTMLTextAreaElement", "HTMLLabelElement", "HTMLFieldSetElement",
        "HTMLLegendElement", "HTMLDataListElement", "HTMLOutputElement",
        "HTMLProgressElement", "HTMLMeterElement", "HTMLDetailsElement",
        "HTMLDialogElement", "HTMLMenuElement", "HTMLMenuItemElement",
        "HTMLSummaryElement", "HTMLDivElement", "HTMLSpanElement",
        "HTMLHeadingElement", "HTMLParagraphElement", "HTMLPreElement",
        "HTMLQuoteElement", "HTMLOListElement", "HTMLUListElement",
        "HTMLLIElement", "HTMLDListElement", "HTMLDTElement",
        "HTMLDDElement", "HTMLTableElement", "HTMLTableCaptionElement",
        "HTMLTableColElement", "HTMLTableSectionElement",
        "HTMLTableRowElement", "HTMLTableCellElement",
        "HTMLTableDataCellElement", "HTMLTableHeaderCellElement",
        "HTMLFrameSetElement", "HTMLFrameElement", "HTMLIFrameElement",
        "HTMLEmbedElement", "HTMLObjectElement", "HTMLParamElement",
        "HTMLMapElement", "HTMLAreaElement", "HTMLScriptElement",
        "HTMLNoScriptElement", "HTMLStyleElement", "HTMLLinkElement",
        "HTMLBaseElement", "HTMLHeadElement", "HTMLTitleElement",
        "HTMLMetaElement", "HTMLBodyElement", "HTMLHtmlElement",
        "HTMLUnknownElement",
        "SVGElement", "SVGGraphicsElement", "SVGSVGElement",
        "SVGRectElement", "SVGCircleElement", "SVGEllipseElement",
        "SVGLineElement", "SVGPolylineElement", "SVGPolygonElement",
        "SVGPathElement", "SVGTextElement", "SVGTSpanElement",
        "SVGTextPathElement", "SVGImageElement", "SVGForeignObjectElement",
        "SVGDefsElement", "SVGGElement", "SVGSymbolElement",
        "SVGUseElement", "SVGMarkerElement", "SVGClipPathElement",
        "SVGMaskElement", "SVGLinearGradientElement",
        "SVGRadialGradientElement", "SVGStopElement", "SVGPatternElement",
        "SVGScriptElement", "SVGStyleElement", "SVGAnimateElement",
        "SVGAnimateMotionElement", "SVGAnimateTransformElement",
        "SVGSetElement", "SVGMetadataElement", "SVGViewElement",
        "SVGSwitchElement", "SVGDescElement", "SVGTitleElement",
    ]

    def enc_call(name):
        enc, cid, s0, s2, s3 = encode_fn(name)
        return f'{var_k}("{enc}",1,{s0},{cid},{cid},{s2},{s3})'

    dc = " ".join(
        f"if rawget({ev_v},{enc_call(dn)})~=nil then {detect_var}=true {kill_v}() end"
        for dn in debugger_names
    )

    exec_checks = " ".join(
        f"if rawget({ev_v},{enc_call(eg)})~=nil then {detect_var}=true {kill_v}() end"
        for eg in executor_globals
    )

    lune_check_g = " ".join(
        f"if {le_v}[{enc_call(m)}]~=nil then {sus_v}={sus_v}+1 end"
        for m in lune_modules
    )

    lute_check_g = " ".join(
        f"if {le_v}[{enc_call(m)}]~=nil then {sus_v}={sus_v}+1 end"
        for m in lute_modules
    )

    lune_check_req = " ".join(
        f"do local {lok1_v},{lres_v}=pcall({lreq_v},{enc_call(m)}) if {lok1_v} and {lres_v}~=nil then {sus_v}={sus_v}+1 end end"
        for m in lune_modules
    )

    lute_check_req = " ".join(
        f"do local {lok1_v},{lres_v}=pcall({lreq_v},{enc_call(m)}) if {lok1_v} and {lres_v}~=nil then {sus_v}={sus_v}+1 end end"
        for m in lute_modules
    )

    js_env_check_g = " ".join(
        f"if {le_v}[{enc_call(m)}]~=nil then {sus_v}={sus_v}+1 end"
        for m in js_env_globals
    )

    melodie_messages = [
        "Melodie doesn't approve of skidding be a good boy",
        "Melodie caught you tampering with the bytecode :3",
        "Meloten and Melodie protect this territory",
        "Melodie says: reverse engineering strictly prohibited",
        "Melodie detected an unauthorized debugger or hook",
    ]
    decoy_message = rng.choice(melodie_messages)
    decoy_enc = enc_call(decoy_message)

    def build_kill_v(spam_v, spam_i_v, spam_n_v, decoy_expr, detect_var=None):
        variant = rng.randint(1, 4)
        wait_expr = rng.choice([
            "if task then task.wait(0) elseif coroutine then coroutine.yield() end",
            "if coroutine then coroutine.yield() elseif task then task.wait(0) end",
            "if wait then wait(0) elseif task then task.wait(0) end",
        ])
        junk1 = rng.randint(1000, 9999)
        junk2 = rng.randint(1000, 9999)
        set_detect = f"{detect_var}=true " if detect_var else ""
        spam_stmt = (
            f"{set_detect}"
            f"if not {spam_v} then {spam_v}=true "
            f"local {spam_n_v}=math.random(5,10) "
            f"for {spam_i_v}=1,{spam_n_v} do print({decoy_expr}) end end "
        )
        loop_v = gen_name()
        cnt2_v = gen_name()
        f1_v   = gen_name()
        f2_v   = gen_name()
        melodie_tick = f"print({decoy_expr}) "
        if variant == 1:
            return f"function() {spam_stmt} error('',0) local {loop_v}=true while {loop_v} do {melodie_tick}{wait_expr} error('',0) end end"
        elif variant == 2:
            return f"function() {spam_stmt} local {cnt2_v}={junk1} while true do {cnt2_v}={cnt2_v}+1 {melodie_tick}{wait_expr} if {cnt2_v}>{junk1} then error('',0) end end end"
        elif variant == 3:
            return f"function() {spam_stmt} local {cnt2_v}=0 repeat {cnt2_v}={cnt2_v}+1 {melodie_tick}{wait_expr} error('',0) until {cnt2_v}<0 end"
        else:
            return f"function() {spam_stmt} local {f1_v} local {f2_v}=function() {melodie_tick}{wait_expr} error('',0) return {f1_v}() end {f1_v}={f2_v} return {f2_v}() end"

    spam_v   = gen_name()
    spam_i_v = gen_name()
    spam_n_v = gen_name()
    kill_body = build_kill_v(spam_v, spam_i_v, spam_n_v, decoy_enc, detect_var=detect_var)

    err_probe_marker = f"__mv_{rng.randint(100000,999999)}_{secrets.token_hex(6)}"
    probe_v  = gen_name()
    ic1_v    = gen_name()
    ic1ok_v  = gen_name()
    ic1res_v = gen_name()
    loopvar_v = gen_name()

    err_probe_check = (
        f"do local {probe_v}=function({fn_v}) "
        f"local {ok_v},{er_v}={opcall_v}({fn_v}) "
        f"if {otype_v}({er_v})~='string' then return false end "
        f"return string.find({er_v},'{err_probe_marker}')~=nil end "
        f"local {ic1_v}=true "
        f"for {loopvar_v}=1,5 do "
        f"if not {probe_v}(function() {oerror_v}('{err_probe_marker}') end) then {ic1_v}=false end "
        f"end "
        f"if not {ic1_v} then {detect_var}=true {kill_v}() end "
        f"end "
    )

    idc_f1_v  = gen_name()
    idc_f2_v  = gen_name()
    idc_s1a_v = gen_name()
    idc_s1b_v = gen_name()
    idc_s2a_v = gen_name()
    idc_s2b_v = gen_name()
    idc_ok1_v = gen_name()
    idc_ok2_v = gen_name()
    idc_l1_v  = gen_name()
    idc_l2_v  = gen_name()

    identity_consistency_check = (
        f"do local {idc_f1_v}=function() end local {idc_f2_v}=function() end "
        f"local {idc_s1a_v}={ostr_v}({idc_f1_v}) local {idc_s2a_v}={ostr_v}({idc_f2_v}) "
        f"local {idc_s1b_v}={ostr_v}({idc_f1_v}) local {idc_s2b_v}={ostr_v}({idc_f2_v}) "
        f"if {idc_s1a_v}~={idc_s1b_v} then {detect_var}=true {kill_v}() end "
        f"if {idc_s2a_v}~={idc_s2b_v} then {detect_var}=true {kill_v}() end "
        f"if {idc_s1a_v}=={idc_s2a_v} then {detect_var}=true {kill_v}() end "
        f"if {odbg_v} and {odbg_v}.info then "
        f"local {idc_ok1_v},{idc_l1_v}={opcall_v}({odbg_v}.info,{idc_f1_v},'l') "
        f"local {idc_ok2_v},{idc_l2_v}={opcall_v}({odbg_v}.info,{idc_f1_v},'l') "
        f"if {idc_ok1_v} and {idc_ok2_v} and {otype_v}({idc_l1_v})=='number' and {otype_v}({idc_l2_v})=='number' and {idc_l1_v}~={idc_l2_v} then {detect_var}=true {kill_v}() end "
        f"end end "
    )

    stat_n_v   = gen_name()
    stat_acc1_v = gen_name()
    stat_acc2_v = gen_name()
    stat_len_v = gen_name()
    stat_pos_v = gen_name()
    stat_val_v = gen_name()
    stat_should_v = gen_name()
    stat_arr_v = gen_name()
    stat_i_v   = gen_name()
    stat_tmp_v = gen_name()
    stat_j_v   = gen_name()

    statistical_check = (
        f"do local {stat_n_v}=math.random(8,24) "
        f"local {stat_acc1_v}=0 local {stat_acc2_v}=0 "
        f"for {stat_i_v}=1,{stat_n_v} do "
        f"local {stat_len_v}=math.random(1,64) "
        f"local {stat_val_v}=math.random(0,255) "
        f"local {stat_pos_v}=math.random(1,{stat_len_v}) "
        f"local {stat_should_v}=math.random(1,2)==1 "
        f"local {stat_arr_v}={{{opcall_v}(function() "
        f"if {stat_should_v} then {oerror_v}('{err_probe_marker}_S',0) end "
        f"local {stat_tmp_v}={{}} for {stat_j_v}=1,{stat_len_v} do {stat_tmp_v}[{stat_j_v}]=math.random(0,255) end "
        f"{stat_tmp_v}[{stat_pos_v}]={stat_val_v} return {stat_tmp_v}[{stat_pos_v}] end)}} "
        f"if {stat_should_v} then "
        f"if {stat_arr_v}[1]~=false then {detect_var}=true {kill_v}() end "
        f"else "
        f"if {stat_arr_v}[1]~=true then {detect_var}=true {kill_v}() end "
        f"{stat_acc1_v}=({stat_acc1_v}+{stat_arr_v}[2])%256 "
        f"{stat_acc2_v}=({stat_acc2_v}+{stat_val_v})%256 "
        f"end "
        f"end "
        f"if {stat_acc1_v}~={stat_acc2_v} then {detect_var}=true {kill_v}() end "
        f"end "
    )

    phys_part_v = gen_name()
    phys_cam_v = gen_name()
    phys_ok_v = gen_name()
    phys_bv_v = gen_name()
    phys_vel_v = gen_name()
    phys_bp_v = gen_name()
    phys_y_v = gen_name()
    phys_fall_v = gen_name()
    phys_vy_v = gen_name()
    phys_g_v = gen_name()
    phys_lt_v = gen_name()
    phys_player_v = gen_name()
    phys_thread_v = gen_name()
    phys_a_v = gen_name()
    phys_b_v = gen_name()
    phys_okmt_v = gen_name()
    phys_v1_v = gen_name()
    phys_v2_v = gen_name()
    phys_mt_v = gen_name()
    phys_t_v = gen_name()
    phys_vely_v = gen_name()
    phys_bp2_v = gen_name()
    phys_mtval_v = gen_name()
    phys_part2_v = gen_name()
    phys_okpart_v = gen_name()
    phys_oksettings_v = gen_name()
    phys_settings_v = gen_name()

    roblox_behavior_check = (
        f"do local {phys_ok_v}={opcall_v}(function() "
        f"local {phys_part_v}=Instance.new('Part') "
        f"{phys_part_v}.Shape=Enum.PartType.Cylinder "
        f"{phys_part_v}.Parent=workspace "
        f"if {phys_part_v}.Parent~=workspace then {detect_var}=true {kill_v}() end "
        f"if {phys_part_v}.Shape~=Enum.PartType.Cylinder then {detect_var}=true {kill_v}() end "
        f"{phys_part_v}:Destroy() "
        f"if not {opcall_v}(function() return workspace.CurrentCamera.CFrame:Inverse() end) then {detect_var}=true {kill_v}() end "
        f"if not {opcall_v}(function() local {phys_v1_v}=Vector3.new(1,2,3) local {phys_v2_v}=Vector3.new(1.0001,2.0001,3.0001) return {phys_v1_v}:FuzzyEq({phys_v2_v}) end) then {detect_var}=true {kill_v}() end "
        f"local {phys_player_v}=game.Players.LocalPlayer "
        f"if {otype_v}({phys_player_v})~='userdata' or typeof({phys_player_v})~='Instance' or not {phys_player_v}.Name or not {phys_player_v}.Parent or not {phys_player_v}.Parent.Name then {detect_var}=true {kill_v}() end "
        f"local {phys_thread_v}=task.spawn(function() end) "
        f"task.cancel({phys_thread_v}) "
        f"if {otype_v}({phys_thread_v})~='thread' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(typeof)~='function' then {detect_var}=true {kill_v}() end "
        f"if typeof({{}})~='table' then {detect_var}=true {kill_v}() end "
        f"if typeof(game)~='Instance' then {detect_var}=true {kill_v}() end "
        f"local {phys_okmt_v},{phys_mtval_v}={opcall_v}(function() local {phys_t_v}={{}} local {phys_mt_v}={{__index={{a=1}}}} setmetatable({phys_t_v},{phys_mt_v}) return {phys_t_v}.a end) "
        f"if not {phys_okmt_v} or {phys_mtval_v}~=1 then {detect_var}=true {kill_v}() end "
        f"local {phys_okpart_v},{phys_part2_v}={opcall_v}(function() return Instance.new('Part') end) "
        f"if not {phys_okpart_v} or typeof({phys_part2_v})~='Instance' then {detect_var}=true {kill_v}() end "
        f"local {phys_oksettings_v},{phys_settings_v}={opcall_v}(function() return settings() end) "
        f"if not {phys_oksettings_v} or {otype_v}({phys_settings_v})~='userdata' then {detect_var}=true {kill_v}() end "
        f"local {phys_bv_v}=Instance.new('Part') "
        f"{phys_bv_v}.Anchored=false "
        f"{phys_bv_v}.Parent=workspace "
        f"local {phys_vel_v}=Instance.new('BodyVelocity',{phys_bv_v}) "
        f"{phys_vel_v}.Velocity=Vector3.new(0,10,0) "
        f"task.wait(0.2) "
        f"local {phys_vely_v}={phys_bv_v}.AssemblyLinearVelocity "
        f"{phys_bv_v}:Destroy() "
        f"if not ({phys_vely_v} and {phys_vely_v}.Y>1) then {detect_var}=true {kill_v}() end "
        f"local {phys_bp_v}=Instance.new('Part') "
        f"{phys_bp_v}.Position=Vector3.new(0,10,0) "
        f"{phys_bp_v}.Anchored=false "
        f"{phys_bp_v}.Parent=workspace "
        f"local {phys_bp2_v}=Instance.new('BodyPosition',{phys_bp_v}) "
        f"{phys_bp2_v}.Position=Vector3.new(0,50,0) "
        f"{phys_bp2_v}.D=1000 {phys_bp2_v}.P=10000 "
        f"{phys_bp2_v}.MaxForce=Vector3.new(0,4000,0) "
        f"task.wait(0.3) "
        f"local {phys_y_v}={phys_bp_v}.Position.Y "
        f"{phys_bp_v}:Destroy() "
        f"if not ({phys_y_v}>20) then {detect_var}=true {kill_v}() end "
        f"local {phys_fall_v}=Instance.new('Part') "
        f"{phys_fall_v}.Anchored=false "
        f"{phys_fall_v}.Position=Vector3.new(0,20,0) "
        f"{phys_fall_v}.Parent=workspace "
        f"task.wait(0.3) "
        f"local {phys_vy_v}={phys_fall_v}.AssemblyLinearVelocity.Y "
        f"{phys_fall_v}:Destroy() "
        f"local {phys_g_v}=-workspace.Gravity*0.3 "
        f"if not ({phys_vy_v} and math.abs({phys_vy_v}-{phys_g_v})<5) then {detect_var}=true {kill_v}() end "
        f"end) "
        f"if not {phys_ok_v} then {detect_var}=true {kill_v}() end "
        f"end "
    )

    http_v      = gen_name()
    http_ok_v   = gen_name()
    j1_ok_v     = gen_name()
    j1_res_v    = gen_name()
    j2_ok_v     = gen_name()
    j3_ok_v     = gen_name()
    j4_ok_v     = gen_name()
    part3_v     = gen_name()
    name_ok_v   = gen_name()
    name_res_v  = gen_name()
    grawmt_v    = gen_name()
    udim_v      = gen_name()
    coro_v      = gen_name()
    part4_v     = gen_name()
    shape1_ok_v = gen_name()
    shape2_ok_v = gen_name()
    pkg_v       = gen_name()
    lt_v        = gen_name()
    lt_ok_v     = gen_name()
    lt_ent_v    = gen_name()
    lt_key_v    = gen_name()
    lt_val_v    = gen_name()
    lt_lang_v   = gen_name()
    lt_exp_v    = gen_name()
    lt_expl_v   = gen_name()

    lt_langs = ["fr", "es", "de", "pt", "ru"]
    lt_words = {
        "greeting": ("Hello", {"fr": "Bonjour", "es": "Hola", "de": "Hallo", "pt": "Ola", "ru": "Privet"}),
        "farewell": ("Goodbye", {"fr": "Au revoir", "es": "Adios", "de": "Auf Wiedersehen", "pt": "Adeus", "ru": "Do svidaniya"}),
        "thankyou": ("Thank you", {"fr": "Merci", "es": "Gracias", "de": "Danke", "pt": "Obrigado", "ru": "Spasibo"}),
    }

    def lt_entries_literal():
        parts = []
        for key, (source, vals) in lt_words.items():
            vpairs = ",".join(f"[{enc_call(k)}]={enc_call(v)}" for k, v in vals.items())
            vpairs = f"[{enc_call('en')}]={enc_call(source)}," + vpairs
            parts.append(
                f"{{[{enc_call('Key')}]={enc_call(key)},[{enc_call('Source')}]={enc_call(source)},[{enc_call('Values')}]={{{vpairs}}}}}"
            )
        return "{" + ",".join(parts) + "}"

    def lt_expected_literal():
        parts = []
        for key, (_source, vals) in lt_words.items():
            vpairs = ",".join(f"[{enc_call(k)}]={enc_call(v)}" for k, v in vals.items())
            parts.append(f"[{enc_call(key)}]={{{vpairs}}}")
        return "{" + ",".join(parts) + "}"

    extra_sandbox_check = (
        f"do local {http_ok_v},{http_v}={opcall_v}(function() return game:GetService('HttpService') end) "
        f"if not {http_ok_v} or not {http_v} then {detect_var}=true {kill_v}() end "
        f"local {j1_ok_v},{j1_res_v}={opcall_v}(function() return {http_v}:JSONEncode({{{ostr_v}(1)}}) end) "
        f"if not {j1_ok_v} then {detect_var}=true {kill_v}() end "
        f"local {j2_ok_v}={opcall_v}(function() return {http_v}:JSONDecode({j1_res_v}) end) "
        f"if not {j2_ok_v} then {detect_var}=true {kill_v}() end "
        f"local {j3_ok_v}={opcall_v}(function() return {http_v}:GenerateGUID(false) end) "
        f"if not {j3_ok_v} then {detect_var}=true {kill_v}() end "
        f"local {j4_ok_v}={opcall_v}(function() return {http_v}:UrlEncode('a b') end) "
        f"if not {j4_ok_v} then {detect_var}=true {kill_v}() end "
        f"end "
        f"do local _,{part3_v}={opcall_v}(Instance.new,'Part') "
        f"local {name_ok_v},{name_res_v}={opcall_v}(function() return {part3_v}.Name end) "
        f"if not {name_ok_v} or {name_res_v}~='Part' then {detect_var}=true {kill_v}() end "
        f"if {part3_v} and {part3_v}.Destroy then {part3_v}:Destroy() end "
        f"end "
        f"do local {udim_v}=UDim2.fromOffset(10,5) "
        f"if {udim_v}.X.Offset~=10 or {udim_v}.Y.Offset~=5 then {detect_var}=true {kill_v}() end "
        f"end "
        f"do local {coro_v}=function() return 1 end "
        f"if {odbg_v} and {odbg_v}.info then local {ok_v},{er_v}={opcall_v}({odbg_v}.info,{coro_v},'sl') if {ok_v} and ({er_v}=='[C]') then {detect_var}=true {kill_v}() end end "
        f"end "
        f"if Enum.PartType.Cylinder.Name~='Cylinder' then {detect_var}=true {kill_v}() end "
        f"if Enum.PartType.Cylinder.Value~=2 then {detect_var}=true {kill_v}() end "
        f"if {ostr_v}(Enum.PartType.Cylinder.EnumType)~='PartType' then {detect_var}=true {kill_v}() end "
        f"do local {part4_v}=Instance.new('Part') "
        f"local {shape1_ok_v}={opcall_v}(function() {part4_v}.Shape=Enum.PartType.Cylinder end) "
        f"local {shape2_ok_v}={opcall_v}(function() {part4_v}.Shape='Cylinder' end) "
        f"if not {shape1_ok_v} or not {shape2_ok_v} then {detect_var}=true {kill_v}() end "
        f"{part4_v}:Destroy() "
        f"end "
        f"do local {pkg_v}=package "
        f"if {otype_v}({pkg_v})=='table' then "
        f"if rawget({pkg_v},{enc_call('lune')}) or rawget({pkg_v},{enc_call('lute')}) or rawget({pkg_v},{enc_call('wally')}) or rawget({pkg_v},{enc_call('rojo')}) or rawget({pkg_v},{enc_call('config')}) then {detect_var}=true {kill_v}() end "
        f"end end "
        f"if os and os.execute~=nil then {detect_var}=true {kill_v}() end "
        f"if io and io.open and io.read then {detect_var}=true {kill_v}() end "
        f"do local {lt_v}=Instance.new('LocalizationTable') "
        f"{lt_v}.SourceLocaleId='en' "
        f"{lt_v}:SetEntries({lt_entries_literal()}) "
        f"local {lt_exp_v}={lt_expected_literal()} "
        f"local {lt_ok_v}=true "
        f"for _,{lt_ent_v} in ipairs({lt_v}:GetEntries()) do "
        f"local {lt_key_v}={lt_ent_v}.Key "
        f"local {lt_expl_v}={lt_exp_v}[{lt_key_v}] "
        f"if not {lt_expl_v} then {lt_ok_v}=false break end "
        f"for {lt_lang_v},{lt_val_v} in pairs({lt_expl_v}) do "
        f"if {lt_ent_v}.Values[{lt_lang_v}]~={lt_val_v} then {lt_ok_v}=false break end "
        f"end "
        f"if not {lt_ok_v} then break end "
        f"end "
        f"{lt_v}:Destroy() "
        f"if not {lt_ok_v} then {detect_var}=true {kill_v}() end "
        f"end "
    )

    genv_v      = gen_name()
    genvres_v   = gen_name()

    getfenv_probe_check = (
        f"if getfenv and setfenv then "
        f"local {genvres_v}=getfenv(0) or getfenv() "
        f"if {genvres_v} and ({genvres_v}.lune or {genvres_v}.lute or {genvres_v}.wally or {genvres_v}.rojo or {genvres_v}.process or {genvres_v}.fs or {genvres_v}.io) then {detect_var}=true {kill_v}() end "
        f"end "
        f"if _G.game==nil and _G.workspace==nil and ({opcall_v}(require,{enc_call('non_existent_module')}) or _G.require~=nil) then {detect_var}=true {kill_v}() end "
        f"if _G.process and _G.process.exit then {detect_var}=true {kill_v}() end "
        f"if _G.script and _G.script.Parent==nil and _G.script.Name==nil then {detect_var}=true {kill_v}() end "
    )

    obj_trap_v = gen_name()
    obj_trap_mt_v = gen_name()
    obj_trap_hit_v = gen_name()
    obj_trap_fn_v = gen_name()
    obj_trap_px_v = gen_name()

    tostring_trap_check = (
        f"do local {obj_trap_hit_v}=false "
        f"local {obj_trap_mt_v}={{__tostring=function() {obj_trap_hit_v}=true return '' end}} "
        f"local {obj_trap_v}=setmetatable({{}},{obj_trap_mt_v}) "
        f"local {obj_trap_fn_v}=function({obj_trap_px_v}) return {ostr_v}({obj_trap_px_v}) end "
        f"{obj_trap_fn_v}({obj_trap_v}) "
        f"if not {obj_trap_hit_v} then {detect_var}=true {kill_v}() end "
        f"end "
    )

    risky_checks = (
        f"{err_probe_check}"
        f"{identity_consistency_check}"
        f"{statistical_check}"
        f"{roblox_behavior_check}"
    ) if level == "full" else ""

    result = (
        f"local {sus_v}=0 "
        f"local {spam_v}=false "
        f"local {kill_v} {kill_v}={kill_body} "
        f"local {otype_v}=type "
        f"local {opcall_v}=pcall "
        f"local {oerror_v}=error "
        f"local {ostr_v}=tostring "
        f"local {odbg_v}=debug "
        f"local {db_v}=debug "
        f"if {otype_v}(rawget)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(rawset)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(setmetatable)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(getmetatable)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(pcall)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(xpcall)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(error)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(type)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(tostring)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(tonumber)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(select)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(ipairs)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(pairs)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(next)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(unpack or table.unpack)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(string.byte)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(string.char)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(string.len)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(string.sub)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(string.rep)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(string.find)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(string.format)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(table.concat)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(table.insert)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(table.remove)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(math.floor)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(math.abs)~='function' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(math.huge)~='number' then {detect_var}=true {kill_v}() end "
        f"if {otype_v}(_VERSION)~='string' then {detect_var}=true {kill_v}() end "
        f"if not(1/0==math.huge) then {detect_var}=true {kill_v}() end "
        f"if not(math.huge==math.huge*2) then {detect_var}=true {kill_v}() end "
        f"if not(0/0~=0/0) then {detect_var}=true {kill_v}() end "
        f"if not(-1/0==-math.huge) then {detect_var}=true {kill_v}() end "
        f"if math.abs(-{m1})~={m1} then {detect_var}=true {kill_v}() end "
        f"if math.floor({m1}+0.9)~={m1} then {detect_var}=true {kill_v}() end "
        f"do local {ok_v},{er_v}={opcall_v}(function() error({m1}) end) if {ok_v} then {detect_var}=true {kill_v}() end if {otype_v}({er_v})~='string' then {detect_var}=true {kill_v}() end end "
        f"do local {ti_v}=os and {otype_v}(os.clock)=='function' and os.clock or ({otype_v}(tick)=='function' and tick) or nil local {t0_v}={ti_v} and {ti_v}() or 0 local {acc_v}=0 for {loop2_v}=1,{loop_count} do {acc_v}={acc_v}+1 end local {t1_v}={ti_v} and {ti_v}() or 0 if {acc_v}~={loop_count} then {detect_var}=true {kill_v}() end if {ti_v} and ({t1_v}-{t0_v})>{timing_limit} then {detect_var}=true {kill_v}() end end "
        f"do local {tb_v}={{}} local {trap_v}=false local {mt_v}={{__newindex=function() {trap_v}=true end,__index=function() {trap_v}=true end}} setmetatable({tb_v},{mt_v}) local {ok_v}={opcall_v}(function() {tb_v}[{m2}]={m3} end) setmetatable({tb_v},nil) if not {trap_v} then {detect_var}=true {kill_v}() end end "
        f"do local {fn_v}=function({fnparam_x_v}) return {fnparam_x_v}*{m2}+{m3} end if {otype_v}({fn_v})~='function' then {detect_var}=true {kill_v}() end if {fn_v}(0)~={m3} then {detect_var}=true {kill_v}() end if {fn_v}(1)~={m2}+{m3} then {detect_var}=true {kill_v}() end local {ok_v},{er_v}={opcall_v}({fn_v},'z') if {ok_v} then {detect_var}=true {kill_v}() end end "
        f"do local {nstr_v}={ostr_v}({m1}+{m2}) if {otype_v}({nstr_v})~='string' then {detect_var}=true {kill_v}() end if tonumber({nstr_v})~=({m1}+{m2}) then {detect_var}=true {kill_v}() end end "
        f"do if {otype_v}({m1})~='number' then {detect_var}=true {kill_v}() end if {otype_v}('')~='string' then {detect_var}=true {kill_v}() end if {otype_v}({{}})~='table' then {detect_var}=true {kill_v}() end if {otype_v}(nil)~='nil' then {detect_var}=true {kill_v}() end if {otype_v}(true)~='boolean' then {detect_var}=true {kill_v}() end if {otype_v}({otype_v})~='function' then {detect_var}=true {kill_v}() end end "
        f"do local {ch_v}={ostr_v}({m1}):rep(3) if #{ch_v}~=3*#{ostr_v}({m1}) then {detect_var}=true {kill_v}() end end "
        f"local {ev_v}=(getfenv and getfenv(0)) or _ENV or {{}} "
        f"if {otype_v}({ev_v})~='table' then {detect_var}=true {kill_v}() end "
        f"{dc} "
        f"{exec_checks} "
        f"if rawget({ev_v},'__BREAKPOINT__')~=nil then {detect_var}=true {kill_v}() end "
        f"if rawget({ev_v},'__DEBUG__')~=nil then {detect_var}=true {kill_v}() end "
        f"if rawget({ev_v},'__ATTACHED__')~=nil then {detect_var}=true {kill_v}() end "
        f"do local {lreq_v}=require "
        f"local {lenv1_v}=_G "
        f"if type({lenv1_v})=='table' then {le_v}={lenv1_v} {lune_check_g} {lute_check_g} {js_env_check_g} end "
        f"local {lok2_v},{lenv2_v}=pcall(function() return _ENV end) "
        f"if {lok2_v} and {lenv2_v} and type({lenv2_v})=='table' and {lenv2_v}~=_G then {le_v}={lenv2_v} {lune_check_g} {lute_check_g} {js_env_check_g} end "
        f"do local {lok1_v},{lfn_v}=pcall(function() "
        f"local {ln_v}=load or loadstring "
        f"if type({ln_v})~='function' then return nil end "
        f"local {lk_v}={ln_v}('return _ENV') "
        f"if type({lk_v})~='function' then return nil end "
        f"return {lk_v}() end) "
        f"if {lok1_v} and {lfn_v} and type({lfn_v})=='table' and {lfn_v}~=_G then {le_v}={lfn_v} {lune_check_g} {lute_check_g} {js_env_check_g} end end "
        f"if type({lreq_v})=='function' then {lune_check_req} {lute_check_req} end "
        f"end "
        f"do local {dmp_v}={otype_v}(string)=='table' and string.dump "
        f"local {dfn_v}={{{otype_v},{opcall_v},{oerror_v},{ostr_v},tonumber,rawget,rawset,setmetatable,getmetatable,select,ipairs,pairs,next,string.byte,string.char,string.sub,string.find,string.format,table.concat,table.insert,table.remove,math.floor,math.abs}} "
        f"if {dmp_v} then for _,{fn_v} in ipairs({dfn_v}) do "
        f"local {ok_v}={opcall_v}({dmp_v},{fn_v}) "
        f"if {ok_v} then {detect_var}=true {kill_v}() end "
        f"end end "
        f"end "
        f"do local {dc_v}={sus_v}>0 "
        f"local {ok_v}=pcall(function() end) "
        f"if {dc_v} then print({decoy_enc}) {detect_var}=true {kill_v}() end "
        f"end "
        f"{tostring_trap_check}"
        f"{risky_checks}"

    )

    return result


def build_anti_tamper_v2(seeds, rng, var_k, encode_fn, detect_var=None, target="luau", level="full", in_vm=False):
    if level not in ("full", "minimal", "none"):
        level = "full"
    if level == "none":
        return ""

    def enc_call(text):
        enc, cid, s0, s2, s3 = encode_fn(text)
        return f'{var_k}("{enc}",1,{s0},{cid},{cid},{s2},{s3})'

    melodie_messages = [
        "Melodie doesn't approve of skidding be a good boy",
        "Melodie caught you tampering with the bytecode :3",
        "Meloten and Melodie protect this territory",
        "Melodie says: reverse engineering strictly prohibited",
        "Melodie detected an unauthorized debugger or hook",
    ]
    decoy_message = rng.choice(melodie_messages)
    decoy_enc = enc_call(decoy_message)

    sus_v = gen_name()
    spam_v = gen_name()
    spam_i_v = gen_name()
    spam_n_v = gen_name()
    kill_v = gen_name()
    loop_v = gen_name()
    set_detect = f"{detect_var}=true " if detect_var else ""
    wait_expr = rng.choice([
        "if task and task.wait then task.wait(0) elseif coroutine and coroutine.yield then coroutine.yield() end",
        "if coroutine and coroutine.yield then coroutine.yield() elseif task and task.wait then task.wait(0) end",
    ])
    spam_stmt = (
        f"{set_detect}"
        f"if not {spam_v} then {spam_v}=true "
        f"local {spam_n_v}=math.random(5,10) "
        f"for {spam_i_v}=1,{spam_n_v} do print({decoy_enc}) end end "
    )
    kill_body = (
        f"function() "
        f"{spam_stmt}"
        f"error('',0) "
        f"local {loop_v}=true "
        f"while {loop_v} do print({decoy_enc}) {wait_expr} error('',0) end "
        f"end"
    )

    canary_token = f"WO_{rng.randint(1000000, 9999999)}"
    tok_call = enc_call(canary_token)

    tf_v = gen_name()
    ret_v = gen_name()
    ok1_v = gen_name()
    ok2_v = gen_name()
    ok3_v = gen_name()
    src_v = gen_name()
    cl_v = gen_name()
    arr_v = gen_name()
    lock_v = gen_name()
    ok_v = gen_name()
    mt_t_v = gen_name()
    trap_hit_v = gen_name()
    mt_o_v = gen_name()
    p_ok_v = gen_name()
    p_msg_v = gen_name()
    f1_v = gen_name()
    f2_v = gen_name()
    cf_v = gen_name()
    s_v = gen_name()
    l_v = gen_name()
    a_v = gen_name()
    v_v = gen_name()
    cfns_v = gen_name()
    fn_v = gen_name()
    buf_v = gen_name()
    ev_v = gen_name()
    p_tbl_v = gen_name()
    s_sentinel_v = gen_name()
    h_calls_v = gen_name()
    w_mt_v = gen_name()
    ok_sem_v = gen_name()
    sem_k_v = gen_name()

    parts = [
        f"local {sus_v}=0 ",
        f"local {spam_v}=false ",
        f"local {kill_v} {kill_v}={kill_body} ",
        f"if (1/0~=math.huge) or (-1/0~=-math.huge) or (0/0==0/0) or (math.huge~=math.huge*2) or (math.huge+1~=math.huge) or (math.abs(-5)~=5) or (math.floor(3.7)~=3) or (math.ceil(3.2)~=4) or (1e308*10~=math.huge) then {detect_var}=true {kill_v}() end ",
        f"if (type(1)~='number') or (type('')~='string') or (type(true)~='boolean') or (type({{}})~='table') or (type(function() end)~='function') or (type(nil)~='nil') then {detect_var}=true {kill_v}() end ",
        f"if typeof and ((typeof(1)~='number') or (typeof('')~='string') or (typeof({{}})~='table')) then {detect_var}=true {kill_v}() end ",
        (
        f"if ((15&1)~=1) or ((2|1)~=3) or ((5~5)~=0) or ((1<<3)~=8) or ((8>>3)~=1) or ((~0&4294967295)~=4294967295) or ((17//3)~=5) then {detect_var}=true {kill_v}() end "
        if target in ("lua53", "lua54", "lua55", "fivem")
        else (
            f"if (bit.band(15,1)~=1) or (bit.bor(2,1)~=3) or (bit.bxor(5,5)~=0) or (bit.lshift(1,3)~=8) or (bit.rshift(8,3)~=1) or (bit.rol(1,1)~=2) or (bit.bnot(0)~=-1) then {detect_var}=true {kill_v}() end "
            if target in ("luajit", "glua")
            else (
                f"if (bit32.band(15,1)~=1) or (bit32.bor(2,1)~=3) or (bit32.bxor(5,5)~=0) or (bit32.lshift(1,3)~=8) or (bit32.rshift(8,3)~=1) or (bit32.lrotate(1,1)~=2) or (bit32.bnot(0)~=0xFFFFFFFF) or (bit32.arshift(-16,2)~=0xFFFFFFFC) or (bit32.extract(0xABCD,4,8)~=0xBC) then {detect_var}=true {kill_v}() end "
                if target in ("lua52", "luau", "roblox")
                else ""
            )
        )
    ),
        f"if table.freeze and table.isfrozen then local {tf_v}={{k=1}} if table.isfrozen({tf_v}) then {detect_var}=true {kill_v}() end local {ret_v}=table.freeze({tf_v}) if {ret_v}~={tf_v} or not table.isfrozen({tf_v}) then {detect_var}=true {kill_v}() end local {ok1_v}=pcall(function() {tf_v}.k=2 end) if {ok1_v} then {detect_var}=true {kill_v}() end local {ok2_v}=pcall(function() {tf_v}.newk=3 end) if {ok2_v} then {detect_var}=true {kill_v}() end local {ok3_v}=pcall(function() table.insert({tf_v},4) end) if {ok3_v} then {detect_var}=true {kill_v}() end end ",
        f"if table.clone then local {src_v}={{a=10,b=20}} local {cl_v}=table.clone({src_v}) if {cl_v}=={src_v} or {cl_v}.a~=10 or {cl_v}.b~=20 then {detect_var}=true {kill_v}() end end ",
        f"if table.find then local {arr_v}={{11,22,33}} if table.find({arr_v},22)~=2 or table.find({arr_v},99)~=nil then {detect_var}=true {kill_v}() end end ",
        f"if rawlen and (rawlen({{1,2,3,4}})~=4 or rawlen('hello')~=5) then {detect_var}=true {kill_v}() end ",
        f"if rawequal and (not rawequal(123,123) or rawequal(123,456) or not rawequal('a','a')) then {detect_var}=true {kill_v}() end ",
        f"do local {lock_v}=setmetatable({{}},{{__metatable='protected'}}) if getmetatable({lock_v})~='protected' then {detect_var}=true {kill_v}() end local {ok_v}=pcall(setmetatable,{lock_v},{{}}) if {ok_v} then {detect_var}=true {kill_v}() end local {mt_t_v}=setmetatable({{}},{{__index={{a=42}}}}) if {mt_t_v}.a~=42 then {detect_var}=true {kill_v}() end rawset({mt_t_v},'a',99) if rawget({mt_t_v},'a')~=99 or {mt_t_v}.a~=99 then {detect_var}=true {kill_v}() end local {trap_hit_v}=false local {mt_o_v}=setmetatable({{}},{{__tostring=function() {trap_hit_v}=true return {tok_call} end}}) if tostring({mt_o_v})~={tok_call} or not {trap_hit_v} then {detect_var}=true {kill_v}() end end ",
        f"if string.dump then local {ok_v}=pcall(string.dump,print) if {ok_v} then {detect_var}=true {kill_v}() end end ",
        f"if debug and debug.gethook and debug.gethook()~=nil then {detect_var}=true {kill_v}() end ",
        f"do local {p_tbl_v}={{}} local {s_sentinel_v}={{}} local {h_calls_v}=0 "
        f"local {w_mt_v}=setmetatable({p_tbl_v},{{__index=function(_,{sem_k_v}) {h_calls_v}={sem_k_v} return {s_sentinel_v} end,__metatable=false}}) "
        f"local {ok_sem_v}=({w_mt_v}=={p_tbl_v}) and ({h_calls_v}==0) and (next({{}})==nil) and (rawget({{1}},1)==1) and (type(type)=='function') and (tonumber('1')==1) "
        f"if {ok_sem_v} then "
        f"{ok_sem_v}=({p_tbl_v}[1]=={s_sentinel_v}) and ({h_calls_v}==1) and (getmetatable({p_tbl_v})==false) and (rawset({p_tbl_v},1,{s_sentinel_v})=={p_tbl_v}) and (rawget({p_tbl_v},1)=={s_sentinel_v}) "
        f"end "
        f"if not {ok_sem_v} then {detect_var}=true {kill_v}() end end ",
    ]

    if level == "full":
        parts.append(
            f"do local {p_ok_v},{p_msg_v}=pcall(function() error({tok_call},0) end) if {p_ok_v}~=false or {p_msg_v}~={tok_call} then {detect_var}=true {kill_v}() end end "
        )
        parts.append(
            f"do local {f1_v}=function() end local {f2_v}=function() end if tostring({f1_v})~=tostring({f1_v}) or tostring({f1_v})==tostring({f2_v}) then {detect_var}=true {kill_v}() end end "
        )

    if target == "luau":
        luau_f_chk = "(debug.info(1,'f')==debug.info(2,'f') or debug.info(1,'f')==debug.info(3,'f'))" if in_vm else f"debug.info(1,'f')=={fn_v} and debug.info(2,'f')=={cf_v}"
        parts.append(
            f"if debug and debug.info then "
            f"do local {cf_v}=function() return 1 end local {s_v},{l_v},{a_v},{v_v}=debug.info({cf_v},'slan') if {s_v}=='[C]' or {l_v}<1 or (not {str(in_vm).lower()} and ({a_v}~=0 or {v_v}~=false)) then {detect_var}=true {kill_v}() end "
            f"local {fn_v} {fn_v}=function() return {luau_f_chk} end "
            f"{cf_v}=function() return {fn_v}() end if not {cf_v}() then {detect_var}=true {kill_v}() end end "
            f"local {cfns_v}={{pcall,xpcall,error,setmetatable,getmetatable,rawget,rawset,select,tonumber,tostring,pairs,ipairs,next,string.byte,string.char,string.sub,string.len,string.find,table.insert,table.remove,table.concat,math.floor,math.ceil,math.abs,bit32.band,bit32.bxor,bit32.bor,bit32.lshift,bit32.rshift,coroutine.create,coroutine.resume,coroutine.yield,coroutine.status}} "
            f"for _,{fn_v} in ipairs({cfns_v}) do if debug.info({fn_v},'s')~='[C]' or debug.info({fn_v},'l')~=-1 then {detect_var}=true {kill_v}() end end "
            f"end "
        )
        parts.append(
            f"if buffer and type(buffer)=='table' and buffer.create and buffer.readu8 and buffer.writeu8 then "
            f"local {buf_v}=buffer.create(4) if buffer.len({buf_v})~=4 then {detect_var}=true {kill_v}() end buffer.writeu8({buf_v},0,137) buffer.writeu8({buf_v},1,99) if buffer.readu8({buf_v},0)~=137 or buffer.readu8({buf_v},1)~=99 then {detect_var}=true {kill_v}() end "
            f"end "
        )
        parts.append(
            f"do local {ev_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
            f"if rawget({ev_v},'__DEBUG__') or rawget({ev_v},'__BREAKPOINT__') or rawget({ev_v},'__ATTACHED__') or rawget({ev_v},'MobDebug') or rawget({ev_v},'remdebug') or rawget({ev_v},'ldb') or rawget({ev_v},'BreakpointHook') then {detect_var}=true {kill_v}() end "
            f"end "
        )
    elif target == "luajit":
        ssv_v = gen_name()
        parts.append(
            f"if type(jit)~='table' or type(jit.version)~='string' or type(jit.os)~='string' or type(jit.arch)~='string' then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"if debug and debug.getinfo then "
            f"do local {cf_v}=function() return 1 end local {s_v}=debug.getinfo({cf_v},'S').short_src local {l_v}=debug.getinfo({cf_v},'S').linedefined if {s_v}=='[C]' or {s_v}:sub(1,9)=='[builtin:' or {l_v}<1 then {detect_var}=true {kill_v}() end end "
            f"local {cfns_v}={{type,pcall,xpcall,error,setmetatable,getmetatable,rawget,rawset,select,tonumber,tostring,pairs,ipairs,next,string.byte,string.char,string.sub,string.len,string.find,table.insert,table.remove,table.concat,math.floor,math.ceil,math.abs,coroutine.create,coroutine.resume,coroutine.yield,coroutine.status}} "
            f"for _,{fn_v} in ipairs({cfns_v}) do local {ssv_v}=debug.getinfo({fn_v},'S').short_src if {ssv_v}~='[C]' and {ssv_v}:sub(1,9)~='[builtin:' then {detect_var}=true {kill_v}() end end "
            f"if debug.getinfo(pcall).what~='C' or debug.getinfo(type).what~='C' or debug.getinfo(setmetatable).what~='C' then {detect_var}=true {kill_v}() end "
            f"end "
        )
        parts.append(
            f"do local {ev_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
            f"if rawget({ev_v},'__DEBUG__') or rawget({ev_v},'__BREAKPOINT__') or rawget({ev_v},'__ATTACHED__') or rawget({ev_v},'MobDebug') or rawget({ev_v},'remdebug') or rawget({ev_v},'ldb') or rawget({ev_v},'BreakpointHook') then {detect_var}=true {kill_v}() end "
            f"end "
        )
    elif target == "glua":
        ssv_v = gen_name()
        jver_v = gen_name()
        parts.append(
            f"if _VERSION~='Lua 5.1' then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"if type(jit)~='table' or type(jit.version)~='string' or type(jit.os)~='string' or type(jit.arch)~='string' then {detect_var}=true {kill_v}() end "
            f"do local {jver_v}=jit.version if {jver_v}:sub(1,6)~='LuaJIT' then {detect_var}=true {kill_v}() end end "
        )
        # GMod replaces the global `type` with a plain Lua function
        # (garrysmod/lua/includes/util.lua), so it must not be required to be a
        # C function here. Its behaviour is already covered by the type()
        # checks above. MENU_DLL only exists in the menu state; in the client
        # state it is nil, so only reject a non-boolean non-nil value.
        parts.append(
            f"if debug and debug.getinfo then "
            f"do local {cf_v}=function() return 1 end local {s_v}=debug.getinfo({cf_v},'S').short_src local {l_v}=debug.getinfo({cf_v},'S').linedefined if {s_v}=='[C]' or {l_v}<1 then {detect_var}=true {kill_v}() end end "
            f"local {cfns_v}={{pcall,xpcall,error,setmetatable,getmetatable,rawget,rawset,select,tonumber,tostring,pairs,ipairs,next,string.byte,string.char,string.sub,string.len,string.find,table.insert,table.remove,table.concat,math.floor,math.ceil,math.abs,coroutine.create,coroutine.resume,coroutine.yield,coroutine.status}} "
            f"for _,{fn_v} in ipairs({cfns_v}) do local {ssv_v}=debug.getinfo({fn_v},'S').short_src if {ssv_v}~='[C]' and {ssv_v}:sub(1,8)~='[builtin' then {detect_var}=true {kill_v}() end end "
            f"if debug.getinfo(pcall).what~='C' or debug.getinfo(setmetatable).what~='C' then {detect_var}=true {kill_v}() end "
            f"end "
        )
        parts.append(
            f"do local {ev_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
            f"if rawget({ev_v},'__DEBUG__') or rawget({ev_v},'__BREAKPOINT__') or rawget({ev_v},'__ATTACHED__') or rawget({ev_v},'MobDebug') or rawget({ev_v},'remdebug') or rawget({ev_v},'ldb') or rawget({ev_v},'BreakpointHook') then {detect_var}=true {kill_v}() end "
            f"if rawget({ev_v},'_R')~=nil then {detect_var}=true {kill_v}() end "
            f"end "
        )
        parts.append(
            f"if type(SERVER)~='boolean' or type(CLIENT)~='boolean' or (MENU_DLL~=nil and type(MENU_DLL)~='boolean') then {detect_var}=true {kill_v}() end "
            f"if SERVER and CLIENT then {detect_var}=true {kill_v}() end "
            f"if type(hook)~='table' or type(hook.Add)~='function' or type(hook.Call)~='function' or type(hook.Remove)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(timer)~='table' or type(timer.Create)~='function' or type(timer.Simple)~='function' or type(timer.Exists)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(net)~='table' or type(net.Start)~='function' or type(net.Receive)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(concommand)~='table' or type(concommand.Add)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(cvars)~='table' or type(cvars.AddChangeCallback)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(game)~='table' or type(game.SinglePlayer)~='function' or type(game.GetMap)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(util)~='table' or type(util.TraceLine)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(ents)~='table' or type(ents.GetAll)~='function' or type(ents.FindByClass)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(debug.getregistry)~='function' then {detect_var}=true {kill_v}() end "
        )
    elif target == "lua51":
        parts.append(
            f"if _VERSION~='Lua 5.1' then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"if debug and debug.getinfo then "
            f"do local {cf_v}=function() return 1 end local {s_v}=debug.getinfo({cf_v},'S').short_src local {l_v}=debug.getinfo({cf_v},'S').linedefined if {s_v}=='[C]' or {l_v}<1 then {detect_var}=true {kill_v}() end end "
            f"local {cfns_v}={{type,pcall,xpcall,error,setmetatable,getmetatable,rawget,rawset,select,tonumber,tostring,pairs,ipairs,next,string.byte,string.char,string.sub,string.len,string.find,table.insert,table.remove,table.concat,math.floor,math.ceil,math.abs,coroutine.create,coroutine.resume,coroutine.yield,coroutine.status}} "
            f"for _,{fn_v} in ipairs({cfns_v}) do if debug.getinfo({fn_v},'S').short_src~='[C]' then {detect_var}=true {kill_v}() end end "
            f"if debug.getinfo(pcall).what~='C' or debug.getinfo(type).what~='C' or debug.getinfo(setmetatable).what~='C' then {detect_var}=true {kill_v}() end "
            f"end "
        )
        parts.append(
            f"do local {ev_v}=(getfenv and getfenv(0)) or _G or {{}} "
            f"if rawget({ev_v},'__DEBUG__') or rawget({ev_v},'__BREAKPOINT__') or rawget({ev_v},'__ATTACHED__') or rawget({ev_v},'MobDebug') or rawget({ev_v},'remdebug') or rawget({ev_v},'ldb') or rawget({ev_v},'BreakpointHook') then {detect_var}=true {kill_v}() end "
            f"end "
        )
    elif target == "fivem":
        parts.append(
            f"if _VERSION~='Lua 5.4' then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"if debug and debug.getinfo then "
            f"do local {cf_v}=function() return 1 end local {s_v}=debug.getinfo({cf_v},'S').short_src local {l_v}=debug.getinfo({cf_v},'S').linedefined if {s_v}=='[C]' or {l_v}<1 then {detect_var}=true {kill_v}() end end "
            f"local {cfns_v}={{type,pcall,xpcall,error,setmetatable,getmetatable,rawget,rawset,select,tonumber,tostring,pairs,ipairs,next,string.byte,string.char,string.sub,string.len,string.find,table.insert,table.remove,table.concat,math.floor,math.ceil,math.abs,coroutine.create,coroutine.resume,coroutine.yield,coroutine.status}} "
            f"for _,{fn_v} in ipairs({cfns_v}) do if debug.getinfo({fn_v},'S').short_src~='[C]' then {detect_var}=true {kill_v}() end end "
            f"if debug.getinfo(pcall).what~='C' or debug.getinfo(type).what~='C' or debug.getinfo(setmetatable).what~='C' then {detect_var}=true {kill_v}() end "
            f"end "
        )
        parts.append(
            f"do local {ev_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
            f"if rawget({ev_v},'__DEBUG__') or rawget({ev_v},'__BREAKPOINT__') or rawget({ev_v},'__ATTACHED__') or rawget({ev_v},'MobDebug') or rawget({ev_v},'remdebug') or rawget({ev_v},'ldb') or rawget({ev_v},'BreakpointHook') then {detect_var}=true {kill_v}() end "
            f"end "
        )
        dup_v = gen_name()
        rn_v = gen_name()
        gt_v = gen_name()
        parts.append(
            f"if type(IsDuplicityVersion)~='function' then {detect_var}=true {kill_v}() end "
            f"do local {dup_v}=IsDuplicityVersion() if type({dup_v})~='boolean' then {detect_var}=true {kill_v}() end end "
            f"if type(GetCurrentResourceName)~='function' then {detect_var}=true {kill_v}() end "
            f"do local {rn_v}=GetCurrentResourceName() if type({rn_v})~='string' or #{rn_v}==0 then {detect_var}=true {kill_v}() end end "
            f"if type(GetInvokingResource)~='function' then {detect_var}=true {kill_v}() end "
            f"do pcall(GetInvokingResource) end "
            f"if type(GetGameTimer)~='function' then {detect_var}=true {kill_v}() end "
            f"do local {gt_v}=GetGameTimer() if type({gt_v})~='number' then {detect_var}=true {kill_v}() end end "
            f"if type(Citizen)~='table' then {detect_var}=true {kill_v}() end "
            f"if type(Citizen.CreateThread)~='function' or type(Citizen.Wait)~='function' or type(Citizen.Await)~='function' or type(Citizen.InvokeNative)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(CreateThread)~='function' or type(Wait)~='function' or type(AddEventHandler)~='function' or type(RegisterNetEvent)~='function' or type(TriggerEvent)~='function' then {detect_var}=true {kill_v}() end "
            f"if type(exports)~='table' then {detect_var}=true {kill_v}() end "
        )
    elif target in ("lua52", "lua53", "lua54", "lua55"):
        ver_map = {"lua52": "Lua 5.2", "lua53": "Lua 5.3", "lua54": "Lua 5.4", "lua55": "Lua 5.5"}
        expected_ver = ver_map[target]
        parts.append(
            f"if _VERSION~='{expected_ver}' then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"if debug and debug.getinfo then "
            f"do local {cf_v}=function() return 1 end local {s_v}=debug.getinfo({cf_v},'S').short_src local {l_v}=debug.getinfo({cf_v},'S').linedefined if {s_v}=='[C]' or {l_v}<1 then {detect_var}=true {kill_v}() end end "
            f"local {cfns_v}={{type,pcall,xpcall,error,setmetatable,getmetatable,rawget,rawset,select,tonumber,tostring,pairs,ipairs,next,string.byte,string.char,string.sub,string.len,string.find,table.insert,table.remove,table.concat,math.floor,math.ceil,math.abs,coroutine.create,coroutine.resume,coroutine.yield,coroutine.status}} "
            f"for _,{fn_v} in ipairs({cfns_v}) do if debug.getinfo({fn_v},'S').short_src~='[C]' then {detect_var}=true {kill_v}() end end "
            f"if debug.getinfo(pcall).what~='C' or debug.getinfo(type).what~='C' or debug.getinfo(setmetatable).what~='C' then {detect_var}=true {kill_v}() end "
            f"end "
        )
        parts.append(
            f"do local {ev_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
            f"if rawget({ev_v},'__DEBUG__') or rawget({ev_v},'__BREAKPOINT__') or rawget({ev_v},'__ATTACHED__') or rawget({ev_v},'MobDebug') or rawget({ev_v},'remdebug') or rawget({ev_v},'ldb') or rawget({ev_v},'BreakpointHook') then {detect_var}=true {kill_v}() end "
            f"end "
        )
    else:
        plrs_v = gen_name()
        run_v = gen_name()
        http_ok_v = gen_name()
        http_v = gen_name()
        g_ok_v = gen_name()
        g_v = gen_name()
        j_ok_v = gen_name()
        j_v = gen_name()
        p_v = gen_name()
        v1_v = gen_name()
        v2_v = gen_name()
        cf_inv_v = gen_name()
        inv_v = gen_name()
        id_v = gen_name()
        u_v = gen_name()
        th_v = gen_name()
        pkg_v = gen_name()
        bad_globals_v = gen_name()
        bg_v = gen_name()
        req_v = gen_name()
        bad_mods_v = gen_name()
        bm_v = gen_name()
        res_v = gen_name()

        rbx_extra_c = ""
        if level == "full":
            rbx_f_chk = "(debug.info(1,'f')==debug.info(2,'f') or debug.info(1,'f')==debug.info(3,'f'))" if in_vm else f"debug.info(1,'f')=={l_v} and debug.info(2,'f')=={s_v}"
            rbx_extra_c = (
                f"do local {s_v},{l_v} {l_v}=function() return {rbx_f_chk} end "
                f"{s_v}=function() return {l_v}() end if not {s_v}() then {detect_var}=true {kill_v}() end end "
            )

        parts.append(
            f"if (typeof==nil) or (game==nil) or (workspace==nil) or (Instance==nil) or (Enum==nil) or (Vector3==nil) or (CFrame==nil) or (task==nil) then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"if debug and debug.info then "
            f"do local {cf_v}=function() return 1 end local {s_v},{l_v}=debug.info({cf_v},'sl') if {s_v}=='[C]' or {l_v}<1 then {detect_var}=true {kill_v}() end end "
            f"local {cfns_v}={{pcall,xpcall,error,setmetatable,getmetatable,rawget,rawset,select,tonumber,tostring,pairs,ipairs,next,string.byte,string.char,string.sub,string.len,table.insert,table.remove,table.concat,math.floor,math.abs,bit32.band,bit32.bxor}} "
            f"for _,{fn_v} in ipairs({cfns_v}) do if debug.info({fn_v},'s')~='[C]' or debug.info({fn_v},'l')~=-1 then {detect_var}=true {kill_v}() end end "
            f"{rbx_extra_c}"
            f"end "
        )
        parts.append(
            f"if typeof(game)~={enc_call('Instance')} or game.ClassName~={enc_call('DataModel')} then {detect_var}=true {kill_v}() end "
            f"if typeof(workspace)~={enc_call('Instance')} or workspace.ClassName~={enc_call('Workspace')} then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"do local {plrs_v}=game:GetService({enc_call('Players')}) if typeof({plrs_v})~={enc_call('Instance')} or {plrs_v}.ClassName~={enc_call('Players')} then {detect_var}=true {kill_v}() end "
            f"local {run_v}=game:GetService({enc_call('RunService')}) if typeof({run_v})~={enc_call('Instance')} or {run_v}.ClassName~={enc_call('RunService')} then {detect_var}=true {kill_v}() end "
            f"local {http_ok_v},{http_v}=pcall(game.GetService,game,{enc_call('HttpService')}) "
            f"if {http_ok_v} and {http_v} then "
            f"local {g_ok_v},{g_v}=pcall(function() return {http_v}:GenerateGUID(false) end) if {g_ok_v} and (type({g_v})~='string' or #{g_v}<10) then {detect_var}=true {kill_v}() end "
            f"local {j_ok_v},{j_v}=pcall(function() return {http_v}:JSONDecode({http_v}:JSONEncode({{a=1}})) end) if {j_ok_v} and ({j_v}==nil or {j_v}.a~=1) then {detect_var}=true {kill_v}() end "
            f"end end "
        )
        parts.append(
            f"do local {ok1_v},{p_v}=pcall(Instance.new,{enc_call('Part')}) "
            f"if not {ok1_v} or typeof({p_v})~={enc_call('Instance')} or {p_v}.ClassName~={enc_call('Part')} then {detect_var}=true {kill_v}() end "
            f"{p_v}.Shape=Enum.PartType.Cylinder {p_v}.Position=Vector3.new(10,20,30) {p_v}.Size=Vector3.new(2,4,6) "
            f"if {p_v}.Shape~=Enum.PartType.Cylinder or {p_v}.Position.X~=10 or {p_v}.Size.Y~=4 then {detect_var}=true {kill_v}() end "
            f"{p_v}:Destroy() end "
        )
        parts.append(
            f"if (type(Vector3.new())~='userdata' and type(Vector3.new())~='vector') or typeof(Vector3.new())~='Vector3' then {detect_var}=true {kill_v}() end "
            f"if type(CFrame.new())~='userdata' or typeof(CFrame.new())~='CFrame' then {detect_var}=true {kill_v}() end "
            f"if type(Color3.new())~='userdata' or typeof(Color3.new())~='Color3' then {detect_var}=true {kill_v}() end "
            f"if type(UDim2.new())~='userdata' or typeof(UDim2.new())~='UDim2' then {detect_var}=true {kill_v}() end "
            f"do local {v1_v}=Vector3.new(1,2,3) local {v2_v}=Vector3.new(1.00001,2.00001,3.00001) if not {v1_v}:FuzzyEq({v2_v},0.001) or {v1_v}:FuzzyEq(Vector3.new(4,5,6),0.001) then {detect_var}=true {kill_v}() end end "
            f"do local {cf_inv_v}=CFrame.new(10,20,30) local {inv_v}={cf_inv_v}:Inverse() local {id_v}={cf_inv_v}*{inv_v} if math.abs({id_v}.Position.X)>0.001 or math.abs({id_v}.Position.Y)>0.001 or math.abs({id_v}.Position.Z)>0.001 then {detect_var}=true {kill_v}() end end "
            f"do local {u_v}=UDim2.fromOffset(10,5) if {u_v}.X.Offset~=10 or {u_v}.Y.Offset~=5 then {detect_var}=true {kill_v}() end end "
            f"if Enum.PartType.Cylinder.Name~='Cylinder' or Enum.PartType.Cylinder.Value~=2 or tostring(Enum.PartType.Cylinder.EnumType)~='PartType' then {detect_var}=true {kill_v}() end "
        )
        parts.append(
            f"do local {th_v}=task.spawn(function() end) task.cancel({th_v}) if type({th_v})~='thread' or typeof({th_v})~='thread' then {detect_var}=true {kill_v}() end end "
        )
        bad_globals_list = [
            "__LUNE__", "__LUTE__", "wally", "rojo",
            "selene", "darklua", "remodel",
            "MobDebug", "remdebug", "ldb", "BreakpointHook",
            "__BREAKPOINT__", "__DEBUG__", "__ATTACHED__",
        ]
        bad_globals_expr = "{" + ",".join(enc_call(bg) for bg in bad_globals_list) + "}"

        bad_mods_list = [
            "@lune/fs", "@lune/process", "@lune/net",
            "@lune/task", "@lune/luau", "@lune/roblox",
            "@lune/serde", "@lune/stdio", "@lune/datetime",
            "@lune/crypto",
            "@lute/fs", "@lute/net", "@lute/process",
            "@std/fs", "@std/net", "@std/process",
        ]
        bad_mods_expr = "{" + ",".join(enc_call(bm) for bm in bad_mods_list) + "}"

        parts.append(
            f"do local {pkg_v}=package if type({pkg_v})=='table' then "
            f"if rawget({pkg_v},{enc_call('lune')}) or rawget({pkg_v},{enc_call('lute')}) or rawget({pkg_v},{enc_call('wally')}) or rawget({pkg_v},{enc_call('rojo')}) then {detect_var}=true {kill_v}() end "
            f"end end "
            f"do local {ev_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
            f"local {bad_globals_v}={bad_globals_expr} "
            f"for _,{bg_v} in ipairs({bad_globals_v}) do if rawget({ev_v},{bg_v})~=nil then {detect_var}=true {kill_v}() end end "
            f"end "
            f"do local {req_v}=require if type({req_v})=='function' then "
            f"local {bad_mods_v}={bad_mods_expr} "
            f"for _,{bm_v} in ipairs({bad_mods_v}) do local {ok_v},{res_v}=pcall({req_v},{bm_v}) if {ok_v} and {res_v}~=nil then {sus_v}={sus_v}+1 end end "
            f"end end "
            f"if {sus_v}>0 then {detect_var}=true {kill_v}() end "
        )

    if target in ("luau", "roblox"):
        parts.append(
            f"do if buffer and buffer.writebits and buffer.readbits then "
            f"local {buf_v}=buffer.create(4) "
            f"buffer.writebits({buf_v},0,5,19) buffer.writebits({buf_v},5,7,85) "
            f"if buffer.readbits({buf_v},0,5)~=19 or buffer.readbits({buf_v},5,7)~=85 or (typeof and typeof({buf_v})~='buffer') then {detect_var}=true {kill_v}() end "
            f"end end "
        )
        parts.append(
            f"do local {p_ok_v},{p_msg_v}=xpcall(function() error({{code=42}}) end,function(e) return type(e)=='table' and e.code or -1 end) "
            f"if {p_ok_v}~=false or {p_msg_v}~=42 then {detect_var}=true {kill_v}() end end "
        )
        if level == "full":
            parts.append(
                f"do if debug and debug.info then "
                f"local {s_v},{l_v},_,{a_v},{v_v}=debug.info(print,'slnaf') "
                f"if {s_v}~='[C]' or {l_v}~=-1 or {a_v}~=0 or {v_v}~=true then {detect_var}=true {kill_v}() end "
                f"end end "
            )

    if target == "roblox":
        parts.append(
            f"do if vector and vector.create then "
            f"local {v_v}=vector.create(3,4,0) "
            f"if type({v_v})~='vector' or typeof({v_v})~='Vector3' or vector.magnitude({v_v})~=5 or vector.dot(vector.create(1,2,3),vector.create(4,-5,6))~=12 then {detect_var}=true {kill_v}() end "
            f"end end "
        )
        parts.append(
            f"do local {a_v}=Random.new(133742) "
            f"if {a_v}:NextInteger(1,1000000)~=638848 or {a_v}:NextInteger(1,1000000)~=38600 or math.floor({a_v}:NextNumber()*1000000)~=674136 then {detect_var}=true {kill_v}() end end "
        )
        parts.append(
            f"do local {cf_v}=CFrame.new(1,2,3)*CFrame.Angles(0,math.pi/2,0) "
            f"local {s_v}=Color3.fromRGB(255,128,0) "
            f"local {f1_v},{f2_v},{l_v}={s_v}:ToHSV() "
            f"if math.round({cf_v}.LookVector.X*1000)~=-1000 or math.round({cf_v}.LookVector.Z*1000)~=0 or math.round({f1_v}*1000)~=84 or math.round({f2_v}*1000)~=1000 or math.round({l_v}*1000)~=1000 or BrickColor.new('Bright red').Number~=21 then {detect_var}=true {kill_v}() end end "
        )

    head, tail = parts[:3], parts[3:]
    rng.shuffle(tail)
    return "".join(head + tail)


def build_anti_tamper_v3(seeds, rng, var_k, encode_fn, detect_var=None, target="luau", level="full", out_vars=None, at_meta=None, in_vm=False):
    if level not in ("full", "minimal", "none"):
        level = "full"
    if level == "none":
        return ""
    if target != "roblox":
        return build_anti_tamper_v2(seeds, rng, var_k, encode_fn, detect_var=detect_var, target=target, level=level, in_vm=in_vm)

    def enc_call(text):
        enc, cid, s0, s2, s3 = encode_fn(text)
        return f'{var_k}("{enc}",1,{s0},{cid},{cid},{s2},{s3})'

    def xor_const(val):
        m = rng.randint(0x10000000, 0xFFFFFFFF)
        return f"bit32.bxor({hex((val ^ m) & 0xFFFFFFFF)},{hex(m)})"

    init_a1 = rng.randint(0x10000000, 0xFFFFFFFF)
    init_a2 = rng.randint(0x10000000, 0xFFFFFFFF)
    mul_k = rng.randrange(0x10001, 0x1FFFFF, 2)
    rot_l = rng.randint(3, 29)
    rot_r = rng.randint(3, 29)
    add_k = rng.randint(0x10000000, 0xFFFFFFFF)
    hash_k1 = rng.randrange(0x10001, 0x1FFFFF, 2)
    hash_k2 = rng.randrange(0x10001, 0x1FFFFF, 2)
    hash_s1 = rng.randint(11, 19)
    hash_s2 = rng.randint(11, 19)
    hash_rl = rng.randint(3, 29)
    final_mul = rng.randrange(0x1001, 0xFFFF, 2)

    def py_mul32(a, b):
        return (a * b) & 0xFFFFFFFF

    def py_lrot(x, r):
        x &= 0xFFFFFFFF
        return ((x << r) | (x >> (32 - r))) & 0xFFFFFFFF

    def py_rrot(x, r):
        x &= 0xFFFFFFFF
        return ((x >> r) | (x << (32 - r))) & 0xFFFFFFFF

    py_a1 = init_a1
    py_a2 = init_a2

    def py_mix(v):
        nonlocal py_a1, py_a2
        n = int(v) % 4294967296
        py_a1 ^= n
        py_a1 = py_mul32(py_lrot(py_a1, rot_l), mul_k)
        py_a2 = (((py_a2 + n + add_k) & 0xFFFFFFFF) ^ py_rrot(py_a1, rot_r)) & 0xFFFFFFFF

    def py_mix_bytes(bs):
        for idx_b, bt in enumerate(bs, 1):
            py_mix(bt * (idx_b + 31))

    def py_state_hash(a, b):
        h = (a ^ py_lrot(b, hash_rl)) & 0xFFFFFFFF
        h = py_mul32(h ^ (h >> hash_s1), hash_k1)
        h = py_mul32(h ^ (h >> hash_s2), hash_k2)
        return (h ^ (h >> 15)) & 0xFFFFFFFF

    nc_items = [
        ("print", "print"), ("pcall", "pcall"), ("xpcall", "xpcall"),
        ("rawequal", "rawequal"), ("rawget", "rawget"), ("rawset", "rawset"),
        ("rawlen", "rawlen"), ("getmetatable", "getmetatable"), ("setmetatable", "setmetatable"),
        ("error", "error"), ("select", "select"), ("tonumber", "tonumber"), ("tostring", "tostring"),
        ("pairs", "pairs"), ("ipairs", "ipairs"), ("next", "next"), ("newproxy", "newproxy"),
        ("version", "version"), ("gcinfo", "gcinfo"),
        ("math.noise", "noise"), ("buffer.writebits", "writebits"),
        ("utf8.nfcnormalize", "nfcnormalize"), ("coroutine.finally", "finally"), ("coroutine.close", "close"),
    ]

    pc_entry = py_state_hash(init_a1, init_a2)

    for _, fn_name in nc_items:
        py_mix_bytes(fn_name.encode("ascii"))
        py_mix(1)
    pc_st1 = py_state_hash(py_a1, py_a2)

    from datetime import datetime, timezone
    import hashlib

    v3_probe_str = f"{gen_name()}_{rng.randint(10000, 99999)}"
    v3_probe_bytes = v3_probe_str.encode("utf-8")
    v3_sha256_u32 = int.from_bytes(hashlib.sha256(v3_probe_bytes).digest()[:4], "little")
    v3_blake2b_u32 = int.from_bytes(hashlib.blake2b(v3_probe_bytes, digest_size=32).digest()[:4], "little")
    v3_sha1_u32 = int.from_bytes(hashlib.sha1(v3_probe_bytes).digest()[:4], "little")
    v3_md5_u32 = int.from_bytes(hashlib.md5(v3_probe_bytes).digest()[:4], "little")

    v3_ts = rng.randint(1400000000, 1900000000)
    v3_dt = datetime.fromtimestamp(v3_ts, tz=timezone.utc)
    v3_iso_bytes = v3_dt.strftime("%Y-%m-%dT%H:%M:%SZ").encode("ascii")
    v3_ymd = v3_dt.year * 10000 + v3_dt.month * 100 + v3_dt.day

    v3_hr = rng.randint(16, 240)
    v3_hg = rng.randint(16, 240)
    v3_hb = rng.randint(16, 240)
    v3_hex_upper = f"#{v3_hr:02X}{v3_hg:02X}{v3_hb:02X}"
    v3_hex_lower = f"{v3_hr:02x}{v3_hg:02x}{v3_hb:02x}".encode("ascii")

    v3_b1 = rng.randint(1, 31)
    v3_b2 = rng.randint(1, 127)
    v3_pu = rng.randint(0x10000000, 0xFFFFFFFF)
    v3_bsw_in = rng.randint(0x10000000, 0xFFFFFFFF)
    v3_bsw_out = int.from_bytes(v3_bsw_in.to_bytes(4, "big"), "little")

    for val in (-217950, 333565, -1, -3, -75, 78125, 4, 125, 1500, 15000, 161803, 628319, 271828, 141421, 8, 20, v3_bsw_out, 0xFFFFFFAF, 10, 0, 3, 3, 20):
        py_mix(val)
    pc_st2 = py_state_hash(py_a1, py_a2)

    for val in (0x54442D18, 0x400921FB, 0x54442D18, -1, -32767, v3_b1, v3_b2, v3_pu, 325, -123456):
        py_mix(val)
    py_mix_bytes(b"XYZhi")
    py_mix(7)
    py_mix_bytes(b"Caf\xc3\xa9")
    py_mix_bytes(b"Cafe\xcc\x81")
    py_mix(2)
    pc_st3 = py_state_hash(py_a1, py_a2)

    py_mix(92)
    py_mix_bytes(b"47:ok")
    py_mix(73)
    py_mix(43)
    pc_st4 = py_state_hash(py_a1, py_a2)

    for val in (5, 12, 157080, 29042, 638848, 38600, 674136, 5359, 97940, -19470, 6, 5, 1, 4, 3, 2, 5, -2, 75, 6):
        py_mix(val)
    pc_st5 = py_state_hash(py_a1, py_a2)

    for val in (36423, 3981, 5000, 10000, -2500, 84, 1000, 1000, 18000, 46800, 90000):
        py_mix(val)
    py_mix_bytes(v3_hex_lower)
    for val in (21, 977375, 403200, -64137, 26910, 4000, 2000):
        py_mix(val)
    py_mix_bytes(v3_iso_bytes)
    py_mix(v3_ymd)
    for val in (2, 5, 2):
        py_mix(val)
    pc_st6 = py_state_hash(py_a1, py_a2)

    for val in (10, 15, 13, 2, v3_sha256_u32, 0xC7959B5E, v3_blake2b_u32, v3_sha1_u32, v3_md5_u32, 128):
        py_mix(val)
    py_mix_bytes(b"a%20b%26c%3D1%2B2")
    pc_st7 = py_state_hash(py_a1, py_a2)

    path2d_presets = [
        (104, 291, ((0,-9,0,-5,0,1,-0.125,-8,-0.0625,5,0,-2),(0.25,-2,0.5,-4,0,-4,0,-5,0,6,0,-7),(0.25,-8,0,9,0,0,0,0,0,-5,0,-1),(0,4,0.125,-2,0,4,0,-4,0.125,6,0,1),(0,4,0,-9,0,0,0,0,0,5,0,2)), (0.1875,0.4,0.06666667014360428,0.1428571492433548), (1136002605,1042733214,1053588265,3239680410,3273405236,3173153536,1032997427,1111131809,1129784402)),
        (165, 124, ((0,11,0.0625,3,-0.0625,10,0,1,-0.0625,-6,-0.125,7),(0,-2,0,-2,0.0625,2,0.125,-2,0.0625,5,0.5,0),(0.5,9,0.5,-5,0,-10,-0.125,-2,0.375,1,0.125,-6),(0.25,-8,0.125,10,0.5,1,0.125,-2,-0.0625,-4,0.5,-8)), (0.1875,0.5,0.1875,0.5625), (1132831862,1016823312,1028111591,1123190784,1105657856,1032856248,1045405714,1125262289,1096115541)),
        (194, 115, ((0,0,0.375,-4,0.25,-5,0,5,-0.0625,5,-0.125,-8),(0.125,11,0.5,2,0.25,9,0.0625,10,-0.0625,-1,0.5,6),(0.125,-6,0.25,8,0.0625,-9,0.5,0,0.125,-4,0,-2),(0.5,-10,0.125,-3,0.5,0,-0.125,3,0.25,-3,0,-6),(0.0625,4,0,9,0.25,-9,0.5,6,0.125,-2,-0.0625,3)), (0.125,0.3125,0.375,0.625), (1138510439,1044430341,1054008080,3250364416,1115688960,1036670604,1055863699,1123333938,3256852133)),
        (243, 222, ((0.375,-8,0,-12,0.0625,9,0.0625,-4,-0.0625,5,-0.125,0),(0.125,-1,0.5,2,0.125,8,-0.125,7,0.0625,9,0,5),(0.0625,-10,0.25,6,0.125,-8,-0.125,6,0.375,9,0.125,-9),(0.125,-9,0.25,6,0.0625,-9,0,9,-0.125,-1,-0.0625,-3),(0.375,5,0.375,-2,0.25,-10,0.375,10,-0.125,-7,0.125,-4),(0.375,-11,0.5,-4,0.375,-9,0.5,4,0.375,-9,0.5,1)), (0.875,0.875,0.5,0.6875), (1142394482,1053483783,1058412341,1116091392,1125112064,1041016224,1050358571,1123252244,1106825800)),
        (222, 225, ((0.375,-2,0.125,-11,0.0625,10,0.25,4,-0.0625,10,-0.125,-2),(0.125,-11,0.5,10,-0.0625,0,0.5,10,-0.0625,-10,0,4),(0.0625,12,0.5,-7,0,7,0,10,0.0625,5,0,7),(0,-7,0.25,10,0.5,-5,0.25,-6,0.25,-5,0.25,4),(0.375,-10,0.125,11,-0.0625,-10,0.5,9,-0.125,9,0,-10),(0.375,-1,0.375,9,-0.125,-9,0.0625,6,0.0625,4,-0.125,-7)), (0.6875,0.5,0.875,0.4375), (1142060995,1043558243,1057485246,1098924032,3251863552,1049807564,1044498111,1108745811,3246450394)),
        (147, 277, ((0.25,7,0.375,-8,-0.125,7,0.25,3,-0.0625,-10,-0.125,-7),(0.25,-12,0,7,0.125,-6,0,4,0.0625,10,-0.125,-8),(0,10,0.375,-4,-0.125,-8,-0.125,5,0.25,-10,-0.125,-5),(0.25,4,0,6,0.125,3,0,-4,-0.125,-4,0,-6),(0.375,-8,0.5,1,-0.0625,3,0.0625,9,0,4,0.25,-1),(0.25,11,0.25,3,0.0625,5,0.5,7,0.125,3,-0.125,-3)), (0.4375,0.625,0.5,0.8125), (1142808298,1043030504,1049412401,3255906048,1119590784,1050655676,1019465876,1097630901,1112102180)),
        (214, 124, ((0.125,-9,0.0625,-3,0.0625,3,0.375,3,-0.0625,-8,-0.125,-8),(0.25,11,0,3,0.125,7,0.375,-6,-0.0625,9,0.25,10),(0.125,11,0.375,10,0.5,-6,-0.0625,-7,0.25,2,0.0625,-6),(0.25,11,0.5,-7,0.375,8,0.125,-1,-0.0625,-5,-0.125,-2)), (0.375,0.5625,0.25,0.125), (1133996091,1050573125,1040709830,3257701248,1106261504,1050802169,1030341464,1121945534,1110922642)),
        (190, 210, ((0.125,9,0.5,8,-0.0625,9,0.25,10,-0.0625,8,-0.125,10),(0.0625,-3,0.25,-2,0.0625,-6,0.0625,-7,0.5,-9,0.375,7),(0,3,0.25,0,0.0625,-8,0,-4,-0.0625,-3,0.0625,6),(0.0625,-4,0,-6,0.375,-3,0.125,6,0.25,-10,0.375,0),(0.25,1,0.0625,4,0.0625,-8,0.0625,0,0.125,6,-0.125,-7),(0,-9,0,-6,-0.0625,2,0.125,-7,0.25,-1,0.25,-1)), (0.5625,0.4375,0.75,0.3125), (1138578948,1042922690,1031655892,1110384256,3235906560,1046383966,1044695029,3266568256,3265411572)),
        (146, 201, ((0,9,0.5,5,-0.0625,5,0.0625,4,-0.0625,1,-0.125,10),(0.125,-9,0.5,12,0.25,-9,-0.0625,7,0.125,2,0.125,-3),(0.25,1,0.125,-8,0.125,7,0.125,-2,0.0625,6,0,4),(0.125,7,0,-10,-0.0625,2,0.25,7,-0.0625,9,-0.125,4)), (0.6875,0.375,0.4375,0.0625), (1129418733,1049329061,1035502139,1116097536,3242405888,1049900141,1052816629,1105695138,1097741000)),
        (223, 210, ((0.5,-2,0.5,-2,-0.125,-8,0.375,0,-0.0625,3,-0.125,10),(0.25,6,0.5,-3,0.0625,9,0.0625,-8,-0.125,-8,-0.125,-3),(0.125,-12,0,5,-0.0625,-4,0.0625,8,0.25,-9,0.5,-7),(0,5,0.0625,1,0,4,0,8,0.375,-6,-0.125,3)), (0.125,0.3125,0.5625,0.625), (1132859618,1054577136,1055669375,3263363264,3234941952,1027476576,1036002441,1124783212,1133624321)),
        (276, 247, ((0.5,-4,0.375,6,-0.0625,4,0,-5,-0.0625,8,-0.125,10),(0.125,2,0.25,6,-0.0625,-8,0.125,5,0.0625,-3,0.125,5),(0.5,-9,0,8,0.25,-3,0.0625,-2,0.5,-3,0.5,2),(0.0625,-11,0.375,10,0,-8,0,-1,0.25,-5,0,-7),(0.375,5,0.375,10,0.0625,6,-0.125,6,-0.0625,-8,-0.125,-2)), (0.125,0.875,0.4375,0.0625), (1143038567,1048978714,1052252384,1123393536,3243671552,1056463523,1028753263,3273492633,3230138600)),
        (269, 221, ((0.375,-1,0.5,7,-0.125,2,0.375,3,-0.0625,2,-0.125,4),(0.5,0,0.125,8,0.375,7,0.125,1,0.5,10,0.0625,10),(0.25,0,0,-9,0.0625,6,0.375,-9,0.375,1,0.25,5),(0.5,7,0.5,-11,0.25,7,0.375,7,0,-1,0,-9),(0.125,12,0.5,3,0.5,8,0.25,-2,0,3,0.5,-3)), (0.75,0.75,0.4375,0.6875), (1144067062,1057401190,1055294478,3225419776,3252158464,1051038714,1034982066,1122736632,1129188397)),
    ]
    p2d_w, p2d_h, p2d_pts, p2d_ts, p2d_u32s = rng.choice(path2d_presets)
    p2d_pts_lua = "{" + ",".join(
        f"Path2DControlPoint.new(UDim2.new({c[0]},{c[1]},{c[2]},{c[3]}),UDim2.new({c[4]},{c[5]},{c[6]},{c[7]}),UDim2.new({c[8]},{c[9]},{c[10]},{c[11]}))"
        for c in p2d_pts
    ) + "}"

    py_mix(6)
    py_mix(2)
    py_mix_bytes(b"Folder.Part")
    for val in p2d_u32s:
        py_mix(val)
    pc_st8 = py_state_hash(py_a1, py_a2)

    py_mix(255 * final_mul + 9)
    exp_out1 = py_a1
    exp_out2 = py_a2

    if at_meta is not None:
        at_meta["out1"] = exp_out1
        at_meta["out2"] = exp_out2

    tamp_v = gen_name()
    trip_v = gen_name()
    mul_v = gen_name()
    sh_v = gen_name()
    a1_v = gen_name()
    a2_v = gen_name()
    mix_v = gen_name()
    mixs_v = gen_name()
    poi_v = gen_name()
    pc_v = gen_name()
    msk_v = gen_name()
    stp_v = gen_name()
    dn_v = gen_name()
    set_det = f"{detect_var}=true " if detect_var else ""

    locked_s = enc_call("The metatable is locked")
    enc_svc_s = enc_call("EncodingService")
    twn_svc_s = enc_call("TweenService")
    http_svc_s = enc_call("HttpService")
    run_svc_s = enc_call("RunService")
    ws_s = enc_call("Workspace")
    plrs_s = enc_call("Players")
    dm_s = enc_call("DataModel")
    sp_s = enc_call("ServiceProvider")
    wr_s = enc_call("WorldRoot")
    pv_s = enc_call("PVInstance")
    mdl_s = enc_call("Model")
    fld_s = enc_call("Folder")
    prt_s = enc_call("Part")
    bp_s = enc_call("BasePart")
    inst_s = enc_call("Instance")
    prb_s = enc_call("WeakRobloxProbe")
    prb_dyn_s = enc_call(v3_probe_str)
    cat_s = enc_call("WeakProbeCat")
    cs_svc_s = enc_call("CollectionService")
    att_s = enc_call("Attachment")
    sp_empty_s = enc_call("a,,b")
    sp_abc_s = enc_call("abc")
    sg_s = enc_call("ScreenGui")
    fr_s = enc_call("Frame")
    p2d_s = enc_call("Path2D")
    attr_s = enc_call("TestAttr")
    tag_s = enc_call("TestTag")

    c_src_s = enc_call("[C]")
    slnaf_s = enc_call("slnaf")
    sig_s = enc_call("RBXScriptSignal")
    conn_s = enc_call("RBXScriptConnection")
    st_s = enc_call("SharedTable")
    cnt_s = enc_call("Content")
    v16_s = enc_call("Vector3int16")
    fnt_s = enc_call("Font")
    bold_s = enc_call("Bold")
    bred_s = enc_call("Bright red")
    hex_in_s = enc_call(v3_hex_upper)
    fp_s = enc_call("Folder.Part")
    url_in_s = enc_call("a b&c=1+2")
    uri_s = enc_call("rbxassetid://12345")
    npl_s = enc_call("np_lock")
    prok_s = enc_call("probe_ok")
    ok_suf_s = enc_call("_ok")
    step1_s = enc_call("step1")
    done_s = enc_call("done")
    norm_s = enc_call("normal")
    dead_s = enc_call("dead")
    fake_s = enc_call("Fake")
    j_emp_s = enc_call("[]")
    j_arr_s = enc_call("[10,20]")
    ball_s = enc_call("Ball")
    cnt_g_s = enc_call("count")
    col_g_s = enc_call("collect")
    t_vec_s = enc_call("vector")
    t_v3_s = enc_call("Vector3")
    t_ud_s = enc_call("userdata")
    t_tbl_s = enc_call("table")
    t_thr_s = enc_call("thread")
    t_fn_s = enc_call("function")
    t_num_s = enc_call("number")
    t_str_s = enc_call("string")
    t_bln_s = enc_call("boolean")
    t_nil_s = enc_call("nil")
    t_buf_s = enc_call("buffer")
    abcd_s = enc_call("ABCD")
    sp_f1_s = enc_call("<I4f")
    sp_f2_s = enc_call(">i4c3z")
    sp_f3_s = enc_call(">i4c3")
    xyz_s = enc_call("XYZ")
    hi_s = enc_call("hi")
    ver_pat_s = enc_call("^%d+%.%d+")
    ok_s = enc_call("ok")
    sm_s = enc_call("SM")
    v3_a_s = enc_call("V3")
    c3_a_s = enc_call("C3")
    nr_a_s = enc_call("NR")
    f_opt_s = enc_call("f")
    l_opt_s = enc_call("l")
    s_ch_s = enc_call("S")
    m_ch_s = enc_call("M")
    d_ch_s = enc_call("D")
    colon_s = enc_call(":")

    nc_expr = "{" + ",".join(f"{{{fn_ref},{enc_call(fn_name)}}}" for fn_ref, fn_name in nc_items) + "}"

    bad_globals_expr = "{" + ",".join(enc_call(bg) for bg in [
        "__LUNE__", "__LUTE__", "wally", "rojo", "selene", "darklua", "remodel",
        "MobDebug", "remdebug", "ldb", "BreakpointHook", "__BREAKPOINT__", "__DEBUG__", "__ATTACHED__",
    ]) + "}"
    bad_mods_expr = "{" + ",".join(enc_call(bm) for bm in [
        "@lune/fs", "@lune/process", "@lune/net", "@lune/task", "@lune/luau",
        "@lune/roblox", "@lute/fs", "@std/fs",
    ]) + "}"

    t0_v = gen_name()
    if out_vars:
        out1_v, out2_v = out_vars
        final_gate = (
            f"if {msk_v}~=255 or {stp_v}~=9 or {tamp_v} or (os and os.clock and (os.clock()-{t0_v})>5.0) then {poi_v}() end "
            f"{mix_v}({msk_v}*{final_mul}+{stp_v}) "
            f"{out1_v}={a1_v} {out2_v}={a2_v} {dn_v}=true "
        )
    else:
        final_gate = (
            f"if {msk_v}~=255 or {stp_v}~=9 or {tamp_v} or (os and os.clock and (os.clock()-{t0_v})>5.0) then {poi_v}() end "
            f"{mix_v}({msk_v}*{final_mul}+{stp_v}) "
            f"if {a1_v}~={xor_const(exp_out1)} or {a2_v}~={xor_const(exp_out2)} then {poi_v}() end {dn_v}=true "
        )

    v3_l3_chk = (
        f"((debug.info(1,{f_opt_s})==debug.info(2,{f_opt_s}) and debug.info(2,{f_opt_s})==debug.info(3,{f_opt_s})) or (debug.info(1,{f_opt_s})==debug.info(3,{f_opt_s}) and debug.info(3,{f_opt_s})==debug.info(5,{f_opt_s})))"
        if in_vm else
        f"debug.info(1,{f_opt_s})==l3 and debug.info(2,{f_opt_s})==l2 and debug.info(3,{f_opt_s})==l1 and debug.info(l1,'a')==1 and debug.info(l2,'a')==1 and debug.info(l3,'a')==1"
    )
    v3_arity_chk = "vm~=true or vl~=true or vh~=true" if in_vm else "am~=1 or vm~=false or al~=2 or vl~=false or ah~=2 or vh~=false"
    branches = [
        (
            f"if {pc_v}=={xor_const(pc_st4)} then {msk_v}=bit32.bor({msk_v},16) "
            f"local v3=Vector3.new(1,2,3) local vc=vector.create(1,2,3) if type(v3)~={t_vec_s} or typeof(v3)~={t_v3_s} or not rawequal(v3,vc) then {poi_v}() end "
            f"if Vector3.FromNormalId(Enum.NormalId.Top)~=Vector3.new(0,1,0) or Vector3.FromAxis(Enum.Axis.Z)~=Vector3.new(0,0,1) then {poi_v}() end "
            f"local v34=vector.create(3,4,0) local mag=vector.magnitude(v34) local dot=vector.dot(vector.create(1,2,3),vector.create(4,-5,6)) local ang=math.round(vector.angle(vector.create(1,0,0),vector.create(0,1,0))*100000) "
            f"if not v3:FuzzyEq(Vector3.new(1.00001,2.00001,3.00001),0.001) or v3:FuzzyEq(Vector3.new(4,5,6),0.001) or pcall(function() v3.X=9 end)~=false then {poi_v}() end "
            f"local v16=Vector3int16.new(30000,-1000,42) if type(v16)~={t_ud_s} or typeof(v16)~={v16_s} then {poi_v}() end "
            f"local faces=Faces.new(Enum.NormalId.Top,Enum.NormalId.Front) local axes=Axes.new(Enum.Axis.X,Enum.Axis.Z) if not faces.Top or faces.Bottom or not faces.Front or not axes.X or axes.Y or not axes.Z then {poi_v}() end "
            f"{mix_v}(mag) {mix_v}(dot) {mix_v}(ang) {mix_v}(v16.X+v16.Y+v16.Z) "
            f"local r1=Random.new(133742) local i1=r1:NextInteger(1,1000000) local i2=r1:NextInteger(1,1000000) local i3=math.floor(r1:NextNumber()*1000000) "
            f"{mix_v}(i1) {mix_v}(i2) {mix_v}(i3) "
            f"local r2=Random.new(987654321) local uv=r2:NextUnitVector() local ux=math.round(uv.X*100000) local uy=math.round(uv.Y*100000) local uz=math.round(uv.Z*100000) "
            f"local shuf={{1,2,3,4,5,6}} r2:Shuffle(shuf) "
            f"{mix_v}(ux) {mix_v}(uy) {mix_v}(uz) for _,sv in ipairs(shuf) do {mix_v}(sv) end "
            f"local v2a=Vector2.new(3,4) local v2c=Vector2.new(1,2):Cross(v2a) local ud_sum=UDim.new(0.5,10)+UDim.new(0.25,-4) "
            f"{mix_v}(math.round(v2a.Magnitude)) {mix_v}(v2c) {mix_v}(math.round(ud_sum.Scale*100)) {mix_v}(ud_sum.Offset) "
            f"{pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
        (
            f"if {pc_v}=={xor_const(pc_st1)} then {msk_v}=bit32.bor({msk_v},2) "
            f"local n1=math.round(math.noise(1.234,5.678,9.012)*1000000) local n2=math.round(math.noise(-0.37,2.71,-4.19)*1000000) "
            f"local fm=math.fmod(-7,3) local mi,mf=math.modf(-3.75) local fr1,fr2=math.frexp(12.5) local ld=math.ldexp(0.78125,4) "
            f"if math.round(2.5)~=3 or math.round(-2.5)~=-3 or (1/math.sign(-0.0))~=math.huge then {poi_v}() end "
            f"if not math.isfinite(1) or not math.isinf(1/0) or not math.isnan(0/0) or not math.isnan(math.nan) then {poi_v}() end "
            f"{mix_v}(n1) {mix_v}(n2) {mix_v}(fm) {mix_v}(mi) {mix_v}(math.round(mf*100)) {mix_v}(math.round(fr1*100000)) {mix_v}(fr2) {mix_v}(math.round(ld*10)) "
            f"{mix_v}(math.round(math.lerp(10,30,0.25)*100)) {mix_v}(math.round(math.map(5,0,10,100,200)*100)) {mix_v}(math.round(math.phi*100000)) {mix_v}(math.round(math.tau*100000)) {mix_v}(math.round(math.e*100000)) {mix_v}(math.round(math.sqrt2*100000)) "
            f"local clz=bit32.countlz(0x00F00000) local crz=bit32.countrz(0x00F00000) local bsw=bit32.byteswap({hex(v3_bsw_in)}) local bre=bit32.replace(0xFFFFFFFF,0xA,4,4) "
            f"if bit32.arshift(-16,2)~=0xFFFFFFFC or bit32.extract(0xABCD,4,8)~=0xBC then {poi_v}() end "
            f"{mix_v}(clz) {mix_v}(crz) {mix_v}(bsw) {mix_v}(bre) "
            f"local cl_hi=math.clamp(15,0,10) local cl_lo=math.clamp(-5,0,10) if pcall(math.clamp,5,10,0)~=false then {poi_v}() end "
            f"local spa=string.split({sp_empty_s},',') local spb=string.split({sp_abc_s},'') if #spa~=3 or spa[2]~='' or #spb~=3 or spb[1]~='a' or spb[3]~='c' then {poi_v}() end "
            f"local tm={{10,20,30}} table.move(tm,1,2,2) if tm[1]~=10 or tm[2]~=10 or tm[3]~=20 then {poi_v}() end "
            f"{mix_v}(cl_hi) {mix_v}(cl_lo) {mix_v}(#spa) {mix_v}(#spb) {mix_v}(tm[3]) "
            f"{pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
        (
            f"if {pc_v}=={xor_const(pc_st7)} then {msk_v}=bit32.bor({msk_v},128) "
            f"if typeof(game)~={inst_s} or game.ClassName~={dm_s} or not game:IsA({sp_s}) or game:IsA({mdl_s}) then {poi_v}() end "
            f"if typeof(workspace)~={inst_s} or workspace.ClassName~={ws_s} or not workspace:IsA({wr_s}) or not workspace:IsA({pv_s}) or not workspace:IsA({mdl_s}) then {poi_v}() end "
            f"if workspace~=game:GetService({ws_s}) or game:GetService({plrs_s})~=game:FindFirstChildOfClass({plrs_s}) then {poi_v}() end "
            f"if type(game.IsA)~={t_fn_s} or type(workspace.FindFirstChild)~={t_fn_s} then {poi_v}() end "
            f"local rs=game:GetService({run_svc_s}) if typeof(rs)~={inst_s} or rs.ClassName~={run_svc_s} or (rs:IsClient() and rs:IsServer()) then {poi_v}() end "
            f"if type(version())~={t_str_s} or string.match(version(),{ver_pat_s})==nil then {poi_v}() end "
            f"local pt_items=Enum.PartType:GetEnumItems() if Enum.PartType:FromValue(2)~=Enum.PartType.Cylinder or Enum.PartType:FromName({ball_s})~=Enum.PartType.Ball then {poi_v}() end "
            f"{mix_v}(#pt_items) {mix_v}(Enum.PartType:FromValue(2).Value) "
            f"local f1=Instance.new({fld_s}) local f2=Instance.new({fld_s}) local p1=Instance.new({prt_s}) p1.Parent=f1 "
            f"if type(f1.Destroy)~={t_fn_s} or f1:FindFirstChildWhichIsA({bp_s})~=p1 or not p1:IsDescendantOf(f1) or p1:IsDescendantOf(game) then {poi_v}() end "
            f"if f1:GetFullName()~={fld_s} or p1:GetFullName()~={fp_s} then {poi_v}() end {mixs_v}(p1:GetFullName()) "
            f"f1:SetAttribute({attr_s},42) f1:SetAttribute({v3_a_s},Vector3.new(1,2,3)) f1:SetAttribute({c3_a_s},Color3.fromRGB(10,20,30)) f1:SetAttribute({nr_a_s},NumberRange.new(2,8)) f1:AddTag({tag_s}) "
            f"local csvc=game:GetService({cs_svc_s}) if #f1:GetTags()~=1 or #csvc:GetTagged({tag_s})~=0 then {poi_v}() end "
            f"local att=Instance.new({att_s}) att.Parent=p1 if #f1:GetDescendants()~=2 or att:FindFirstAncestorOfClass({fld_s})~=f1 or att:FindFirstAncestorWhichIsA({bp_s})~=p1 then {poi_v}() end "
            f"att:Destroy() "
            f"local f3=Instance.fromExisting(f1) if f3:GetAttribute({attr_s})~=42 or not f3:HasTag({tag_s}) then {poi_v}() end "
            f"local cl1=f1:Clone() if cl1:FindFirstChild({prt_s})==nil or cl1:GetAttribute({v3_a_s})~=Vector3.new(1,2,3) then {poi_v}() end "
            f"p1.Archivable=false local cl2=f1:Clone() if cl2:FindFirstChild({prt_s})~=nil then {poi_v}() end "
            f"local sig=f1.AttributeChanged local conn=sig:Connect(function() end) if typeof(sig)~={sig_s} or typeof(conn)~={conn_s} or conn.Connected~=true then {poi_v}() end "
            f"conn:Disconnect() if conn.Connected~=false or pcall(function() f1.Parent=p1 end)~=false or pcall(function() f1.Parent=f1 end)~=false then {poi_v}() end "
            f"cl1:Destroy() cl2:Destroy() f1:Destroy() f2:Destroy() f3:Destroy() "
            f"if pcall(Instance.new,{dm_s})~=false or pcall(Instance.new,{bp_s})~=false or pcall(function() game.ClassName={fake_s} end)~=false then {poi_v}() end "
            f"if pcall(function() return game.__NoSuchProp991 end)~=false or pcall(function() return workspace.__NoSuchProp991 end)~=false or pcall(function() return Vector3.new().__NoSuchProp991 end)~=false or pcall(function() return CFrame.new().__NoSuchProp991 end)~=false or pcall(function() return Enum.Material.__NoSuchEnum991 end)~=false then {poi_v}() end "
            f"local locked_objs={{game,Vector3.new(),CFrame.new(),Color3.new(),UDim2.new(),Random.new(1),DateTime.now(),SharedTable.new(),Enum,Enum.Material.Plastic}} "
            f"for _,obj in ipairs(locked_objs) do if getmetatable(obj)~={locked_s} then {poi_v}() end end "
            f"local env=_ENV or _G or {{}} local bad_g={bad_globals_expr} for _,bg in ipairs(bad_g) do if rawget(env,bg)~=nil then {poi_v}() end end "
            f"if type(require)=={t_fn_s} then local bad_m={bad_mods_expr} for _,bm in ipairs(bad_m) do local okm,mod=pcall(require,bm) if okm and mod~=nil then {poi_v}() end end end "
            f"do local p2b=buffer.create(4) local function mf32(v) buffer.writef32(p2b,0,v) {mix_v}(buffer.readu32(p2b,0)) end "
            f"local sg=Instance.new({sg_s}) local fr=Instance.new({fr_s}) fr.Position=UDim2.new(0,0,0,0) fr.Size=UDim2.new(0,{p2d_w},0,{p2d_h}) fr.Parent=sg "
            f"local p2=Instance.new({p2d_s}) p2.Parent=fr p2:SetControlPoints({p2d_pts_lua}) "
            f"mf32(p2:GetLength()) local p2p=p2:GetPositionOnCurve({p2d_ts[0]}) mf32(p2p.X.Scale) mf32(p2p.Y.Scale) "
            f"local p2t=p2:GetTangentOnCurve({p2d_ts[1]}) mf32(p2t.X) mf32(p2t.Y) "
            f"local p2pa=p2:GetPositionOnCurveArcLength({p2d_ts[2]}) mf32(p2pa.X.Scale) mf32(p2pa.Y.Scale) "
            f"local p2ta=p2:GetTangentOnCurveArcLength({p2d_ts[3]}) mf32(p2ta.X) mf32(p2ta.Y) sg:Destroy() end "
            f"{pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
        (
            f"if {pc_v}=={xor_const(pc_entry)} then {msk_v}=bit32.bor({msk_v},1) "
            f"if type(1)~={t_num_s} or type('')~={t_str_s} or type(true)~={t_bln_s} or type({{}})~={t_tbl_s} or type(function() end)~={t_fn_s} or type(nil)~={t_nil_s} then {poi_v}() end "
            f"if typeof==nil or typeof(1)~={t_num_s} or typeof('')~={t_str_s} or typeof({{}})~={t_tbl_s} then {poi_v}() end "
            f"if game==nil or workspace==nil or Instance==nil or Enum==nil or Vector3==nil or CFrame==nil or task==nil then {poi_v}() end "
            f"if string.dump~=nil or (debug and debug.gethook and debug.gethook()~=nil) or debug==nil or type(debug.info)~={t_fn_s} then {poi_v}() end "
            f"local l3,l2,l1 l3=function(ex) return type(debug.info(0,{f_opt_s}))=={t_fn_s} and {v3_l3_chk} and l3==ex end "
            f"l2=function(ex) return l3(ex) end l1=function(ex) return l2(ex) end "
            f"if not l1(l3) or debug.info({mix_v},{l_opt_s})<=0 or debug.info({mul_v},{l_opt_s})<=0 then {poi_v}() end "
            f"do local am,vm=debug.info({mix_v},'a') local al,vl=debug.info({mul_v},'a') local ah,vh=debug.info({sh_v},'a') "
            f"if {v3_arity_chk} then {poi_v}() end "
            f"if debug.info({mix_v},'s')~=debug.info({mul_v},'s') or debug.info({sh_v},'s')~=debug.info({poi_v},'s') then {poi_v}() end end "
            f"local nc={nc_expr} "
            f"for _,it in ipairs(nc) do local s,l,n,a,v=debug.info(it[1],{slnaf_s}) if s~={c_src_s} or l~=-1 or n~=it[2] or a~=0 or v~=true then {poi_v}() end {mixs_v}(n) {mix_v}(a*17+(v and 1 or 0)) end "
            f"local flibs={{math,string,table,bit32,buffer,vector,utf8}} for _,lib in ipairs(flibs) do if type(lib)~={t_tbl_s} or not table.isfrozen(lib) then {poi_v}() end end "
            f"local sent={{code=7331}} local okp,errp=pcall(error,sent,0) if okp~=false or not rawequal(errp,sent) then {poi_v}() end "
            f"local okx,r1x,r2x=xpcall(function() error(sent) end,function(e) return e,999 end) if okx~=false or not rawequal(r1x,sent) or r2x~=nil then {poi_v}() end "
            f"if pcall(collectgarbage,{col_g_s})~=false then {poi_v}() end "
            f"local okgc,gcv=pcall(collectgarbage,{cnt_g_s}) if not okgc or type(gcv)~={t_num_s} or gcv<=0 then {poi_v}() end "
            f"{pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
        (
            f"if {pc_v}=={xor_const(pc_st6)} then {msk_v}=bit32.bor({msk_v},64) "
            f"local st=SharedTable.new({{a=10,k=4}}) local inc=SharedTable.increment(st,'a',5) SharedTable.update(st,'k',function(old) return (old or 0)*3+1 end) local sz=SharedTable.size(st) "
            f"if type(st)~={t_ud_s} or typeof(st)~={st_s} then {poi_v}() end "
            f"local stf=SharedTable.cloneAndFreeze(st,true) if not SharedTable.isFrozen(stf) or pcall(function() stf.a=1 end)~=false then {poi_v}() end "
            f"{mix_v}(inc) {mix_v}(st.a) {mix_v}(st.k) {mix_v}(sz) "
            f"local cnt=Content.fromUri({uri_s}) if typeof(cnt)~={cnt_s} or cnt.Uri~={uri_s} then {poi_v}() end "
            f"local enc=game:GetService({enc_svc_s}) local emsg=buffer.fromstring({prb_s}) local edyn=buffer.fromstring({prb_dyn_s}) "
            f"local hs=enc:ComputeBufferHash(edyn,Enum.HashAlgorithm.Sha256) local hb3=enc:ComputeBufferHash(emsg,Enum.HashAlgorithm.Blake3) local hb2=enc:ComputeBufferHash(edyn,Enum.HashAlgorithm.Blake2b) local hs1=enc:ComputeBufferHash(edyn,Enum.HashAlgorithm.Sha1) local hm5=enc:ComputeBufferHash(edyn,Enum.HashAlgorithm.Md5) "
            f"if buffer.len(hs)~=32 or buffer.len(hb3)~=32 or buffer.len(hm5)~=16 then {poi_v}() end "
            f"local b64=enc:Base64Encode(emsg) if buffer.tostring(enc:Base64Decode(b64))~={prb_s} then {poi_v}() end "
            f"local comp=enc:CompressBuffer(buffer.fromstring(string.rep({abcd_s},32)),Enum.CompressionAlgorithm.Zstd) local decomp=enc:DecompressBuffer(comp,Enum.CompressionAlgorithm.Zstd) "
            f"{mix_v}(buffer.readu32(hs,0)) {mix_v}(buffer.readu32(hb3,0)) {mix_v}(buffer.readu32(hb2,0)) {mix_v}(buffer.readu32(hs1,0)) {mix_v}(buffer.readu32(hm5,0)) {mix_v}(#buffer.tostring(decomp)) "
            f"local http=game:GetService({http_svc_s}) local url=http:UrlEncode({url_in_s}) "
            f"if http:JSONEncode({{}})~={j_emp_s} or http:JSONEncode({{10,20}})~={j_arr_s} then {poi_v}() end "
            f"local jdec=http:JSONDecode(http:JSONEncode({{k=42}})) if type(jdec)~={t_tbl_s} or jdec.k~=42 or #http:GenerateGUID(false)<32 then {poi_v}() end "
            f"{mixs_v}(url) {pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
        (
            f"if {pc_v}=={xor_const(pc_st3)} then {msk_v}=bit32.bor({msk_v},8) "
            f"local tf=table.freeze({{a=10,b=20}}) if not table.isfrozen(tf) or pcall(function() tf.a=99 end)~=false then {poi_v}() end "
            f"local tc=table.clone(tf) if tc==tf or table.isfrozen(tc) then {poi_v}() end tc.a=99 if tc.a~=99 or table.find({{11,22,33}},22)~=2 then {poi_v}() end "
            f"local lt={{}} local lo=setmetatable({{}},{{__metatable=lt}}) if not rawequal(getmetatable(lo),lt) or pcall(setmetatable,lo,{{}})~=false then {poi_v}() end "
            f"local isum=0 local iobj=setmetatable({{10,20,30}},{{__iter=function(self) local i=0 return function() i+=1 if self[i] then return i,self[i]*2 end end end}}) "
            f"for k,v in iobj do isum+=k+v end if isum~=126 then {poi_v}() end "
            f"local dobj=setmetatable({{v=47}},{{__idiv=function(a,b) return math.floor(a.v/b)*10+(a.v%b) end,__concat=function(a,b) return tostring(a.v)..{colon_s}..tostring(b) end}}) "
            f"local dres=dobj//5 local cres=dobj..{ok_s} {mix_v}(dres) {mixs_v}(cres) "
            f"local np=newproxy(true) local mt=getmetatable(np) mt.__len=function() return 73 end mt.__call=function(_,x) return x*3+1 end mt.__index=function(_,k) return k..{ok_suf_s} end mt.__metatable={npl_s} "
            f"local nplen=#np local npcall=np(14) if type(np)~={t_ud_s} or typeof(np)~={t_ud_s} or np.probe~={prok_s} or getmetatable(np)~={npl_s} then {poi_v}() end "
            f"{mix_v}(nplen) {mix_v}(npcall) "
            f"local iym=coroutine.isyieldable() local iyp pcall(function() iyp=coroutine.isyieldable() end) local iyx xpcall(function() iyx=coroutine.isyieldable() end,function() end) "
            f"if not iym or not iyp or not iyx then {poi_v}() end "
            f"local mco=coroutine.running() local nst local cob=coroutine.create(function() nst=coroutine.status(mco) end) coroutine.resume(cob) "
            f"if nst~={norm_s} or coroutine.status(cob)~={dead_s} then {poi_v}() end "
            f"local fhit=0 local cofin=coroutine.create(function() coroutine.yield({step1_s}) return {done_s} end) coroutine.finally(cofin,function() fhit+=1 end) "
            f"local okcf,vcf=coroutine.resume(cofin) if not okcf or vcf~={step1_s} or fhit~=0 then {poi_v}() end coroutine.close(cofin) if fhit~=1 or coroutine.status(cofin)~={dead_s} then {poi_v}() end "
            f"local ccat local cocat=coroutine.create(function() debug.setmemorycategory({cat_s}) ccat=debug.getmemorycategory() end) coroutine.resume(cocat) "
            f"if ccat~={cat_s} or debug.getmemorycategory()=={cat_s} then {poi_v}() end "
            f"local sseq='' local th=task.spawn(function() sseq..={s_ch_s} end) sseq..={m_ch_s} if sseq~={sm_s} or type(th)~={t_thr_s} or typeof(th)~={t_thr_s} then {poi_v}() end task.cancel(th) "
            f"local dseq='' local thd=task.defer(function() dseq..={d_ch_s} end) dseq..={m_ch_s} if dseq~={m_ch_s} or typeof(thd)~={t_thr_s} then {poi_v}() end task.cancel(thd) "
            f"{pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
        (
            f"if {pc_v}=={xor_const(pc_st8)} then "
            f"{final_gate}"
        ),
        (
            f"if {pc_v}=={xor_const(pc_st2)} then {msk_v}=bit32.bor({msk_v},4) "
            f"local b=buffer.create(8) if typeof(b)~={t_buf_s} or getmetatable(b)~=nil then {poi_v}() end buffer.writef64(b,0,math.pi) "
            f"local lo32=buffer.readu32(b,0) local hi32=buffer.readu32(b,4) "
            f"buffer.copy(b,1,b,0,4) local ov32=buffer.readu32(b,1) "
            f"local b4=buffer.create(4) buffer.writeu8(b4,0,0xFF) buffer.writeu16(b4,2,0x8001) local i8v=buffer.readi8(b4,0) local i16v=buffer.readi16(b4,2) "
            f"local bb=buffer.create(4) buffer.writebits(bb,0,5,{v3_b1}) buffer.writebits(bb,5,7,{v3_b2}) local b1=buffer.readbits(bb,0,5) local b2=buffer.readbits(bb,5,7) "
            f"{mix_v}(lo32) {mix_v}(hi32) {mix_v}(ov32) {mix_v}(i8v) {mix_v}(i16v) {mix_v}(b1) {mix_v}(b2) "
            f"local sp1=string.pack({sp_f1_s},{hex(v3_pu)},3.25) local pu,pf=string.unpack({sp_f1_s},sp1) local sp2=string.pack({sp_f2_s},-123456,{xyz_s},{hi_s}) local s1,s2,s3=string.unpack({sp_f2_s},sp2) "
            f"{mix_v}(pu) {mix_v}(math.round(pf*100)) {mix_v}(s1) {mixs_v}(s2..s3) {mix_v}(string.packsize({sp_f3_s})) "
            f"local nfc=utf8.nfcnormalize('Cafe'..string.char(204,129)) local nfd=utf8.nfdnormalize('Caf'..string.char(195,169)) "
            f"local gc=0 for _ in utf8.graphemes('a'..string.char(204,129)..'b') do gc+=1 end local ulen,ubad=utf8.len('abc'..string.char(255)..'def') if ulen~=nil or ubad~=4 then {poi_v}() end "
            f"{mixs_v}(nfc) {mixs_v}(nfd) {mix_v}(gc) {pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
        (
            f"if {pc_v}=={xor_const(pc_st5)} then {msk_v}=bit32.bor({msk_v},32) "
            f"local cf=CFrame.fromAxisAngle(Vector3.new(1,2,3).Unit,1.25) local comps={{cf:GetComponents()}} local c4=math.round(comps[4]*100000) local c9=math.round(comps[9]*100000) "
            f"if #comps~=12 then {poi_v}() end "
            f"local cfe=CFrame.fromEulerAngles(0.5,1.0,-0.25,Enum.RotationOrder.YXZ) local rx,ry,rz=cfe:ToEulerAngles(Enum.RotationOrder.YXZ) local erx=math.round(rx*10000) local ery=math.round(ry*10000) local erz=math.round(rz*10000) "
            f"local look=CFrame.lookAt(Vector3.new(0,0,0),Vector3.new(3,0,4)) if math.round(look.LookVector.X*10000)~=6000 or math.round(look.LookVector.Z*10000)~=8000 then {poi_v}() end "
            f"{mix_v}(c4) {mix_v}(c9) {mix_v}(erx) {mix_v}(ery) {mix_v}(erz) "
            f"local c3=Color3.fromRGB(255,128,0) local h,s,val=c3:ToHSV() local hh=math.round(h*1000) local ss=math.round(s*1000) local vv=math.round(val*1000) "
            f"local chsv=Color3.fromHSV(0.6,0.8,0.9) local hr=math.round(chsv.R*100000) local hg=math.round(chsv.G*100000) local hb=math.round(chsv.B*100000) "
            f"local hex=Color3.fromHex({hex_in_s}):ToHex() local bc=BrickColor.new({bred_s}).Number "
            f"{mix_v}(hh) {mix_v}(ss) {mix_v}(vv) {mix_v}(hr) {mix_v}(hg) {mix_v}(hb) {mixs_v}(hex) {mix_v}(bc) "
            f"local ts=game:GetService({twn_svc_s}) local te=math.round(ts:GetValue(0.37,Enum.EasingStyle.Elastic,Enum.EasingDirection.Out)*1000000) local tb=math.round(ts:GetValue(0.42,Enum.EasingStyle.Bounce,Enum.EasingDirection.InOut)*1000000) local tk=math.round(ts:GetValue(0.25,Enum.EasingStyle.Back,Enum.EasingDirection.In)*1000000) "
            f"{mix_v}(te) {mix_v}(tb) {mix_v}(tk) "
            f"local pp=PhysicalProperties.new(Enum.Material.Granite) local pd=math.round(pp.Density*10000) local pf=math.round(pp.Friction*10000) local pe=math.round(pp.Elasticity*10000) "
            f"{mix_v}(pd) {mix_v}(pf) {mix_v}(pe) "
            f"local dt=DateTime.fromUnixTimestamp({v3_ts}) local iso=dt:ToIsoDate() local utc=dt:ToUniversalTime() "
            f"{mixs_v}(iso) {mix_v}(utc.Year*10000+utc.Month*100+utc.Day) "
            f"local ud=UDim2.new(0.25,10,0.5,-20):Lerp(UDim2.new(0.75,30,1.0,20),0.5) local rect=Rect.new(10,20,50,80) local ray=Ray.new(Vector3.new(0,0,0),Vector3.new(0,10,0)) local reg=Region3.new(Vector3.new(-2,0,1),Vector3.new(4,8,7)) local fnt=Font.fromEnum(Enum.Font.GothamBold) "
            f"if ud.X.Scale~=0.5 or ud.X.Offset~=20 or rect.Width~=40 or ray:Distance(Vector3.new(3,5,4))~=5 or reg.Size~=Vector3.new(6,8,6) or typeof(fnt)~={fnt_s} or fnt.Weight.Name~={bold_s} then {poi_v}() end "
            f"local ns=NumberSequence.new(5) local cs=ColorSequence.new(Color3.fromRGB(20,40,60),Color3.fromRGB(200,100,50)) "
            f"if #ns.Keypoints~=2 or ns.Keypoints[1].Time~=0 or ns.Keypoints[2].Time~=1 or #cs.Keypoints~=2 then {poi_v}() end "
            f"local rcp=RaycastParams.new() local ovp=OverlapParams.new() "
            f"if rcp.FilterType~=Enum.RaycastFilterType.Exclude or rcp.RespectCanCollide~=false or pcall(function() rcp.FilterType=99999 end)~=false or ovp.MaxParts~=0 then {poi_v}() end "
            f"{mix_v}(#ns.Keypoints) {mix_v}(ns.Keypoints[2].Value) {mix_v}(#cs.Keypoints) "
            f"{pc_v}={sh_v}({a1_v},{a2_v}) "
        ),
    ]
    rng.shuffle(branches)
    body_chain = branches[0] + "".join("else" + b for b in branches[1:])

    code = (
        f"do local {tamp_v}=false "
        f"local function {trip_v}() {tamp_v}=true {set_det}while true do error('',0) end end "
        f"local function {mul_v}(a,b) local al=bit32.band(a,0xFFFF) local ah=bit32.rshift(a,16) local bl=bit32.band(b,0xFFFF) local bh=bit32.rshift(b,16) local lo=al*bl local mid=((ah*bl)+(al*bh))%65536 return (lo+mid*65536)%4294967296 end "
        f"local function {sh_v}(a,b) local h=bit32.bxor(a,bit32.lrotate(b,{hash_rl})) h={mul_v}(bit32.bxor(h,bit32.rshift(h,{hash_s1})),{hash_k1}) h={mul_v}(bit32.bxor(h,bit32.rshift(h,{hash_s2})),{hash_k2}) return bit32.bxor(h,bit32.rshift(h,15)) end "
        f"local {a1_v}={xor_const(init_a1)} local {a2_v}={xor_const(init_a2)} "
        f"local function {mix_v}(v) local n=math.floor(tonumber(v) or 0)%4294967296 {a1_v}=bit32.bxor({a1_v},n) {a1_v}={mul_v}(bit32.lrotate({a1_v},{rot_l}),{mul_k}) {a2_v}=bit32.bxor(({a2_v}+n+{xor_const(add_k)})%4294967296,bit32.rrotate({a1_v},{rot_r})) end "
        f"local function {mixs_v}(s) for i=1,#s do {mix_v}(string.byte(s,i)*(i+31)) end end "
        f"local function {poi_v}() {a1_v}=bit32.bxor({a1_v},{xor_const(0xDEADC0DE)}) {a2_v}=bit32.bxor({a2_v},{xor_const(0xBADF00D5)}) {trip_v}() end "
        f"local {t0_v}=(os and os.clock and os.clock()) or 0 "
        f"local {pc_v}={sh_v}({a1_v},{a2_v}) local {msk_v}=0 local {stp_v}=0 local {dn_v}=false "
        f"while not {dn_v} do {stp_v}+=1 if {stp_v}>16 then {poi_v}() end "
        f"{body_chain}"
        f"else {poi_v}() end end end "
    )
    return code


def build_anti_tamper(seeds, rng, var_k, encode_fn, detect_var=None, level="full", version="v3", target="luau", out_vars=None, at_meta=None, in_vm=False):
    if version == "v1":
        return build_anti_tamper_v1(seeds, rng, var_k, encode_fn, detect_var=detect_var, level=level)
    if version == "v3":
        return build_anti_tamper_v3(seeds, rng, var_k, encode_fn, detect_var=detect_var, target=target, level=level, out_vars=out_vars, at_meta=at_meta, in_vm=in_vm)
    return build_anti_tamper_v2(seeds, rng, var_k, encode_fn, detect_var=detect_var, target=target, level=level, in_vm=in_vm)


def build_runtime_footer(var_Q, var_G, safeenv=False):
    if safeenv:
        return f"end)({{}},table.unpack or unpack,{{}},{{}},nil,{{}}) end)(...)"
    return f"end)(getfenv and getfenv() or _ENV,table.unpack or unpack,{{}},{{}},nil,{{}}) end)(...)"
    
