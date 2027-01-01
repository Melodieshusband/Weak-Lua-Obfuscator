import struct


def _slot_mask_num(vault_seed, idx):
    x = ((vault_seed ^ (idx * 0x9E3779B1)) & 0xFFFFFFFF)
    x = ((x ^ (x >> 16)) * 0x85EBCA6B) & 0xFFFFFFFF
    lo = x ^ ((x >> 13) & 0xFFFFFFFF)
    hi = ((lo * 0xC2B2AE35 + idx * 0x27D4EB2F) & 0xFFFFFFFF)
    return lo, hi


def _slot_mask_str_byte(vault_seed, idx, j):
    return (vault_seed + idx * 167 + j * 37) & 0xFF


def pack_vault_blob(nums, strs, magic1, magic2, vault_seed=0x5A3C9617):
    parts = [struct.pack("<IIHH", magic1 & 0xFFFFFFFF, magic2 & 0xFFFFFFFF, len(nums), len(strs))]
    for idx0, v in enumerate(nums):
        lo, hi = struct.unpack("<II", struct.pack("<d", float(v)))
        mlo, mhi = _slot_mask_num(vault_seed, idx0 + 1)
        parts.append(struct.pack("<II", lo ^ mlo, hi ^ mhi))
    for idx0, s in enumerate(strs):
        b = b"".join(bytes([ord(ch)]) if ord(ch) <= 255 else ch.encode("utf-8") for ch in s)
        if len(b) > 65535:
            b = b[:65535]
        parts.append(struct.pack("<H", len(b)))
        parts.append(bytes(bv ^ _slot_mask_str_byte(vault_seed, idx0 + 1, j) for j, bv in enumerate(b)))
    return b"".join(parts)


def build_vm_bootloader_source(xor_mask, exp_val, m2_val, vault_seed=0x5A3C9617):
    return (
        "local raw,bc,bw,b32,bw32,b16,bu8,bf64,bstr,bx,mfloor,brsh=... "
        "local function bmul(a,b) return ((a%65536)*b+((mfloor(a/65536)*b)%65536)*65536)%4294967296 end "
        "local n=#raw "
        "local buf=bc(n) "
        "for i=1,n do bw(buf,i-1,raw[i]) end "
        "local m1=b32(buf,0) "
        "local m2=b32(buf,4) "
        "local nn=b16(buf,8) "
        "local ns=b16(buf,10) "
        "local str_off={} "
        "local pos=12+nn*8 "
        "for i=1,ns do local sl=b16(buf,pos) str_off[i]=pos+2 pos=pos+2+sl end "
        f"local inv_t=(bx(m1,{xor_mask})=={exp_val}) "
        "local inv_f=not inv_t "
        f"local z0=bx(m2,{m2_val}) "
        "local sb=bc(8) "
        "local function get_n(k) "
        "local idx=bx(k,z0) "
        "local off=12+(idx-1)*8 "
        "local lo=b32(buf,off) "
        "local hi=b32(buf,off+4) "
        f"local x=bx({vault_seed},(idx*2654435761)%4294967296) "
        "x=bmul(bx(x,brsh(x,16)),2246822507) "
        "local mlo=bx(x,brsh(x,13)) "
        "local mhi=(bmul(mlo,3266489909)+idx*668265263)%4294967296 "
        "bw32(sb,0,bx(lo,mlo)) "
        "bw32(sb,4,bx(hi,mhi)) "
        "return bf64(sb,0) "
        "end "
        "local function get_s(k) "
        "local idx=bx(k,z0) "
        "local off=str_off[idx] "
        "local sl=b16(buf,off-2) "
        "local tb=bc(sl) "
        "for j=0,sl-1 do "
        f"local mv=({vault_seed}+idx*167+j*37)%256 "
        "bw(tb,j,bx(bu8(buf,off+j),mv)) "
        "end "
        "return bstr(tb,0,sl) "
        "end "
        "return get_n,get_s,inv_t,inv_f,z0"
    )
