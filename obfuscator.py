import random
import secrets
from crypto import make_seeds, encode_string, encrypt_bytes, hmac_sha256
from codegen import (
    reset_names, gen_name, loader_expr,
    build_runtime_header, build_vm_dispatch,
    build_anti_tamper, build_runtime_footer,
    deflate_tables_blob, build_luajit_polyfill, build_lua51_polyfill,
    build_lua52_polyfill, build_lua53_polyfill, build_lua54_polyfill, build_lua55_polyfill,
    build_fivem_polyfill, build_glua_polyfill,
)
from vm import try_compile_vm, bytecode_to_lua, bytecode_to_lua_legacy
from string_fold import fold_strings, fold_strings_pooled
from number_fold import fold_numbers

from ast_cff import flatten_source as ast_flatten_source, native_transform_source
from kvault import pack_vault_blob, build_vm_bootloader_source

MIN_CHUNKS = 3
MAX_CHUNKS = 7

def split_source(source, n):
    size = max(1, len(source) // n)
    chunks = []
    for i in range(n):
        start = i * size
        end = start + size if i < n - 1 else len(source)
        chunks.append(source[start:end])
    return [c for c in chunks if c]

class Obfuscator:
    def __init__(self, source, watermark="Weak_Obfuscator"):
        self.source = source
        self.watermark = watermark
        self.seeds = make_seeds()
        self.call_counter = 0
        self.rng = random.Random(secrets.randbits(128))
        reset_names()

        self.var_V = gen_name()
        self.var_k = gen_name()
        self.var_f = gen_name()
        self.var_B = gen_name()
        self.var_n = gen_name()
        self.var_Q = gen_name()
        self.var_G = gen_name()
        self.var_y = gen_name()
        self.var_o = gen_name()
        self.var_S = gen_name()
        self.var_e = gen_name()
        self.var_z = gen_name()
        self.var_h = gen_name()
        self.var_r = gen_name()

        self.wm_var = f"_WO_{secrets.randbelow(10**19 - 10**18) + 10**18}"

    def next_call_id(self):
        self.call_counter += 1
        return self.call_counter

    def gen_salt(self):
        return (
            self.rng.randint(100000, 2**31 - 1),
            self.rng.randint(100000, 2**31 - 1),
            self.rng.randint(100000, 2**31 - 1),
        )

    def encode(self, text):
        call_id = self.next_call_id()
        s0, s2, s3 = self.gen_salt()
        encoded = encode_string(text, call_id, self.seeds, salt=(s0, s2, s3))
        if encoded is None:
            call_id = self.next_call_id()
            s0, s2, s3 = self.gen_salt()
            encoded = encode_string(text, call_id, self.seeds, salt=(s0, s2, s3))
        return encoded, call_id, s0, s2, s3

    def k_call(self, text, ret_type=1):
        encoded, call_id, s0, s2, s3 = self.encode(text)
        return f'{self.var_k}("{encoded}",{ret_type},{s0},{call_id},{call_id},{s2},{s3})'

    def k_call_uncompressed(self, text, ret_type=1):
        call_id = self.next_call_id()
        s0, s2, s3 = self.gen_salt()
        encoded = encode_string(text, call_id, self.seeds, allow_compress=False, salt=(s0, s2, s3))
        if encoded is None:
            call_id = self.next_call_id()
            s0, s2, s3 = self.gen_salt()
            encoded = encode_string(text, call_id, self.seeds, allow_compress=False, salt=(s0, s2, s3))
        return f'{self.var_k}("{encoded}",{ret_type},{s0},{call_id},{call_id},{s2},{s3})'

    def build_chunk_loader(self, chunks, result_var):
        rng = self.rng

        buf_var  = gen_name()
        fn_var   = gen_name()
        ok_var   = gen_name()
        er_var   = gen_name()
        ls_var   = gen_name()
        pk_var   = gen_name()

        encoded_chunks = []
        for chunk in chunks:
            cid = self.next_call_id()
            csalt = self.gen_salt()
            enc = encode_string(chunk, cid, self.seeds, salt=csalt)
            if enc is None:
                cid = self.next_call_id()
                csalt = self.gen_salt()
                enc = encode_string(chunk, cid, self.seeds, salt=csalt)
            encoded_chunks.append((enc, cid, csalt))

        lines = []
        canary = rng.randint(1000000, 9999999)
        c_fn = gen_name()
        c_ok = gen_name()
        c_bad = gen_name()
        lines.append(f"local {ls_var}={loader_expr()} ")
        lines.append(f"if type({ls_var})~='function' then error('',0) end ")
        lines.append(f"local {c_ok},{c_fn}=pcall({ls_var},'return {canary}') ")
        lines.append(f"if not {c_ok} or type({c_fn})~='function' or {c_fn}()~={canary} then error('',0) end ")
        lines.append(f"local {buf_var}='' ")

        for enc, cid, csalt in encoded_chunks:
            dv  = gen_name()
            s0, s2, s3 = csalt
            lines.append(
                f"do "
                f"local {dv}={self.var_k}(\"{enc}\",1,{s0},{cid},{cid},{s2},{s3}) "
                f"if type({dv})=='string' then {buf_var}={buf_var}..{dv} end "
                f"end "
            )

        env_var  = gen_name()
        wrap_var = gen_name()
        kn_var   = gen_name()
        var_k = self.var_k
        lines.append(
            f"local {env_var}=setmetatable({{}},{{__index=(getfenv and getfenv(0)) or _ENV or {{}}}}) "
            f"do local {kn_var}={self.k_call(self.var_k, ret_type=1)} if type({kn_var})=='string' then {env_var}[{kn_var}]={var_k} end end "
            f"local {wrap_var}='return (function(...)' .. {buf_var} .. ' end)(...)' "
            f"local {fn_var},{er_var} "
            f"if setfenv then {fn_var},{er_var}={ls_var}({wrap_var}) if {fn_var} then setfenv({fn_var},{env_var}) end "
            f"else {fn_var},{er_var}={ls_var}({wrap_var},nil,'t',{env_var}) end "
            f"{buf_var}=nil {wrap_var}=nil "
            f"if not {fn_var} then error({er_var} or '',0) end "
            f"local {pk_var}={{pcall({fn_var})}} "
            f"local {ok_var}={pk_var}[1] "
            f"if not {ok_var} then error({pk_var}[2] or '',0) end "
            f"{result_var}={pk_var} "
        )

        return "".join(lines)

    def build_hidden_chunk(self, lua_source, env_names=None):
        ls_v = gen_name()
        env_v = gen_name()
        fn_v = gen_name()
        er_v = gen_name()
        lines = []
        lines.append(f"local {ls_v}={loader_expr()} ")
        lines.append(f"if type({ls_v})~='function' then error('',0) end ")
        lines.append(
            f"local {env_v}=setmetatable({{}},{{__index=(getfenv and getfenv(0)) or _ENV or {{}}}}) "
        )
        for real_name in (env_names or []):
            kn_v = gen_name()
            lines.append(
                f"do local {kn_v}={self.k_call(real_name, ret_type=1)} "
                f"{env_v}[{kn_v}]={real_name} end "
            )
        lines.append(
            f"local {fn_v},{er_v} "
            f"if setfenv then {fn_v},{er_v}={ls_v}({self.k_call(lua_source, ret_type=1)}) if {fn_v} then setfenv({fn_v},{env_v}) end "
            f"else {fn_v},{er_v}={ls_v}({self.k_call(lua_source, ret_type=1)},nil,'t',{env_v}) end "
            f"if not {fn_v} then error({er_v} or '',0) end "
        )
        return "".join(lines), fn_v

    def build_vm_data_expr(self, bytecode, prims, at_binding=None, at_meta=None):
        cid = self.next_call_id()
        if at_binding and at_meta and "out1" in at_meta:
            out1_val = at_meta["out1"]
            out2_val = at_meta["out2"]
            vm_seeds = dict(self.seeds)
            vm_seeds["KEY"] = [
                w ^ (out1_val if i % 2 == 0 else out2_val)
                for i, w in enumerate(self.seeds["KEY"])
            ]
            vm_seeds["MACKEY"] = bytes(
                b ^ (((out1_val if i % 2 == 0 else out2_val) >> ((i % 4) * 8)) & 0xFF)
                for i, b in enumerate(self.seeds["MACKEY"])
            )
        else:
            vm_seeds = self.seeds

        enc = encrypt_bytes(bytecode, cid, vm_seeds)
        from crypto import build_alphabet, base91_encode
        alphabet = build_alphabet(self.seeds["KEY"], self.seeds["NONCE_BASE"], self.seeds.get("CC"), self.seeds.get("ROT"), self.seeds.get("NC", (0xC2B2AE35, 0x9E3779B9)), self.seeds.get("AS", 0xA5A5A5A5))
        b91 = base91_encode(enc, alphabet)
        arr_v = gen_name()
        out_v = gen_name()
        i_v = gen_name()
        nw_v = gen_name()
        ks_v = prims["ks"]
        xorb_v = prims["xorb"]
        blk_v = prims["blk"]
        nb_v = prims["nb"]
        g3_v = prims["g3"]
        verify_v = prims["mac_verify"]

        mac_key = vm_seeds["MACKEY"]
        tag = hmac_sha256(mac_key, enc)

        exp_v = gen_name()

        if at_binding and at_meta and "out1" in at_meta:
            at_out1_v, at_out2_v = at_binding
            out1_val = at_meta["out1"]
            out2_val = at_meta["out2"]
            masked_cid = (cid % 4294967296) ^ out1_val
            commit_msg = out1_val.to_bytes(4, "little") + out2_val.to_bytes(4, "little")
            commit_tag = hmac_sha256(tag, commit_msg)
            tag_lit = "{" + ",".join(str(b) for b in commit_tag) + "}"
            ob_v = gen_name()
            out_bytes_decl = (
                f"local {ob_v}={{bit32.extract({at_out1_v},0,8),bit32.extract({at_out1_v},8,8),bit32.extract({at_out1_v},16,8),bit32.extract({at_out1_v},24,8),"
                f"bit32.extract({at_out2_v},0,8),bit32.extract({at_out2_v},8,8),bit32.extract({at_out2_v},16,8),bit32.extract({at_out2_v},24,8)}} "
            )
            verify_call = f"{arr_v}={verify_v}({exp_v},{arr_v},{ob_v}) "
            cid_expr = f"bit32.bxor({masked_cid},{at_out1_v})%4294967296"
        else:
            tag_lit = "{" + ",".join(str(b) for b in tag) + "}"
            out_bytes_decl = ""
            verify_call = f"{arr_v}={verify_v}({exp_v},{arr_v}) "
            cid_expr = f"{cid}%4294967296"

        nc0, nc1 = self.seeds.get("NC", (3266489909, 2654435769))
        expr = (
            f"(function() local {arr_v}={g3_v}(\"{b91}\") "
            f"local {exp_v}={tag_lit} "
            f"{out_bytes_decl}"
            f"{verify_call}"
            f"local {nw_v}={blk_v}({cid_expr},{nb_v},{nc0},{nc1}) "
            f"local {out_v}={ks_v}({nw_v}[1],{nw_v}[2],#{arr_v}) "
            f"for {i_v}=1,#{arr_v} do {arr_v}[{i_v}]={xorb_v}({arr_v}[{i_v}],{out_v}[{i_v}]) end "
            f"return {arr_v} end)()"
        )
        return expr

    def obfuscate(self, force_vm=False, force_fold=False, anti_tamper_level="full", hide_vm_source=False, at_version="v3", at_target="luau", cff_mode="full", no_hmac=False, fast_vm=False, native_mode=False):
        source = self.source
        rng = self.rng

        if force_fold or native_mode:
            use_vm = False
        else:
            bytecode_result = try_compile_vm(source, rng=rng, target=at_target, cff_mode=cff_mode, fast_vm=fast_vm)
            if bytecode_result is not None:
                bytecode, opmap, bc_format = bytecode_result
                use_vm = True
            else:
                if force_vm:
                    raise RuntimeError("--vm Error")
                use_vm = False

        detect_var = gen_name()

        header, prims = build_runtime_header(
            self.seeds,
            self.var_k, self.var_Q, self.var_G,
            self.var_B, self.var_f, self.var_V,
            self.wm_var,
            target=at_target,
            no_hmac=no_hmac,
            detect_var=detect_var,
            use_loadstring=hide_vm_source,
        )

        if at_target == "luajit":
            header = build_luajit_polyfill() + header
        elif at_target == "lua51":
            header = build_lua51_polyfill() + header
        elif at_target == "lua52":
            header = build_lua52_polyfill() + header
        elif at_target == "lua53":
            header = build_lua53_polyfill() + header
        elif at_target == "lua54":
            header = build_lua54_polyfill() + header
        elif at_target == "lua55":
            header = build_lua55_polyfill() + header
        elif at_target == "fivem":
            header = build_fivem_polyfill() + header
        elif at_target == "glua":
            header = build_glua_polyfill() + header

        it = prims["inflate_tables"]
        tables_blob = deflate_tables_blob()
        tables_expr = self.k_call_uncompressed(tables_blob)
        tables_parsed_v = gen_name()
        header += (
            f"local {tables_parsed_v}={it['parsetables']}({tables_expr}) "
            f"{it['lenbase']}={tables_parsed_v}[1] "
            f"{it['lenextra']}={tables_parsed_v}[2] "
            f"{it['distbase']}={tables_parsed_v}[3] "
            f"{it['distextra']}={tables_parsed_v}[4] "
            f"{it['clenorder']}={tables_parsed_v}[5] "
        )
        if not no_hmac and anti_tamper_level != "none":
            tbl_raw = bytes(int(x) & 0xFF for sub in tables_blob.split(";") for x in sub.split(",") if x)
            tbl_tag = hmac_sha256(self.seeds["MACKEY"], tbl_raw)
            tbl_tag_lit = "{" + ",".join(str(b) for b in tbl_tag) + "}"
            tb_v = gen_name()
            t_ti_v = gen_name()
            t_j_v = gen_name()
            t_got_v = gen_name()
            t_exp_v = gen_name()
            mac_b_name = prims["mac_bytes"]
            hmac_fn = prims["hmac256"]
            header += (
                f"do local {tb_v}={{}} "
                f"for {t_ti_v}=1,5 do for {t_j_v}=1,#{tables_parsed_v}[{t_ti_v}] do {tb_v}[#{tb_v}+1]={tables_parsed_v}[{t_ti_v}][{t_j_v}]%256 end end "
                f"local {t_got_v}={hmac_fn}({mac_b_name},{tb_v}) local {t_exp_v}={tbl_tag_lit} "
                f"for {t_j_v}=1,32 do if {t_got_v}[{t_j_v}]~={t_exp_v}[{t_j_v}] then {detect_var}=true error('',0) end end end "
            )

        if use_vm:
            dispatch_expr, hashes = build_vm_dispatch(rng)
            expected_count, expected_sum, expected_xor = hashes.get("__meta__", (0, 0, 0))
            verify_fn_v = gen_name()
            if hide_vm_source:
                dispatch_loader, dispatch_fn_v = self.build_hidden_chunk(f"return {dispatch_expr}")
                dispatch_table = f"{dispatch_loader}local {self.var_V},{verify_fn_v}={dispatch_fn_v}() "
            else:
                dispatch_table = f"local {self.var_V},{verify_fn_v}=(function() return {dispatch_expr} end)() "

            if anti_tamper_level != "none" and expected_count > 0:
                chk_cnt_v = gen_name()
                chk_sum_v = gen_name()
                chk_xor_v = gen_name()
                chk_ok_v  = gen_name()
                snap_v    = gen_name()
                disp_hmac_code = ""
                if not no_hmac:
                    disp_raw = (
                        (expected_count & 0xFFFFFFFF).to_bytes(4, "little")
                        + (expected_sum & 0xFFFFFFFF).to_bytes(4, "little")
                        + (expected_xor & 0xFFFFFFFF).to_bytes(4, "little")
                    )
                    disp_tag = hmac_sha256(self.seeds["MACKEY"], disp_raw)
                    disp_tag_lit = "{" + ",".join(str(b) for b in disp_tag) + "}"
                    db_v = gen_name()
                    d_got_v = gen_name()
                    d_exp_v = gen_name()
                    d_j_v = gen_name()
                    mac_b_name = prims["mac_bytes"]
                    hmac_fn = prims["hmac256"]
                    disp_hmac_code = (
                        f"local {db_v}={{bit32.extract({chk_cnt_v},0,8),bit32.extract({chk_cnt_v},8,8),bit32.extract({chk_cnt_v},16,8),bit32.extract({chk_cnt_v},24,8),"
                        f"bit32.extract({chk_sum_v},0,8),bit32.extract({chk_sum_v},8,8),bit32.extract({chk_sum_v},16,8),bit32.extract({chk_sum_v},24,8),"
                        f"bit32.extract({chk_xor_v},0,8),bit32.extract({chk_xor_v},8,8),bit32.extract({chk_xor_v},16,8),bit32.extract({chk_xor_v},24,8)}} "
                        f"local {d_got_v}={hmac_fn}({mac_b_name},{db_v}) local {d_exp_v}={disp_tag_lit} "
                        f"for {d_j_v}=1,32 do if {d_got_v}[{d_j_v}]~={d_exp_v}[{d_j_v}] then {detect_var}=true error('',0) end end "
                    )
                dispatch_verify = (
                    f"local {snap_v}={self.var_V} "
                    f"do local {chk_cnt_v},{chk_sum_v},{chk_xor_v},{chk_ok_v}={verify_fn_v}() "
                    f"if {chk_cnt_v}~={expected_count} or {chk_sum_v}~={expected_sum} or {chk_xor_v}~={expected_xor} or not {chk_ok_v} or {self.var_V}~={snap_v} then "
                    f"{detect_var}=true error('',0) "
                    f"end "
                    f"{disp_hmac_code}"
                    f"end "
                )
                dispatch_table += dispatch_verify
        else:
            dispatch_table = ""

        use_v3_binding = (at_version == "v3" and at_target == "roblox" and anti_tamper_level != "none")
        if use_v3_binding:
            at_out1_v, at_out2_v = gen_name(), gen_name()
            at_decl = f"local {at_out1_v},{at_out2_v}=0,0 "
            at_binding = (at_out1_v, at_out2_v)
        else:
            at_decl = ""
            at_binding = None

        at_meta = {}
        anti_tamper = None
        if use_vm and anti_tamper_level != "none":
            at_k_param = gen_name()
            at_det_param = gen_name()
            at_in_binding = (gen_name(), gen_name()) if use_v3_binding else None
            at_meta_vm = {}
            at_raw = build_anti_tamper(
                self.seeds, rng, at_k_param, self.encode, detect_var=at_det_param,
                level=anti_tamper_level, version=at_version, target=at_target, out_vars=at_in_binding, at_meta=at_meta_vm, in_vm=True,
            )
            if at_raw:
                if use_v3_binding:
                    at_src = f"local {at_k_param}=... local {at_det_param}=false local {at_in_binding[0]},{at_in_binding[1]}=0,0 {at_raw} return {at_in_binding[0]},{at_in_binding[1]},{at_det_param}"
                else:
                    at_src = f"local {at_k_param}=... local {at_det_param}=false {at_raw} return {at_det_param}"
                at_bc_res = try_compile_vm(at_src, rng=rng, target=at_target, cff_mode=cff_mode, fast_vm=fast_vm)
                if at_bc_res is not None:
                    at_bc, at_opmap, at_fmt = at_bc_res
                    at_data_expr = self.build_vm_data_expr(at_bc, prims, at_binding=None, at_meta=None)
                    at_encode_fn = bytecode_to_lua if at_fmt == "mltn" else bytecode_to_lua_legacy
                    at_payload = at_encode_fn(at_bc, rng, gen_name, at_opmap, data_expr=at_data_expr, detect_var=detect_var, key_expr=prims.get("key"), target=at_target, fast_vm=fast_vm)
                    at_det_res = gen_name()
                    at_meta = at_meta_vm
                    if use_v3_binding:
                        anti_tamper = f"{at_decl}local {at_det_res}=false {at_out1_v},{at_out2_v},{at_det_res}=(function(...) {at_payload} end)({self.var_k}) if {at_det_res} then {detect_var}=true error('',0) end "
                    else:
                        anti_tamper = f"local {at_det_res}=(function(...) {at_payload} end)({self.var_k}) if {at_det_res} then {detect_var}=true error('',0) end "

        if anti_tamper is None:
            at_meta = {}
            anti_tamper = at_decl + build_anti_tamper(
                self.seeds, rng, self.var_k, self.encode, detect_var=detect_var,
                level=anti_tamper_level, version=at_version, target=at_target, out_vars=at_binding, at_meta=at_meta,
            )

        sm_var = gen_name()
        sid1 = rng.randint(1000000,   5000000)
        sid2 = rng.randint(5000001,   9000000)
        sid3 = rng.randint(9000001,  13000000)
        sid4 = rng.randint(13000001, 16000000)

        junk_sids = [rng.randint(1000000, 16000000) for _ in range(12)]
        junk_blocks = []
        for sid in junk_sids:
            v_a = gen_name()
            v_b = gen_name()
            v_t = gen_name()
            n1 = rng.randint(100, 9999)
            n2 = rng.randint(5, 30)
            kind = rng.randint(1, 7)
            if kind == 1:
                junk_blocks.append(
                    f"elseif {sm_var}=={sid} then "
                    f"local {v_a}={n1} "
                    f"if ({v_a}*{v_a})%4==2 then "
                    f"local {v_t}={{}} for {v_b}=1,{n2} do {v_t}[{v_b}]={v_b}*{n1} end "
                    f"{sm_var}={sid4} else {sm_var}={rng.randint(1000000, 16000000)} end"
                )
            elif kind == 2:
                junk_blocks.append(
                    f"elseif {sm_var}=={sid} then "
                    f"local {v_a}={n1} "
                    f"if ({v_a}*{v_a})%4==3 then "
                    f"local {v_t}=string.rep(string.char({rng.randint(65, 90)}),{n2}) "
                    f"{sm_var}={sid4} else {sm_var}={rng.randint(1000000, 16000000)} end"
                )
            elif kind == 3:
                junk_blocks.append(
                    f"elseif {sm_var}=={sid} then "
                    f"local {v_a}={n1} "
                    f"if ({v_a}%2*2+math.floor({v_a}/2)%2>3) then "
                    f"local {v_t}={{}} {v_t}[{n1}]={n2} "
                    f"{sm_var}={sid4} else {sm_var}={rng.randint(1000000, 16000000)} end"
                )
            elif kind == 4:
                junk_blocks.append(
                    f"elseif {sm_var}=={sid} then "
                    f"local {v_a}={n1} "
                    f"if ({v_a}*{v_a})%4==2 then "
                    f"local {v_t}='{gen_name()}' "
                    f"if {v_a}=={v_t} then "
                    f"return '{gen_name()}' end "
                    f"{sm_var}={sid4} else {sm_var}={rng.randint(1000000, 16000000)} end"
                )
            elif kind == 5:
                junk_blocks.append(
                    f"elseif {sm_var}=={sid} then "
                    f"local {v_a}={n1} "
                    f"if ({v_a}*{v_a})%4==3 then "
                    f"local {v_t}='{gen_name()}' "
                    f"if {v_a}=={v_t} then "
                    f"return '{gen_name()}' end "
                    f"{sm_var}={sid4} else {sm_var}={rng.randint(1000000, 16000000)} end"
                )
            elif kind == 6:
                junk_blocks.append(
                    f"elseif {sm_var}=={sid} then "
                    f"local {v_a}={n1} "
                    f"if math.abs({v_a})<0 then "
                    f"local {v_t}='{gen_name()}' "
                    f"{sm_var}={sid4} else {sm_var}={rng.randint(1000000, 16000000)} end"
                )
            else:
                junk_blocks.append(
                    f"elseif {sm_var}=={sid} then "
                    f"local {v_a}={n1} "
                    f"if math.abs({v_a})<0 then "
                    f"{sm_var}={sid4} else {sm_var}={rng.randint(1000000, 16000000)} end"
                )
        junk_parts = " ".join(junk_blocks)

        opq_v = gen_name()
        opq_n = rng.randint(100, 9999)

        rt1_decl = ""
        rt1_expr = "true"
        rt2_decl = ""
        rt2_expr = "true"
        if at_target == "roblox":
            enc_call = self.k_call
            rt1_v = gen_name()
            rt1_decl = (
                f"local {rt1_v}=(typeof~=nil) and (typeof(workspace)=={enc_call('Instance')}) "
                f"and (typeof(game)=={enc_call('Instance')}) and (game.ClassName=={enc_call('DataModel')}) "
            )
            rt1_expr = rt1_v

            rt2_v = gen_name()
            rt2_part_v = gen_name()
            rt2_bv_v = gen_name()
            rt2_ok_v = gen_name()
            rt2_res_v = gen_name()
            rt2_decl = (
                f"local {rt2_ok_v},{rt2_res_v}=pcall(function() "
                f"local {rt2_part_v}=Instance.new({enc_call('Folder')}) "
                f"if typeof({rt2_part_v})~={enc_call('Instance')} then return false end "
                f"local {rt2_bv_v}=Instance.new({enc_call('WeldConstraint')},{rt2_part_v}) "
                f"local {rt2_v}=typeof({rt2_bv_v})=={enc_call('Instance')} and {rt2_bv_v}.ClassName=={enc_call('WeldConstraint')} "
                f"{rt2_part_v}:Destroy() "
                f"return {rt2_v} "
                f"end) "
                f"local {rt2_v}={rt2_ok_v} and {rt2_res_v}==true "
            )
            rt2_expr = rt2_v

        if not use_vm and at_binding and "out1" in at_meta:
            at_out1_v, at_out2_v = at_binding
            m1 = rng.randint(0x10000000, 0xFFFFFFFF)
            m2 = rng.randint(0x10000000, 0xFFFFFFFF)
            rt2_expr = (
                f"({rt2_expr}) and ({at_out1_v}==bit32.bxor({hex(at_meta['out1'] ^ m1)},{hex(m1)})) "
                f"and ({at_out2_v}==bit32.bxor({hex(at_meta['out2'] ^ m2)},{hex(m2)}))"
            )

        err_enc, err_cid, s0e, s2e, s3e = self.encode("Script protection fault")
        k = self.var_k
        err_msg_v = gen_name()
        err_msg_decl = f'local {err_msg_v}={k}("{err_enc}",1,{s0e},{err_cid},{err_cid},{s2e},{s3e}) '

        key_mix_stmt = ""
        if (use_vm or native_mode) and at_binding and not hide_vm_source:
            at_out1_v, at_out2_v = at_binding
            km_i_v = gen_name()
            key_v_name = prims["key"]
            mac_b_name = prims.get("mac_bytes", "")
            mac_mix_part = (
                f"for {km_i_v}=1,#{mac_b_name} do "
                f"{mac_b_name}[{km_i_v}]=bit32.bxor({mac_b_name}[{km_i_v}],bit32.extract(({km_i_v}%2==1) and {at_out1_v} or {at_out2_v},(({km_i_v}-1)%4)*8,8)) "
                f"end "
                if mac_b_name else ""
            )
            key_mix_stmt = (
                f"for {km_i_v}=1,8 do "
                f"{key_v_name}[{km_i_v}]=bit32.bxor({key_v_name}[{km_i_v}],({km_i_v}%2==1) and {at_out1_v} or {at_out2_v}) "
                f"end "
                f"{mac_mix_part}"
            )

        res_var = gen_name()

        if use_vm:
            data_expr = self.build_vm_data_expr(bytecode, prims, at_binding=at_binding if not hide_vm_source else None, at_meta=at_meta)
            encode_fn = bytecode_to_lua if bc_format == "mltn" else bytecode_to_lua_legacy
            payload = encode_fn(bytecode, rng, gen_name, opmap, data_expr=data_expr, detect_var=detect_var, key_expr=prims.get("key"), target=at_target, fast_vm=fast_vm)
            vmres_v = gen_name()
            if hide_vm_source:
                chunk_src = f"return (function(...) {payload} end)(...)"
                env_names = [detect_var, prims["ks"], prims["xorb"], prims["blk"], prims["nb"], prims["g3"], prims["key"], prims["mac_verify"]]
                vm_loader, vm_fn_v = self.build_hidden_chunk(chunk_src, env_names=env_names)
                payload_stage = (
                    f"{vm_loader}"
                    f"local {vmres_v}={{true,{vm_fn_v}()}} "
                    f"{res_var}={vmres_v} "
                )
            else:
                payload_stage = (
                    f"local {vmres_v}={{true,(function(...) {payload} end)()}} "
                    f"{res_var}={vmres_v} "
                )
        elif native_mode:
            nv_v = gen_name()
            sv_v = gen_name()
            inv_t_v = gen_name()
            inv_f_v = gen_name()
            z0_v = gen_name()
            nat_res_tr = native_transform_source(
                source, rng, gen_name, nv_v, sv_v, inv_t_v, inv_f_v, detect_var=detect_var, z0_var=z0_v
            ) if at_target in ("luau", "roblox") else None
            if nat_res_tr is not None:
                nat_code, vault_nums, vault_strs = nat_res_tr
                m1_val = rng.randint(0x10000000, 0xFFFFFFFF)
                xor_mask = rng.randint(0x10000000, 0xFFFFFFFF)
                exp_val = m1_val ^ xor_mask
                m2_val = rng.randint(0x10000000, 0xFFFFFFFF)
                vault_seed = rng.randint(0x10000000, 0xFFFFFFFF)
                vault_blob = pack_vault_blob(vault_nums, vault_strs, m1_val, m2_val, vault_seed=vault_seed)
                vault_data_expr = self.build_vm_data_expr(
                    vault_blob, prims,
                    at_binding=at_binding if not hide_vm_source else None,
                    at_meta=at_meta,
                )
                boot_src = build_vm_bootloader_source(xor_mask, exp_val, m2_val, vault_seed=vault_seed)
                boot_bc_res = try_compile_vm(boot_src, rng=rng, target=at_target, cff_mode="legacy", fast_vm=True)
                boot_fn_v = gen_name()
                nat_res_v = gen_name()
                if boot_bc_res is not None:
                    boot_bc, boot_opmap, boot_fmt = boot_bc_res
                    boot_bc_expr = self.build_vm_data_expr(
                        boot_bc, prims,
                        at_binding=at_binding if not hide_vm_source else None,
                        at_meta=at_meta,
                    )
                    boot_encode_fn = bytecode_to_lua if boot_fmt == "mltn" else bytecode_to_lua_legacy
                    boot_payload = boot_encode_fn(
                        boot_bc, rng, gen_name, boot_opmap,
                        data_expr=boot_bc_expr, detect_var=detect_var,
                        key_expr=prims.get("key"), target=at_target, fast_vm=True, safeenv=True,
                    )
                    payload_stage = (
                        f"local {nv_v},{sv_v},{inv_t_v},{inv_f_v},{z0_v}=(function(...) {boot_payload} end)({vault_data_expr},buffer.create,buffer.writeu8,buffer.readu32,buffer.writeu32,buffer.readu16,buffer.readu8,buffer.readf64,buffer.readstring,bit32.bxor,math.floor,bit32.rshift) "
                        f"local {nat_res_v}={{true,(function(...) {nat_code} end)()}} "
                        f"{res_var}={nat_res_v} "
                    )
                else:
                    payload_stage = (
                        f"local {nat_res_v}={{true,(function(...) {source} end)()}} "
                        f"{res_var}={nat_res_v} "
                    )
            else:
                flattened = ast_flatten_source(source, rng, gen_name, detect_var=detect_var, target=at_target)
                if flattened is None:
                    flattened = source
                numbered = fold_numbers(flattened, rng)
                folded = fold_strings_pooled(numbered, self.encode, self.var_k, rng, gen_name())
                nat_res_v = gen_name()
                payload_stage = (
                    f"local {nat_res_v}={{true,(function(...) {folded} end)()}} "
                    f"{res_var}={nat_res_v} "
                )
        else:
            flattened = ast_flatten_source(source, rng, gen_name, detect_var=detect_var, target=at_target)
            if flattened is None:
                flattened = source
            numbered = fold_numbers(flattened, rng)
            folded = fold_strings(numbered, self.encode, self.var_k, rng)
            n_chunks = rng.randint(MIN_CHUNKS, MAX_CHUNKS)
            chunks = split_source(folded, n_chunks)
            payload_stage = self.build_chunk_loader(chunks, res_var)

        body = (
            f"local {res_var}={{true}} "
            f"{err_msg_decl}"
            f"{anti_tamper}"
            f"{dispatch_table}"
            f"local {sm_var}={sid1} "
            f"while {sm_var} do "
            f"if {sm_var}<{sid2} then "
            f"if {sm_var}=={sid1} then local {opq_v}={opq_n} {rt1_decl} "
            f"if ({opq_v}*{opq_v})%4~=2 and {rt1_expr} then {sm_var}={sid2} else {sm_var}={sid4} end "
            f"{junk_parts} "
            f"end "
            f"elseif {sm_var}=={sid2} then "
            f"{rt2_decl} "
            f"if not ({rt2_expr}) then {sm_var}={sid4} else "
            f"{key_mix_stmt}"
            f"{payload_stage}"
            f"{sm_var}={sid3} "
            f"end "
            f"elseif {sm_var}=={sid3} then break "
            f"elseif {sm_var}=={sid4} then "
            f"error({err_msg_v},2) "
            f"end end "
            f"return {self.var_G}({res_var},2) "
        )

        footer = build_runtime_footer(self.var_Q, self.var_G, safeenv=(native_mode and at_target in ("luau", "roblox")))

        at_label = {
            "full": f"Full ({at_version.upper()}-{at_target.capitalize()})",
            "minimal": f"Minimal ({at_version.upper()}-{at_target.capitalize()})",
            "none": "Disabled",
        }.get(anti_tamper_level, "Full")
        banner = ""

        if use_vm:
            mode = "VM (hidden source)" if hide_vm_source else "VM (no loadstring)"
            bc_label = "MLTN+MLD compressed" if bc_format == "mltn" else "plain (compression skipped, would have grown output)"
            cff_label = {
                "full": "dispatch-table",
                "legacy": "block-reorder",
                "none": "disabled",
            }.get(cff_mode, "dispatch-table")
            mode = f"{mode}, bytecode: {bc_label}, CFF: {cff_label}"
        elif native_mode:
            mode = "Hybrid VM-Vault + Adaptive Native"
        else:
            mode = "chunks+string-fold"
        mode = f"{mode}, Anti-Tamper: {at_label}, HMAC: {'disabled' if no_hmac else 'enabled'}"
        return banner + header + body + footer, mode
