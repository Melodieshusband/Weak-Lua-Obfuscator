import struct


def pack_vault_blob(nums, strs, magic1, magic2):
    parts = [struct.pack("<IIHH", magic1 & 0xFFFFFFFF, magic2 & 0xFFFFFFFF, len(nums), len(strs))]
    for v in nums:
        parts.append(struct.pack("<d", float(v)))
    for s in strs:
        b = b"".join(bytes([ord(ch)]) if ord(ch) <= 255 else ch.encode("utf-8") for ch in s)
        if len(b) > 65535:
            b = b[:65535]
        parts.append(struct.pack("<H", len(b)))
        parts.append(b)
    return b"".join(parts)


def build_vm_bootloader_source(xor_mask, exp_val, m2_val):
    return (
        "local raw,bc,bw,b32,b16,bf64,bstr,bx=... "
        "local n=#raw "
        "local buf=bc(n) "
        "for i=1,n do bw(buf,i-1,raw[i]) end "
        "local m1=b32(buf,0) "
        "local m2=b32(buf,4) "
        "local nn=b16(buf,8) "
        "local ns=b16(buf,10) "
        "local nv={} "
        "local pos=12 "
        "for i=1,nn do nv[i]=bf64(buf,pos) pos=pos+8 end "
        "local sv={} "
        "for i=1,ns do local sl=b16(buf,pos) pos=pos+2 sv[i]=bstr(buf,pos,sl) pos=pos+sl end "
        f"local inv_t=(bx(m1,{xor_mask})=={exp_val}) "
        "local inv_f=not inv_t "
        f"local z0=bx(m2,{m2_val}) "
        "return nv,sv,inv_t,inv_f,z0"
    )
