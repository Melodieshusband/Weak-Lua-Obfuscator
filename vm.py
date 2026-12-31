import struct
import secrets
from vm_opcodes import make_opmap, CANONICAL_OPS, pick_op, flatten_op_values, build_rev_opmap
import mltn
import mld

_DEFAULT_OPMAP = make_opmap()

def _get_op(name, opmap=None):
    m = opmap if opmap is not None else _DEFAULT_OPMAP
    return pick_op(m, name)

def _hidden_str_lit(text, rng):
    shift = rng.randint(1, 250)
    codes = ",".join(str((b + shift) % 256) for b in text.encode("utf-8"))
    return (
        f"(function() local s={shift} local c={{{codes}}} local t={{}} "
        f"for i=1,#c do t[i]=string.char((c[i]-s)%256) end "
        f"return table.concat(t) end)()"
    )

OP_LOAD_CONST    = _DEFAULT_OPMAP['LOAD_CONST']
OP_LOAD_VAR      = _DEFAULT_OPMAP['LOAD_VAR']
OP_SET_VAR       = _DEFAULT_OPMAP['SET_VAR']
OP_LOAD_GLOBAL   = _DEFAULT_OPMAP['LOAD_GLOBAL']
OP_SET_GLOBAL    = _DEFAULT_OPMAP['SET_GLOBAL']
OP_LOAD_UPVAL    = _DEFAULT_OPMAP['LOAD_UPVAL']
OP_SET_UPVAL     = _DEFAULT_OPMAP['SET_UPVAL']
OP_GET_TABLE     = _DEFAULT_OPMAP['GET_TABLE']
OP_SET_TABLE     = _DEFAULT_OPMAP['SET_TABLE']
OP_NEW_TABLE     = _DEFAULT_OPMAP['NEW_TABLE']
OP_SET_LIST      = _DEFAULT_OPMAP['SET_LIST']
OP_SET_LIST_MULTI = _DEFAULT_OPMAP['SET_LIST_MULTI']
OP_GET_FIELD     = _DEFAULT_OPMAP['GET_FIELD']
OP_SET_FIELD     = _DEFAULT_OPMAP['SET_FIELD']
OP_ADD           = _DEFAULT_OPMAP['ADD']
OP_SUB           = _DEFAULT_OPMAP['SUB']
OP_MUL           = _DEFAULT_OPMAP['MUL']
OP_DIV           = _DEFAULT_OPMAP['DIV']
OP_MOD           = _DEFAULT_OPMAP['MOD']
OP_POW           = _DEFAULT_OPMAP['POW']
OP_CONCAT        = _DEFAULT_OPMAP['CONCAT']
OP_UNM           = _DEFAULT_OPMAP['UNM']
OP_LEN           = _DEFAULT_OPMAP['LEN']
OP_NOT           = _DEFAULT_OPMAP['NOT']
OP_AND           = _DEFAULT_OPMAP['AND']
OP_OR            = _DEFAULT_OPMAP['OR']
OP_IDIV          = _DEFAULT_OPMAP['IDIV']
OP_BAND          = _DEFAULT_OPMAP['BAND']
OP_BOR           = _DEFAULT_OPMAP['BOR']
OP_BXOR          = _DEFAULT_OPMAP['BXOR']
OP_BNOT          = _DEFAULT_OPMAP['BNOT']
OP_SHL           = _DEFAULT_OPMAP['SHL']
OP_SHR           = _DEFAULT_OPMAP['SHR']
OP_EQ            = _DEFAULT_OPMAP['EQ']
OP_NE            = _DEFAULT_OPMAP['NE']
OP_LT            = _DEFAULT_OPMAP['LT']
OP_LE            = _DEFAULT_OPMAP['LE']
OP_GT            = _DEFAULT_OPMAP['GT']
OP_GE            = _DEFAULT_OPMAP['GE']
OP_JUMP          = _DEFAULT_OPMAP['JUMP']
OP_JUMP_FALSE    = _DEFAULT_OPMAP['JUMP_FALSE']
OP_JUMP_TRUE     = _DEFAULT_OPMAP['JUMP_TRUE']
OP_JUMP_FALSE_NK = _DEFAULT_OPMAP['JUMP_FALSE_NK']
OP_JUMP_TRUE_NK  = _DEFAULT_OPMAP['JUMP_TRUE_NK']
OP_JUMP_REG      = _DEFAULT_OPMAP['JUMP_REG']
OP_CALL          = _DEFAULT_OPMAP['CALL']
OP_CALL_METHOD   = _DEFAULT_OPMAP['CALL_METHOD']
OP_RETURN        = _DEFAULT_OPMAP['RETURN']
OP_RETURN_NONE   = _DEFAULT_OPMAP['RETURN_NONE']
OP_VARARG        = _DEFAULT_OPMAP['VARARG']
OP_TAIL_CALL_1   = _DEFAULT_OPMAP['TAIL_CALL_1']
OP_CLOSURE       = _DEFAULT_OPMAP['CLOSURE']
OP_CLOSE_UPVAL   = _DEFAULT_OPMAP['CLOSE_UPVAL']
OP_FOR_PREP      = _DEFAULT_OPMAP['FOR_PREP']
OP_FOR_LOOP      = _DEFAULT_OPMAP['FOR_LOOP']
OP_FOR_LOOP_1    = _DEFAULT_OPMAP['FOR_LOOP_1']
OP_TFOR_CALL     = _DEFAULT_OPMAP['TFOR_CALL']
OP_TFOR_LOOP     = _DEFAULT_OPMAP['TFOR_LOOP']
OP_TFOR_CALL_LOOP = _DEFAULT_OPMAP['TFOR_CALL_LOOP']
OP_POP           = _DEFAULT_OPMAP['POP']
OP_DUP           = _DEFAULT_OPMAP['DUP']
OP_MOVE          = _DEFAULT_OPMAP['MOVE']
OP_ADD_K         = _DEFAULT_OPMAP['ADD_K']
OP_SUB_K         = _DEFAULT_OPMAP['SUB_K']
OP_MUL_K         = _DEFAULT_OPMAP['MUL_K']
OP_DIV_K         = _DEFAULT_OPMAP['DIV_K']
OP_MOD_K         = _DEFAULT_OPMAP['MOD_K']
OP_EQ_K          = _DEFAULT_OPMAP['EQ_K']
OP_NE_K          = _DEFAULT_OPMAP['NE_K']
OP_LT_K          = _DEFAULT_OPMAP['LT_K']
OP_LE_K          = _DEFAULT_OPMAP['LE_K']
OP_GT_K          = _DEFAULT_OPMAP['GT_K']
OP_GE_K          = _DEFAULT_OPMAP['GE_K']
OP_JFALSE_EQ_K   = _DEFAULT_OPMAP['JFALSE_EQ_K']
OP_JFALSE_NE_K   = _DEFAULT_OPMAP['JFALSE_NE_K']
OP_JFALSE_LT_K   = _DEFAULT_OPMAP['JFALSE_LT_K']
OP_JFALSE_LE_K   = _DEFAULT_OPMAP['JFALSE_LE_K']
OP_JFALSE_GT_K   = _DEFAULT_OPMAP['JFALSE_GT_K']
OP_JFALSE_GE_K   = _DEFAULT_OPMAP['JFALSE_GE_K']
OP_MUL_ADD       = _DEFAULT_OPMAP['MUL_ADD']
OP_ADD_MOD_K     = _DEFAULT_OPMAP['ADD_MOD_K']
OP_MUL_MOD_K     = _DEFAULT_OPMAP['MUL_MOD_K']
OP_MUL_ADD_K     = _DEFAULT_OPMAP['MUL_ADD_K']
OP_ADD_K_MUL     = _DEFAULT_OPMAP['ADD_K_MUL']
OP_MUL_K_ADD     = _DEFAULT_OPMAP['MUL_K_ADD']
OP_MOD_K_RET     = _DEFAULT_OPMAP['MOD_K_RET']
OP_CALL_1_R      = _DEFAULT_OPMAP['CALL_1_R']
OP_CALL_2_R      = _DEFAULT_OPMAP['CALL_2_R']
OP_CALL_3_R      = _DEFAULT_OPMAP['CALL_3_R']
OP_MOD_U         = _DEFAULT_OPMAP['MOD_U']
OP_ADD_MOD_U     = _DEFAULT_OPMAP['ADD_MOD_U']
OP_MUL_MOD_U     = _DEFAULT_OPMAP['MUL_MOD_U']
OP_JFALSE_GT_U   = _DEFAULT_OPMAP['JFALSE_GT_U']
OP_JFALSE_LT_U   = _DEFAULT_OPMAP['JFALSE_LT_U']
OP_JFALSE_EQ_U   = _DEFAULT_OPMAP['JFALSE_EQ_U']
OP_OR_K          = _DEFAULT_OPMAP['OR_K']

TYPE_NIL    = mltn.TYPE_NIL
TYPE_BOOL   = mltn.TYPE_BOOL
TYPE_NUMBER = mltn.TYPE_NUMBER
TYPE_STRING = mltn.TYPE_STRING
TYPE_FUNC   = mltn.TYPE_FUNC

def encode_const(val):
    return mltn.encode_const_plain(val)

class Instruction:
    __slots__ = ('op', 'a', 'b', 'c')

    def __init__(self, op, a=None, b=None, c=None):
        if isinstance(op, (list, tuple)):
            op = secrets.choice(op)
        self.op = op
        self.a = a
        self.b = b
        self.c = c

    def to_bytes(self, encoded_op=None):
        real_op = encoded_op if encoded_op is not None else self.op
        b = bytes([real_op & 0xFF])
        b += mltn.encode_instruction_fields(self.a, self.b, self.c)
        return b

def roll_lcg_step(state):
    return mltn.roll_lcg_step(state)

def encode_opcode_chain(op_list, proto_seed, marker=None):
    return mltn.encode_opcode_chain(op_list, proto_seed, marker)

REPEAT_MARKER = None
DICT_MARKER = None
FIELD_DICT_MARKER = None

def encode_stream_with_state(values, state, prev):
    out = []
    for v in values:
        state, mask = mltn.next_byte_mask(state, prev)
        enc = (v ^ mask) & 0xFF
        out.append(enc)
        prev = v & 0xFF
    return out, state, prev

UPVAL_FROM_LOCAL = 0
UPVAL_FROM_UPVAL = 1

class FuncProto:
    def __init__(self):
        self.consts = []
        self.const_map = {}
        self.instructions = []
        self.protos = []
        self.params = 0
        self.is_vararg = False
        self.upvals = []

    def add_const(self, val):
        if isinstance(val, bool):
            key = ('bool', val)
        else:
            key = (type(val).__name__, val)
        if key in self.const_map:
            return self.const_map[key]
        idx = len(self.consts)
        self.consts.append(val)
        self.const_map[key] = idx
        return idx

    def emit(self, op, a=None, b=None, c=None):
        self.instructions.append(Instruction(op, a, b, c))
        return len(self.instructions) - 1

    def _ensure_melodie_trap(self, opmap):
        if getattr(self, '_melodie_trap_idx', None) is not None:
            return self._melodie_trap_idx
        if 'LOAD_GLOBAL' not in opmap or 'CALL' not in opmap or 'JUMP' not in opmap:
            self._melodie_trap_idx = None
            return None
        print_const = self.add_const("print")
        decoy_const = self.add_const(mltn.MELODIE_DECOY)
        for d in [
            "MelodieCore_AdminKey_89327498234789",
            "Meloten_RootBypass_BearerToken_v2",
            "flag{melodie_loves_meloten_and_hates_skids}",
            "MelodieSecurity_LicenseOverride_991283",
            "https://api.melodie.network/v1/auth/master-key",
            "MelodieKernel_SuperUser_Token_771829",
        ]:
            self.add_const(d)
        r_fn = 250
        r_arg = 251
        trap_idx = len(self.instructions)
        self.instructions.append(Instruction(opmap['LOAD_GLOBAL'], r_fn, print_const))
        self.instructions.append(Instruction(opmap['LOAD_CONST'], r_arg, decoy_const))
        self.instructions.append(Instruction(opmap['CALL'], r_fn, 1, 0))
        self.instructions.append(Instruction(opmap['JUMP'], trap_idx))
        self._melodie_trap_idx = trap_idx
        return trap_idx

    def patch(self, idx, a=None, b=None):
        ins = self.instructions[idx]
        if a is not None:
            ins.a = a
        if b is not None:
            ins.b = b

    def pc(self):
        return len(self.instructions)

    def add_upval(self, kind, index):
        for i, (k, idx) in enumerate(self.upvals):
            if k == kind and idx == index:
                return i
        self.upvals.append((kind, index))
        return len(self.upvals) - 1

    def collect_strings(self, acc):
        for c in self.consts:
            if isinstance(c, str):
                acc.append(c)
        for p in self.protos:
            p.collect_strings(acc)

    def serialize(self, string_index_map=None, opmap=None):
        trap_idx = self._ensure_melodie_trap(opmap) if opmap is not None else None
        data = bytes([int(self.is_vararg), self.params])
        data += mltn.write_uvarint(len(self.upvals))
        for kind, idx in self.upvals:
            data += bytes([kind])
            data += mltn.write_uvarint(idx)
        data += mltn.write_enc_uvarint(len(self.protos))
        for p in self.protos:
            s = p.serialize(string_index_map=string_index_map, opmap=opmap)
            data += mltn.write_enc_uvarint(len(s))
            data += s
        const_seed = mltn.gen_seed()
        const_block = mltn.encode_const_block(self.consts, const_seed, string_index_map=string_index_map)
        data += mltn.write_enc_uvarint(len(self.consts))
        data += bytes([const_seed])
        data += mltn.write_uvarint(len(const_block))
        data += const_block
        data += mltn.write_enc_uvarint(len(self.instructions))
        data += mltn.write_uvarint((trap_idx if trap_idx is not None else 0xFFFFFFFF) & 0xFFFFFFFF)
        proto_seed = mltn.gen_seed()
        data += bytes([proto_seed])

        op_values = [ins.op for ins in self.instructions]
        field_dict_marker = (
            FIELD_DICT_MARKER if FIELD_DICT_MARKER is not None
            else mld.pick_field_dict_marker(op_values)
        )
        new_op_stream, field_bytes, field_dict_body = mld.encode_instructions_with_field_dict(
            self.instructions, op_values, field_dict_marker
        )
        data += bytes([field_dict_marker])

        marker, dict_marker = (
            (REPEAT_MARKER, DICT_MARKER)
            if REPEAT_MARKER is not None and DICT_MARKER is not None
            else mltn.pick_two_markers(op_values + [field_dict_marker])
        )
        data += bytes([marker, dict_marker])

        rle_stream = mltn.rle_encode_ops(new_op_stream, marker, dict_marker)
        atoms = mltn._split_atoms(rle_stream, marker)
        dictionary = mltn.build_dictionary(atoms)
        dict_encoded = mltn.dict_encode_atoms(atoms, dictionary, dict_marker)
        dict_body = mltn.serialize_dictionary(dictionary, marker)

        state = proto_seed & 0xFF
        prev = proto_seed & 0xFF
        enc_ops, state, prev = encode_stream_with_state(dict_encoded, state, prev)
        enc_dict, state, prev = encode_stream_with_state(list(dict_body), state, prev)
        enc_fdict, state, prev = encode_stream_with_state(list(field_dict_body), state, prev)
        enc_fields, state, prev = encode_stream_with_state(list(field_bytes), state, prev)

        data += mltn.write_uvarint(len(enc_ops))
        data += bytes(enc_ops)
        data += mltn.write_uvarint(len(enc_dict))
        data += bytes(enc_dict)
        data += mltn.write_uvarint(len(enc_fdict))
        data += bytes(enc_fdict)
        data += mltn.write_uvarint(len(enc_fields))
        data += bytes(enc_fields)
        return data

    def serialize_mltn_only(self, string_index_map=None):
        data = bytes([int(self.is_vararg), self.params])
        data += mltn.write_uvarint(len(self.upvals))
        for kind, idx in self.upvals:
            data += bytes([kind])
            data += mltn.write_uvarint(idx)
        data += mltn.write_enc_uvarint(len(self.protos))
        for p in self.protos:
            s = p.serialize_mltn_only(string_index_map=string_index_map)
            data += mltn.write_enc_uvarint(len(s))
            data += s
        const_seed = mltn.gen_seed()
        const_block = mltn.encode_const_block(self.consts, const_seed, string_index_map=string_index_map)
        data += mltn.write_enc_uvarint(len(self.consts))
        data += bytes([const_seed])
        data += mltn.write_uvarint(len(const_block))
        data += const_block
        data += mltn.write_enc_uvarint(len(self.instructions))
        proto_seed = mltn.gen_seed()
        data += bytes([proto_seed])

        op_list = [ins.op for ins in self.instructions]
        marker, dict_marker = (
            (REPEAT_MARKER, DICT_MARKER)
            if REPEAT_MARKER is not None and DICT_MARKER is not None
            else mltn.pick_two_markers(op_list)
        )
        data += bytes([marker, dict_marker])

        rle_stream = mltn.rle_encode_ops(op_list, marker, dict_marker)
        atoms = mltn._split_atoms(rle_stream, marker)
        dictionary = mltn.build_dictionary(atoms)
        dict_encoded = mltn.dict_encode_atoms(atoms, dictionary, dict_marker)
        dict_body = mltn.serialize_dictionary(dictionary, marker)

        state = proto_seed & 0xFF
        prev = proto_seed & 0xFF
        enc_ops, state, prev = encode_stream_with_state(dict_encoded, state, prev)
        enc_dict, state, prev = encode_stream_with_state(list(dict_body), state, prev)

        data += mltn.write_uvarint(len(enc_ops))
        data += bytes(enc_ops)
        data += mltn.write_uvarint(len(enc_dict))
        data += bytes(enc_dict)

        for ins in self.instructions:
            data += mltn.encode_instruction_fields(ins.a, ins.b, ins.c)
        return data

    def serialize_legacy(self):
        def legacy_encode_const(val):
            if val is None:
                return bytes([0])
            if isinstance(val, bool):
                return bytes([1, 1 if val else 0])
            if isinstance(val, int) and -128 <= val <= 127:
                return bytes([5, val & 0xFF])
            if isinstance(val, int):
                return bytes([8]) + mltn.write_uvarint(mltn.zigzag_encode(val))
            if isinstance(val, (int, float)):
                return bytes([2]) + struct.pack('<d', float(val))
            if isinstance(val, str):
                enc = val.encode('utf-8')
                return bytes([3]) + struct.pack('<H', len(enc)) + enc
            return bytes([0])

        def legacy_instruction_bytes(op, a, b, c):
            out = bytes([op & 0xFF])
            for v in (a, b, c):
                if v is not None:
                    out += struct.pack('<H', v & 0xFFFF)
            return out

        data = bytes([int(self.is_vararg), self.params])
        data += struct.pack('<H', len(self.upvals))
        for kind, idx in self.upvals:
            data += bytes([kind]) + struct.pack('<H', idx)
        data += struct.pack('<H', len(self.protos))
        for p in self.protos:
            s = p.serialize_legacy()
            data += struct.pack('<I', len(s)) + s
        data += struct.pack('<H', len(self.consts))
        for c in self.consts:
            data += legacy_encode_const(c)
        data += struct.pack('<H', len(self.instructions))
        proto_seed = mltn.gen_seed()
        data += bytes([proto_seed])
        encoded_ops = mltn.encode_opcode_chain(
            [ins.op for ins in self.instructions], proto_seed
        )
        for ins, enc_op in zip(self.instructions, encoded_ops):
            data += legacy_instruction_bytes(enc_op, ins.a, ins.b, ins.c)
        return data

class Scope:
    def __init__(self, parent=None, func_boundary=False):
        self.parent = parent
        self.locals = {}
        if parent and not func_boundary:
            self.reg_counter = parent.reg_counter
            self.labels = parent.labels
            self.gotos = parent.gotos
        else:
            self.reg_counter = [1]
            self.labels = {}
            self.gotos = []
        self.func_boundary = func_boundary

    def alloc(self, name):
        reg = self.reg_counter[0]
        self.reg_counter[0] += 1
        self.locals[name] = reg
        return reg

    def free_to(self, reg):
        self.reg_counter[0] = reg

    def resolve_local(self, name):
        s = self
        while s is not None:
            if name in s.locals:
                return s.locals[name]
            if s.func_boundary:
                return None
            s = s.parent
        return None

class Compiler:
    def __init__(self, parent=None):
        self.proto = FuncProto()
        self.scope = Scope(func_boundary=True)
        self.parent = parent
        self.break_patches = []
        self.continue_patches = []
        self.captured_regs = set()

    def child(self):
        c = Compiler(parent=self)
        return c

    def push_scope(self):
        self.scope = Scope(self.scope)
        return self.scope.reg_counter[0]

    def pop_scope(self, saved_reg):
        self.scope = self.scope.parent
        self.scope.reg_counter[0] = saved_reg

    def emit_close_upvals(self, from_reg, remove=True):
        regs = sorted(r for r in self.captured_regs if r >= from_reg)
        for r in regs:
            self.emit(OP_CLOSE_UPVAL, r)
        if remove:
            self.captured_regs -= set(regs)

    def resolve(self, name):
        local_reg = self.scope.resolve_local(name)
        if local_reg is not None:
            return ('local', local_reg)
        if self.parent is None:
            return None
        pr = self.parent.resolve(name)
        if pr is None:
            return None
        if pr[0] == 'local':
            idx = self.proto.add_upval(UPVAL_FROM_LOCAL, pr[1])
            self.parent.captured_regs.add(pr[1])
            return ('upval', idx)
        if pr[0] == 'upval':
            idx = self.proto.add_upval(UPVAL_FROM_UPVAL, pr[1])
            return ('upval', idx)
        return None

    def alloc(self, name='_'):
        return self.scope.alloc(name)

    def free_to(self, reg):
        self.scope.free_to(reg)

    def K(self, val):
        return self.proto.add_const(val)

    def emit(self, *args, **kwargs):
        return self.proto.emit(*args, **kwargs)

    def patch(self, *args, **kwargs):
        return self.proto.patch(*args, **kwargs)

    def pc(self):
        return self.proto.pc()

    def compile_expr_to(self, node, dst):
        self._expr(node, dst)

    def _expr(self, node, dst):
        t = node['type']

        if t == 'number':
            self.emit(OP_LOAD_CONST, dst, self.K(node['value']))
        elif t == 'string':
            self.emit(OP_LOAD_CONST, dst, self.K(node['value']))
        elif t == 'bool':
            self.emit(OP_LOAD_CONST, dst, self.K(node['value']))
        elif t == 'nil':
            self.emit(OP_LOAD_CONST, dst, self.K(None))
        elif t == 'if_expr':
            cond_r = self.scope.reg_counter[0]
            self.scope.reg_counter[0] = cond_r + 1
            self._expr(node['cond'], cond_r)
            jf = self.emit(OP_JUMP_FALSE, cond_r, 0)
            self.scope.reg_counter[0] = cond_r
            self._expr(node['then'], dst)
            end_jumps = [self.emit(OP_JUMP, 0)]
            self.patch(jf, b=self.pc())
            for ec, ee in node.get('elseif', []):
                cr = self.scope.reg_counter[0]
                self.scope.reg_counter[0] = cr + 1
                self._expr(ec, cr)
                jf2 = self.emit(OP_JUMP_FALSE, cr, 0)
                self.scope.reg_counter[0] = cr
                self._expr(ee, dst)
                end_jumps.append(self.emit(OP_JUMP, 0))
                self.patch(jf2, b=self.pc())
            self._expr(node['else'], dst)
            end_pc = self.pc()
            for j in end_jumps:
                self.patch(j, a=end_pc)
        elif t == 'vararg':
            self.emit(OP_VARARG, dst, 1)
        elif t == 'var':
            r = self.resolve(node['name'])
            if r is None:
                self.emit(OP_LOAD_GLOBAL, dst, self.K(node['name']))
            elif r[0] == 'local':
                if r[1] != dst:
                    self.emit(OP_MOVE, dst, r[1])
            elif r[0] == 'upval':
                self.emit(OP_LOAD_UPVAL, dst, r[1])
        elif t == 'index':
            tmp = self.scope.reg_counter[0]
            k_ok, k_val = self._try_const_val(node['key'])
            if k_ok:
                obj_r = self._try_local_reg(node['obj'])
                if obj_r is None:
                    obj_r = tmp
                    self.scope.reg_counter[0] += 1
                    self._expr(node['obj'], obj_r)
                self.emit(OP_GET_FIELD, dst, obj_r, self.K(k_val))
                self.scope.reg_counter[0] = tmp
                return
            obj_r = None if self._may_call(node['key']) else self._try_local_reg(node['obj'])
            if obj_r is None:
                obj_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._expr(node['obj'], obj_r)
            key_r = self._try_local_reg(node['key'])
            if key_r is None:
                key_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._expr(node['key'], key_r)
            self.emit(OP_GET_TABLE, dst, obj_r, key_r)
            self.scope.reg_counter[0] = tmp
        elif t == 'field':
            tmp = self.scope.reg_counter[0]
            obj_r = self._try_local_reg(node['obj'])
            if obj_r is None:
                obj_r = tmp
                self.scope.reg_counter[0] += 1
                self._expr(node['obj'], obj_r)
            self.emit(OP_GET_FIELD, dst, obj_r, self.K(node['name']))
            self.scope.reg_counter[0] = tmp
        elif t == 'method_call':
            self._method_call(node, dst)
        elif t == 'call':
            self._call(node, dst, 1)
        elif t == 'binop':
            self._binop(node, dst)
        elif t == 'unop':
            self._unop(node, dst)
        elif t == 'table_constructor':
            self._table_ctor(node, dst)
        elif t == 'function':
            self._function_expr(node, dst)
        elif t == 'multi':
            self._expr(node['exprs'][0], dst)
        elif t == 'paren':
            inner = node['inner']
            if inner['type'] == 'call':
                self._call(inner, dst, 1)
            elif inner['type'] == 'method_call':
                self._method_call(inner, dst)
            elif inner['type'] == 'vararg':
                self.emit(OP_VARARG, dst, 1)
            else:
                self._expr(inner, dst)
        else:
            raise SyntaxError(f"Unknown expression node type: {t}")

    def _may_call(self, node):
        if not isinstance(node, dict):
            return False
        t = node.get('type')
        if t in ('call', 'method_call'):
            return True
        for k, v in node.items():
            if k == 'type':
                continue
            if isinstance(v, dict) and self._may_call(v):
                return True
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, dict) and self._may_call(item):
                        return True
        return False

    def _try_local_reg(self, node):
        if node.get('type') == 'var':
            r = self.resolve(node['name'])
            if r is not None and r[0] == 'local':
                return r[1]
        return None

    def _try_const_val(self, node):
        t = node.get('type')
        if t in ('number', 'string'):
            return True, node['value']
        return False, None

    def _binop(self, node, dst):
        op = node['op']
        if op in ('and', 'or'):
            tmp = self.scope.reg_counter[0]
            self.scope.reg_counter[0] += 2
            left_r = tmp
            right_r = tmp + 1
            self._expr(node['left'], left_r)
            if op == 'and':
                jf = self.emit(OP_JUMP_FALSE_NK, left_r, 0)
                self._expr(node['right'], right_r)
                self.emit(OP_MOVE, dst, right_r)
                end = self.emit(OP_JUMP, 0)
                self.patch(jf, b=self.pc())
                self.emit(OP_MOVE, dst, left_r)
                self.patch(end, a=self.pc())
            else:
                jt = self.emit(OP_JUMP_TRUE_NK, left_r, 0)
                self._expr(node['right'], right_r)
                self.emit(OP_MOVE, dst, right_r)
                end = self.emit(OP_JUMP, 0)
                self.patch(jt, b=self.pc())
                self.emit(OP_MOVE, dst, left_r)
                self.patch(end, a=self.pc())
            self.scope.reg_counter[0] = tmp
            return

        const_op_map = {
            '+': OP_ADD_K, '-': OP_SUB_K, '*': OP_MUL_K, '/': OP_DIV_K, '%': OP_MOD_K,
            '==': OP_EQ_K, '~=': OP_NE_K, '<': OP_LT_K, '<=': OP_LE_K, '>': OP_GT_K, '>=': OP_GE_K,
        }
        tmp = self.scope.reg_counter[0]
        r_ok, r_val = self._try_const_val(node['right'])
        if r_ok and op in const_op_map:
            lr = self._try_local_reg(node['left'])
            if lr is None:
                lr = tmp
                self.scope.reg_counter[0] = tmp + 1
                self._expr(node['left'], lr)
            self.emit(const_op_map[op], dst, lr, self.K(r_val))
            self.scope.reg_counter[0] = tmp
            return

        l_ok, l_val = self._try_const_val(node['left'])
        if l_ok and op in ('+', '*', '==', '~='):
            rr = self._try_local_reg(node['right'])
            if rr is None:
                rr = tmp
                self.scope.reg_counter[0] = tmp + 1
                self._expr(node['right'], rr)
            self.emit(const_op_map[op], dst, rr, self.K(l_val))
            self.scope.reg_counter[0] = tmp
            return

        lr = None if self._may_call(node['right']) else self._try_local_reg(node['left'])
        if lr is None:
            lr = self.scope.reg_counter[0]
            self.scope.reg_counter[0] = lr + 1
            self._expr(node['left'], lr)

        rr = self._try_local_reg(node['right'])
        if rr is None:
            rr = self.scope.reg_counter[0]
            self.scope.reg_counter[0] = rr + 1
            self._expr(node['right'], rr)

        op_map = {
            '+': OP_ADD, '-': OP_SUB, '*': OP_MUL, '/': OP_DIV,
            '//': OP_IDIV,
            '%': OP_MOD, '^': OP_POW, '..': OP_CONCAT,
            '==': OP_EQ, '~=': OP_NE,
            '<': OP_LT, '<=': OP_LE, '>': OP_GT, '>=': OP_GE,
            '&': OP_BAND, '|': OP_BOR, '~': OP_BXOR,
            '<<': OP_SHL, '>>': OP_SHR,
        }
        self.emit(op_map[op], dst, lr, rr)
        self.scope.reg_counter[0] = tmp

    def _binop_regs(self, op, dst, left_r, right_r):
        op_map = {
            '+': OP_ADD, '-': OP_SUB, '*': OP_MUL, '/': OP_DIV,
            '//': OP_IDIV, '%': OP_MOD, '^': OP_POW, '..': OP_CONCAT,
            '&': OP_BAND, '|': OP_BOR, '~': OP_BXOR,
            '<<': OP_SHL, '>>': OP_SHR,
        }
        self.emit(op_map[op], dst, left_r, right_r)

    def _unop(self, node, dst):
        tmp = self.scope.reg_counter[0]
        op_r = self._try_local_reg(node['operand'])
        if op_r is None:
            op_r = tmp
            self.scope.reg_counter[0] += 1
            self._expr(node['operand'], op_r)
        op_map = {'-': OP_UNM, 'not': OP_NOT, '#': OP_LEN, '~': OP_BNOT}
        self.emit(op_map[node['op']], dst, op_r)
        self.scope.reg_counter[0] = tmp

    def _call(self, node, dst, nresults):
        base = self.scope.reg_counter[0]
        self.scope.reg_counter[0] += 1
        fn_r = base

        fn = node['fn']
        self._expr(fn, fn_r)

        args = node['args']
        argc = len(args)
        for i, a in enumerate(args):
            ar = base + 1 + i
            self.scope.reg_counter[0] = ar + 1
            if i == argc - 1 and a.get('type') in ('call', 'method_call', 'vararg'):
                self._call_multiret(a, ar)
                argc = -1
            else:
                self._expr(a, ar)

        self.emit(OP_CALL, fn_r, argc if argc >= 0 else 255, nresults)
        if dst != fn_r:
            self.emit(OP_MOVE, dst, fn_r)
        self.scope.reg_counter[0] = base

    def _call_multiret(self, node, base_r):
        if node['type'] == 'call':
            self.scope.reg_counter[0] = base_r + 1
            fn = node['fn']
            self._expr(fn, base_r)
            args = node['args']
            argc = len(args)
            for i, a in enumerate(args):
                ar = base_r + 1 + i
                self.scope.reg_counter[0] = ar + 1
                if i == argc - 1 and a.get('type') in ('call', 'method_call', 'vararg'):
                    self._call_multiret(a, ar)
                    argc = -1
                else:
                    self._expr(a, ar)
            self.emit(OP_CALL, base_r, argc if argc >= 0 else 255, 255)
        elif node['type'] == 'method_call':
            self._method_call_multiret(node, base_r)
        elif node['type'] == 'vararg':
            self.emit(OP_VARARG, base_r, 255)

    def _method_call(self, node, dst):
        base = self.scope.reg_counter[0]
        self.scope.reg_counter[0] += 1
        obj_r = base
        self._expr(node['obj'], obj_r)
        args = node['args']
        argc = len(args)
        for i, a in enumerate(args):
            ar = base + 1 + i
            self.scope.reg_counter[0] = ar + 1
            if i == argc - 1 and a.get('type') in ('call', 'method_call', 'vararg'):
                self._call_multiret(a, ar)
                argc = -1
            else:
                self._expr(a, ar)
        self.emit(OP_CALL_METHOD, obj_r, self.K(node['method']), argc if argc >= 0 else 255)
        if dst != obj_r:
            self.emit(OP_MOVE, dst, obj_r)
        self.scope.reg_counter[0] = base

    def _method_call_multiret(self, node, base_r):
        self.scope.reg_counter[0] = base_r + 1
        self._expr(node['obj'], base_r)
        args = node['args']
        argc = len(args)
        for i, a in enumerate(args):
            ar = base_r + 1 + i
            self.scope.reg_counter[0] = ar + 1
            if i == argc - 1 and a.get('type') in ('call', 'method_call', 'vararg'):
                self._call_multiret(a, ar)
                argc = -1
            else:
                self._expr(a, ar)
        self.emit(OP_CALL_METHOD, base_r, self.K(node['method']), (argc if argc >= 0 else 255) | 0x100)

    def _table_ctor(self, node, dst):
        self.emit(OP_NEW_TABLE, dst)
        array_idx = 1
        fields = node['fields']
        for fi, entry in enumerate(fields):
            tmp = self.scope.reg_counter[0]
            self.scope.reg_counter[0] += 2
            if entry['type'] == 'array_field':
                val_r = tmp
                is_last = (fi == len(fields) - 1)
                if is_last and entry['value'].get('type') in ('call', 'method_call', 'vararg'):
                    self._call_multiret(entry['value'], val_r)
                    self.emit(OP_SET_LIST_MULTI, dst, val_r, self.K(float(array_idx)))
                else:
                    self._expr(entry['value'], val_r)
                    ki = self.K(float(array_idx))
                    self.emit(OP_SET_LIST, dst, ki, val_r)
                    array_idx += 1
            elif entry['type'] == 'string_field':
                val_r = tmp
                self._expr(entry['value'], val_r)
                self.emit(OP_SET_FIELD, dst, self.K(entry['key']), val_r)
            elif entry['type'] == 'expr_field':
                key_r = tmp
                val_r = tmp + 1
                self._expr(entry['key'], key_r)
                self._expr(entry['value'], val_r)
                self.emit(OP_SET_TABLE, dst, key_r, val_r)
            self.scope.reg_counter[0] = tmp

    def _function_expr(self, node, dst):
        child = self.child()
        child.proto.params = len(node['params'])
        child.proto.is_vararg = node.get('is_vararg', False)
        for p in node['params']:
            child.scope.alloc(p)
        child._stmts(node['body'])
        child._resolve_gotos()
        if not child.proto.instructions or (child.proto.instructions[-1].op not in OP_RETURN and child.proto.instructions[-1].op not in OP_RETURN_NONE):
            child.emit(OP_RETURN_NONE, 0)
        idx = len(self.proto.protos)
        self.proto.protos.append(child.proto)
        self.emit(OP_CLOSURE, dst, idx)

    def _stmts(self, stmts):
        for s in stmts:
            self._stmt(s)

    def _stmt(self, node):
        t = node['type']

        if t == 'local':
            names = node['names']
            exprs = node.get('values', [])
            regs = []
            for i, name in enumerate(names):
                reg = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                regs.append(reg)
            nexprs = len(exprs)
            stretched = False
            for i, e in enumerate(exprs):
                reg = regs[i] if i < len(regs) else self.scope.reg_counter[0]
                if i == nexprs - 1 and e.get('type') in ('call', 'method_call', 'vararg'):
                    if i < len(names) - 1:
                        need = len(names) - i
                        tmp = self.scope.reg_counter[0]
                        self.scope.reg_counter[0] = tmp + need
                        self._call_multiret(e, tmp)
                        for k in range(need):
                            self.emit(OP_MOVE, regs[i + k], tmp + k)
                        self.scope.reg_counter[0] = tmp
                        stretched = True
                    else:
                        self._expr(e, reg)
                else:
                    if i < len(regs):
                        self._expr(e, reg)
                    else:
                        tmp = self.scope.reg_counter[0]
                        self.scope.reg_counter[0] = tmp + 1
                        self._expr(e, tmp)
                        self.scope.reg_counter[0] = tmp
            if not stretched:
                for i in range(nexprs, len(names)):
                    self.emit(OP_LOAD_CONST, regs[i], self.K(None))
            for i, name in enumerate(names):
                self.scope.locals[name] = regs[i]

        elif t == 'compound_assign':
            tgt = node['target']
            op = node['op']
            tt = tgt['type']
            tmp_base = self.scope.reg_counter[0]

            if tt == 'var':
                r = self.resolve(tgt['name'])
                cur_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                if r is None:
                    self.emit(OP_LOAD_GLOBAL, cur_r, self.K(tgt['name']))
                elif r[0] == 'local':
                    self.emit(OP_MOVE, cur_r, r[1])
                elif r[0] == 'upval':
                    self.emit(OP_LOAD_UPVAL, cur_r, r[1])

                rhs_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._expr(node['value'], rhs_r)

                res_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._binop_regs(op, res_r, cur_r, rhs_r)

                if r is None:
                    self.emit(OP_SET_GLOBAL, self.K(tgt['name']), res_r)
                elif r[0] == 'local':
                    self.emit(OP_MOVE, r[1], res_r)
                elif r[0] == 'upval':
                    self.emit(OP_SET_UPVAL, r[1], res_r)

            elif tt == 'index':
                obj_r = self.scope.reg_counter[0]
                key_r = obj_r + 1
                self.scope.reg_counter[0] += 2
                self._expr(tgt['obj'], obj_r)
                self._expr(tgt['key'], key_r)

                cur_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self.emit(OP_GET_TABLE, cur_r, obj_r, key_r)

                rhs_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._expr(node['value'], rhs_r)

                res_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._binop_regs(op, res_r, cur_r, rhs_r)

                self.emit(OP_SET_TABLE, obj_r, key_r, res_r)

            elif tt == 'field':
                obj_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._expr(tgt['obj'], obj_r)

                cur_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self.emit(OP_GET_FIELD, cur_r, obj_r, self.K(tgt['name']))

                rhs_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._expr(node['value'], rhs_r)

                res_r = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._binop_regs(op, res_r, cur_r, rhs_r)

                self.emit(OP_SET_FIELD, obj_r, self.K(tgt['name']), res_r)

            self.scope.reg_counter[0] = tmp_base

        elif t == 'assign':
            targets = node['targets']
            values = node['values']
            if len(targets) == 1 and len(values) == 1 and targets[0]['type'] == 'var':
                r = self.resolve(targets[0]['name'])
                v0 = values[0]
                vt = v0.get('type')
                if r is not None and r[0] == 'local' and vt not in ('table_constructor', 'if_expr', 'call', 'method_call', 'vararg') and not (vt == 'binop' and v0.get('op') in ('and', 'or')):
                    self._expr(v0, r[1])
                    return
            tmp_base = self.scope.reg_counter[0]
            lhs_regs = []
            for tgt in targets:
                tt = tgt['type']
                if tt == 'index':
                    obj_r = self.scope.reg_counter[0]
                    key_r = obj_r + 1
                    self.scope.reg_counter[0] = obj_r + 2
                    self._expr(tgt['obj'], obj_r)
                    self._expr(tgt['key'], key_r)
                    self.scope.reg_counter[0] = obj_r + 2
                    lhs_regs.append((obj_r, key_r))
                elif tt == 'field':
                    obj_r = self.scope.reg_counter[0]
                    self.scope.reg_counter[0] = obj_r + 1
                    self._expr(tgt['obj'], obj_r)
                    self.scope.reg_counter[0] = obj_r + 1
                    lhs_regs.append((obj_r,))
                else:
                    lhs_regs.append(None)

            nvalues = len(values)
            ntargets = len(targets)
            tmps = []
            for i, v in enumerate(values):
                if i == nvalues - 1 and v.get('type') in ('call', 'method_call', 'vararg') and nvalues < ntargets:
                    need = ntargets - i
                    tr = self.scope.reg_counter[0]
                    self.scope.reg_counter[0] = tr + need
                    self._call_multiret(v, tr)
                    self.scope.reg_counter[0] = tr + need
                    for k in range(need):
                        tmps.append(tr + k)
                else:
                    tr = self.scope.reg_counter[0]
                    self.scope.reg_counter[0] = tr + 1
                    self._expr(v, tr)
                    tmps.append(tr)

            nil_r = None
            for i, tgt in enumerate(targets):
                if i < len(tmps):
                    val_r = tmps[i]
                else:
                    if nil_r is None:
                        nil_r = self.scope.reg_counter[0]
                        self.scope.reg_counter[0] = nil_r + 1
                        self.emit(OP_LOAD_CONST, nil_r, self.K(None))
                    val_r = nil_r

                tt = tgt['type']
                if tt == 'var':
                    r = self.resolve(tgt['name'])
                    if r is None:
                        self.emit(OP_SET_GLOBAL, self.K(tgt['name']), val_r)
                    elif r[0] == 'local':
                        self.emit(OP_MOVE, r[1], val_r)
                    elif r[0] == 'upval':
                        self.emit(OP_SET_UPVAL, r[1], val_r)
                elif tt == 'index':
                    obj_r, key_r = lhs_regs[i]
                    self.emit(OP_SET_TABLE, obj_r, key_r, val_r)
                elif tt == 'field':
                    obj_r = lhs_regs[i][0]
                    self.emit(OP_SET_FIELD, obj_r, self.K(tgt['name']), val_r)

            self.scope.reg_counter[0] = tmp_base

        elif t == 'call_stmt':
            self._call(node, self.scope.reg_counter[0], 0)

        elif t == 'method_call_stmt':
            self._method_call(node, self.scope.reg_counter[0])

        elif t == 'return':
            exprs = node.get('values', [])
            if not exprs:
                self.emit(OP_RETURN_NONE, 0)
                return
            base = self.scope.reg_counter[0]
            argc = len(exprs)
            for i, e in enumerate(exprs):
                r = base + i
                self.scope.reg_counter[0] = r + 1
                if i == argc - 1 and e.get('type') in ('call', 'method_call', 'vararg'):
                    self._call_multiret(e, r)
                    argc = -1
                else:
                    self._expr(e, r)
            self.emit(OP_RETURN, base, argc if argc >= 0 else 255)
            self.scope.reg_counter[0] = base

        elif t == 'do':
            saved = self.push_scope()
            self._stmts(node['body'])
            self.pop_scope(saved)

        elif t == 'if':
            self._if(node)

        elif t == 'while':
            self._while(node)

        elif t == 'repeat':
            self._repeat(node)

        elif t == 'numeric_for':
            self._numeric_for(node)

        elif t == 'generic_for':
            self._generic_for(node)

        elif t == 'function_def':
            dst_info = self.resolve(node['target'][0]) if len(node['target']) == 1 else None
            fn_node = {'type': 'function', 'params': node['params'],
                       'body': node['body'], 'is_vararg': node.get('is_vararg', False)}
            if len(node['target']) == 1 and dst_info and dst_info[0] == 'local':
                self._function_expr(fn_node, dst_info[1])
            else:
                tmp = self.scope.reg_counter[0]
                self.scope.reg_counter[0] += 1
                self._function_expr(fn_node, tmp)
                if len(node['target']) == 1:
                    name = node['target'][0]
                    r = self.resolve(name)
                    if r is None:
                        self.emit(OP_SET_GLOBAL, self.K(name), tmp)
                    elif r[0] == 'local':
                        self.emit(OP_MOVE, r[1], tmp)
                    elif r[0] == 'upval':
                        self.emit(OP_SET_UPVAL, r[1], tmp)
                elif len(node['target']) > 1:
                    obj_r = self.scope.reg_counter[0]
                    self.scope.reg_counter[0] += 1
                    r = self.resolve(node['target'][0])
                    if r and r[0] == 'local':
                        self.emit(OP_MOVE, obj_r, r[1])
                    elif r and r[0] == 'upval':
                        self.emit(OP_LOAD_UPVAL, obj_r, r[1])
                    else:
                        self.emit(OP_LOAD_GLOBAL, obj_r, self.K(node['target'][0]))
                    for part in node['target'][1:-1]:
                        self.emit(OP_GET_FIELD, obj_r, obj_r, self.K(part))
                    self.emit(OP_SET_FIELD, obj_r, self.K(node['target'][-1]), tmp)
                self.scope.reg_counter[0] = tmp

        elif t == 'local_function':
            reg = self.scope.alloc(node['name'])
            fn_node = {'type': 'function', 'params': node['params'],
                       'body': node['body'], 'is_vararg': node.get('is_vararg', False)}
            self._function_expr(fn_node, reg)

        elif t == 'break':
            j = self.emit(OP_JUMP, 0)
            self.break_patches.append(j)

        elif t == 'continue':
            j = self.emit(OP_JUMP, 0)
            self.continue_patches.append(j)

        elif t == 'label':
            self.scope.labels[node['name']] = self.pc()

        elif t == 'goto':
            j = self.emit(OP_JUMP, 0)
            self.scope.gotos.append((j, node['name']))

        else:
            raise SyntaxError(f"Unknown statement node type: {t}")

    def _emit_jump_if_false(self, cond):
        jfalse_k_map = {
            '==': OP_JFALSE_EQ_K, '~=': OP_JFALSE_NE_K,
            '<': OP_JFALSE_LT_K, '<=': OP_JFALSE_LE_K,
            '>': OP_JFALSE_GT_K, '>=': OP_JFALSE_GE_K,
        }
        if cond.get('type') == 'binop' and cond['op'] in jfalse_k_map:
            r_ok, r_val = self._try_const_val(cond['right'])
            if r_ok:
                base = self.scope.reg_counter[0]
                lr = self._try_local_reg(cond['left'])
                if lr is None:
                    lr = base
                    self.scope.reg_counter[0] = base + 1
                    self._expr(cond['left'], lr)
                jf = self.emit(jfalse_k_map[cond['op']], lr, 0, self.K(r_val))
                self.scope.reg_counter[0] = base
                return jf
        cond_r = self.scope.reg_counter[0]
        self.scope.reg_counter[0] = cond_r + 1
        self._expr(cond, cond_r)
        jf = self.emit(OP_JUMP_FALSE, cond_r, 0)
        self.scope.reg_counter[0] = cond_r
        return jf

    def _if(self, node):
        end_jumps = []
        jf = self._emit_jump_if_false(node['cond'])
        saved = self.push_scope()
        self._stmts(node['body'])
        self.pop_scope(saved)
        if node.get('elseif') or node.get('else'):
            j = self.emit(OP_JUMP, 0)
            end_jumps.append(j)
        self.patch(jf, b=self.pc())
        for ei in node.get('elseif', []):
            jf2 = self._emit_jump_if_false(ei['cond'])
            saved = self.push_scope()
            self._stmts(ei['body'])
            self.pop_scope(saved)
            j2 = self.emit(OP_JUMP, 0)
            end_jumps.append(j2)
            self.patch(jf2, b=self.pc())
        if node.get('else'):
            saved = self.push_scope()
            self._stmts(node['else'])
            self.pop_scope(saved)
        for j in end_jumps:
            self.patch(j, a=self.pc())

    def _while(self, node):
        loop_start = self.pc()
        cond_r = self.scope.reg_counter[0]
        self.scope.reg_counter[0] += 1
        self._expr(node['cond'], cond_r)
        jf = self.emit(OP_JUMP_FALSE, cond_r, 0)
        self.scope.reg_counter[0] = cond_r
        old_breaks = self.break_patches
        old_continues = self.continue_patches
        self.break_patches = []
        self.continue_patches = []
        saved = self.push_scope()
        self._stmts(node['body'])
        for cp in self.continue_patches:
            self.patch(cp, a=self.pc())
        self.emit_close_upvals(saved, remove=not bool(self.break_patches))
        self.pop_scope(saved)
        self.emit(OP_JUMP, loop_start)
        self.patch(jf, b=self.pc())
        if self.break_patches:
            skip_break = self.emit(OP_JUMP, 0)
            break_target = self.pc()
            self.emit_close_upvals(saved, remove=True)
            for bp in self.break_patches:
                self.patch(bp, a=break_target)
            self.patch(skip_break, a=self.pc())
        self.break_patches = old_breaks
        self.continue_patches = old_continues

    def _repeat(self, node):
        loop_start = self.pc()
        old_breaks = self.break_patches
        old_continues = self.continue_patches
        self.break_patches = []
        self.continue_patches = []
        saved = self.push_scope()
        self._stmts(node['body'])
        for cp in self.continue_patches:
            self.patch(cp, a=self.pc())
        cond_r = self.scope.reg_counter[0]
        self.scope.reg_counter[0] += 1
        self._expr(node['cond'], cond_r)
        self.scope.reg_counter[0] = cond_r
        self.emit_close_upvals(saved, remove=not bool(self.break_patches))
        self.emit(OP_JUMP_FALSE, cond_r, loop_start)
        self.pop_scope(saved)
        if self.break_patches:
            skip_break = self.emit(OP_JUMP, 0)
            break_target = self.pc()
            self.emit_close_upvals(saved, remove=True)
            for bp in self.break_patches:
                self.patch(bp, a=break_target)
            self.patch(skip_break, a=self.pc())
        self.break_patches = old_breaks
        self.continue_patches = old_continues

    def _numeric_for(self, node):
        saved_reg = self.scope.reg_counter[0]
        init_r  = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
        limit_r = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
        step_r  = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
        var_r   = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
        self._expr(node['start'], init_r)
        self._expr(node['limit'], limit_r)
        if node.get('step'):
            self._expr(node['step'], step_r)
        else:
            self.emit(OP_LOAD_CONST, step_r, self.K(1))
        fp = self.emit(OP_FOR_PREP, init_r, 0)
        loop_start = self.pc()
        self.push_scope()
        self.scope.locals[node['var']] = var_r
        old_breaks = self.break_patches
        old_continues = self.continue_patches
        self.break_patches = []
        self.continue_patches = []
        self._stmts(node['body'])
        cont_target = self.pc()
        for cp in self.continue_patches:
            self.patch(cp, a=cont_target)
        self.emit_close_upvals(var_r, remove=not bool(self.break_patches))
        self.pop_scope(saved_reg + 4)
        fl = self.emit(OP_FOR_LOOP_1 if not node.get('step') else OP_FOR_LOOP, init_r, 0)
        self.patch(fp, b=self.pc())
        self.patch(fl, b=loop_start)
        if self.break_patches:
            skip_break = self.emit(OP_JUMP, 0)
            break_target = self.pc()
            self.emit_close_upvals(var_r, remove=True)
            for bp in self.break_patches:
                self.patch(bp, a=break_target)
            self.patch(skip_break, a=self.pc())
        self.break_patches = old_breaks
        self.continue_patches = old_continues
        self.scope.reg_counter[0] = saved_reg

    def _generic_for(self, node):
        saved_reg = self.scope.reg_counter[0]
        iter_r  = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
        state_r = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
        ctrl_r  = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
        exprs = node['iters']
        last_idx = len(exprs) - 1
        slots = [iter_r, state_r, ctrl_r]
        i = 0
        while i < 3:
            if i < len(exprs):
                e = exprs[i]
                if i == last_idx and e.get('type') in ('call', 'method_call', 'vararg'):
                    tmp = self.scope.reg_counter[0]
                    self.scope.reg_counter[0] = tmp + 1
                    self._call_multiret(e, tmp)
                    remaining = 3 - i
                    for k in range(remaining):
                        self.emit(OP_MOVE, slots[i + k], tmp + k)
                    self.scope.reg_counter[0] = ctrl_r + 1
                    break
                else:
                    self._expr(e, slots[i])
            else:
                self.emit(OP_LOAD_CONST, slots[i], self.K(None))
            i += 1
        loop_start = self.pc()
        var_regs = []
        for vn in node['vars']:
            vr = self.scope.reg_counter[0]; self.scope.reg_counter[0] += 1
            var_regs.append(vr)
        tf = self.emit(OP_TFOR_CALL, iter_r, 0, len(node['vars']))
        jf = self.emit(OP_TFOR_LOOP, var_regs[0] if var_regs else ctrl_r, 0)
        self.push_scope()
        for vn, vr in zip(node['vars'], var_regs):
            self.scope.locals[vn] = vr
        old_breaks = self.break_patches
        old_continues = self.continue_patches
        self.break_patches = []
        self.continue_patches = []
        self._stmts(node['body'])
        cont_target = self.pc()
        for cp in self.continue_patches:
            self.patch(cp, a=cont_target)
        self.emit_close_upvals(var_regs[0] if var_regs else ctrl_r + 1, remove=not bool(self.break_patches))
        self.pop_scope(saved_reg + 3 + len(node['vars']))
        self.emit(OP_JUMP, loop_start)
        self.patch(jf, b=self.pc())
        if self.break_patches:
            skip_break = self.emit(OP_JUMP, 0)
            break_target = self.pc()
            self.emit_close_upvals(var_regs[0] if var_regs else ctrl_r + 1, remove=True)
            for bp in self.break_patches:
                self.patch(bp, a=break_target)
            self.patch(skip_break, a=self.pc())
        self.break_patches = old_breaks
        self.continue_patches = old_continues
        self.scope.reg_counter[0] = saved_reg

    def _resolve_gotos(self):
        for j, name in self.scope.gotos:
            if name in self.scope.labels:
                self.patch(j, a=self.scope.labels[name])
            else:
                raise SyntaxError(f"no visible label '{name}' for <goto>")

    def compile_chunk(self, stmts, is_vararg=True):
        self.proto.is_vararg = is_vararg
        self._stmts(stmts)
        self._resolve_gotos()
        if not self.proto.instructions or (self.proto.instructions[-1].op not in OP_RETURN and self.proto.instructions[-1].op not in OP_RETURN_NONE):
            self.emit(OP_RETURN_NONE, 0)

    def serialize(self, opmap=None):
        if opmap is not None:
            self.proto._ensure_melodie_trap(opmap)
            for p in self.proto.protos:
                self._ensure_melodie_trap_recursive(p, opmap)

        all_strings = []
        self.proto.collect_strings(all_strings)
        pool, string_index_map = mltn.build_string_pool(all_strings)
        pool_seed = mltn.gen_seed()
        pool_block = mltn.encode_string_pool_block(pool, pool_seed)

        body = self.proto.serialize(string_index_map=string_index_map, opmap=opmap)

        header = bytes([pool_seed])
        header += mltn.write_uvarint(len(pool_block))
        header += pool_block
        return header + body

    def _ensure_melodie_trap_recursive(self, proto, opmap):
        proto._ensure_melodie_trap(opmap)
        for p in proto.protos:
            self._ensure_melodie_trap_recursive(p, opmap)

    def serialize_mltn_only(self):
        all_strings = []
        self.proto.collect_strings(all_strings)
        pool, string_index_map = mltn.build_string_pool(all_strings)
        pool_seed = mltn.gen_seed()
        pool_block = mltn.encode_string_pool_block(pool, pool_seed)

        body = self.proto.serialize_mltn_only(string_index_map=string_index_map)

        header = bytes([pool_seed])
        header += mltn.write_uvarint(len(pool_block))
        header += pool_block
        return header + body

    def serialize_legacy(self):
        return self.proto.serialize_legacy()


KEYWORDS = {
    'and','break','continue','do','else','elseif','end','false','for','function',
    'goto','if','in','local','nil','not','or','repeat','return','then','true',
    'until','while',
}
def tokenize(src, target="luau"):
    from fivem_hash import joaat
    is_glua = (target == "glua")
    tokens = []
    i = 0
    n = len(src)
    while i < n:
        if is_glua and src[i] == '/' and i + 1 < n and src[i+1] == '/':
            i += 2
            while i < n and src[i] != '\n':
                i += 1
            continue
        if is_glua and src[i] == '/' and i + 1 < n and src[i+1] == '*':
            end = src.find('*/', i + 2)
            i = (end + 2) if end != -1 else n
            continue
        if src[i] == '`':
            j = i + 1
            while j < n and src[j] != '`':
                if src[j] in ('\n', '\r'):
                    raise SyntaxError("unfinished hash literal")
                j += 1
            if j >= n:
                raise SyntaxError("unterminated hash literal")
            content = src[i+1:j]
            tokens.append(('NUMBER', str(joaat(content))))
            i = j + 1
            continue
        if src[i] == '-' and i+1 < n and src[i+1] == '-':
            if i+2 < n and src[i+2] == '[':
                j = i + 3
                while j < n and src[j] == '=':
                    j += 1
                if j < n and src[j] == '[':
                    eqs = j - (i + 3)
                    close_tok = ']' + ('=' * eqs) + ']'
                    end = src.find(close_tok, j + 1)
                    i = (end + len(close_tok)) if end != -1 else n
                    continue
            while i < n and src[i] != '\n':
                i += 1
            continue
        if src[i] in ' \t\r\n':
            i += 1
            continue
        if src[i] == '[':
            j = i + 1
            while j < n and src[j] == '=':
                j += 1
            if j < n and src[j] == '[':
                eqs = j - (i + 1)
                close_tok = ']' + ('=' * eqs) + ']'
                start_body = j + 1
                if start_body < n and src[start_body] == '\r':
                    start_body += 1
                if start_body < n and src[start_body] == '\n':
                    start_body += 1
                end = src.find(close_tok, start_body)
                if end == -1:
                    raise SyntaxError("unfinished long string")
                tokens.append(('STRING', src[start_body:end]))
                i = end + len(close_tok)
                continue
        if src[i] in ('"', "'"):
            q = src[i]
            i += 1
            s = []
            while i < n and src[i] != q:
                if src[i] == '\\':
                    i += 1
                    esc_map = {'n':'\n','t':'\t','r':'\r','\\':'\\','"':'"',"'":"'",'0':'\0','a':'\a','b':'\b','f':'\f','v':'\v'}
                    if i < n:
                        if src[i].isdigit():
                            j = i
                            while i < n and i - j < 3 and src[i].isdigit():
                                i += 1
                            s.append(chr(int(src[j:i])))
                            continue
                        elif src[i] in ('x', 'X') and i + 2 < n and all(c in '0123456789abcdefABCDEF' for c in src[i+1:i+3]):
                            s.append(chr(int(src[i+1:i+3], 16)))
                            i += 3
                            continue
                        elif src[i] == 'u' and i + 1 < n and src[i+1] == '{':
                            cb = src.find('}', i + 2)
                            if cb != -1 and cb - (i + 2) <= 8:
                                hs = src[i+2:cb]
                                if all(c in '0123456789abcdefABCDEF' for c in hs):
                                    s.append(chr(int(hs, 16)))
                                    i = cb + 1
                                    continue
                        elif src[i] == 'z':
                            i += 1
                            while i < n and src[i] in ' \t\r\n':
                                i += 1
                            continue
                        elif src[i] in ('\r', '\n'):
                            if src[i] == '\r' and i + 1 < n and src[i+1] == '\n':
                                i += 1
                            s.append('\n')
                            i += 1
                            continue
                        s.append(esc_map.get(src[i], src[i]))
                        i += 1
                else:
                    s.append(src[i])
                    i += 1
            i += 1
            tokens.append(('STRING', ''.join(s)))
            continue
        if src[i].isdigit() or (src[i] == '.' and i+1 < n and src[i+1].isdigit()):
            j = i
            if src[i:i+2] in ('0x', '0X'):
                i += 2
                while i < n and (src[i] in '0123456789abcdefABCDEF_.pP'):
                    if src[i] in 'pP' and i+1 < n and src[i+1] in '+-':
                        i += 2
                    else:
                        i += 1
                tokens.append(('NUMBER', src[j:i]))
            elif src[i:i+2] in ('0b', '0B'):
                i += 2
                while i < n and (src[i] in '01_'):
                    i += 1
                tokens.append(('NUMBER', src[j:i]))
            else:
                while i < n and (src[i].isdigit() or src[i] in '._eE'):
                    if src[i] in 'eE' and i+1 < n and src[i+1] in '+-':
                        i += 2
                    else:
                        i += 1
                tokens.append(('NUMBER', src[j:i]))
            continue
        if src[i].isalpha() or src[i] == '_':
            j = i
            while i < n and (src[i].isalnum() or src[i] == '_'):
                i += 1
            word = src[j:i]
            tokens.append(('KW' if word in KEYWORDS else 'NAME', word))
            continue
        three = src[i:i+3]
        if three in ('...', '//=', '..=', '<<=', '>>='):
            tokens.append(('OP', three))
            i += 3
            continue
        two = src[i:i+2]
        if is_glua and two == '!=':
            tokens.append(('OP', '~='))
            i += 2
            continue
        if is_glua and two == '&&':
            tokens.append(('KW', 'and'))
            i += 2
            continue
        if is_glua and two == '||':
            tokens.append(('KW', 'or'))
            i += 2
            continue
        if two in ('==','~=','<=','>=','..','//','<<','>>',
                    '+=','-=','*=','/=','%=','^=','&=','|='):
            tokens.append(('OP', two))
            i += 2
            continue
        if is_glua and src[i] == '!':
            tokens.append(('KW', 'not'))
            i += 1
            continue
        if src[i] in '+-*/%^<>=.&|~':
            tokens.append(('OP', src[i]))
            i += 1
            continue
        if src[i] == '(':  tokens.append(('LPAREN', '(')); i += 1; continue
        if src[i] == ')':  tokens.append(('RPAREN', ')')); i += 1; continue
        if src[i] == '[':  tokens.append(('LBRACK', '[')); i += 1; continue
        if src[i] == ']':  tokens.append(('RBRACK', ']')); i += 1; continue
        if src[i] == '{':  tokens.append(('LBRACE', '{')); i += 1; continue
        if src[i] == '}':  tokens.append(('RBRACE', '}')); i += 1; continue
        if src[i] == ',':  tokens.append(('COMMA', ',')); i += 1; continue
        if src[i] == ';':  tokens.append(('SEMI', ';')); i += 1; continue
        if src[i] == ':':
            if i+1 < n and src[i+1] == ':':
                tokens.append(('OP', '::')); i += 2
            else:
                tokens.append(('COLON', ':')); i += 1
            continue
        if src[i] == '#':  tokens.append(('OP', '#')); i += 1; continue
        i += 1
    tokens.append(('EOF', ''))
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0):
        p = self.pos + offset
        if p < len(self.tokens):
            return self.tokens[p]
        return ('EOF', '')

    def consume(self, kind=None, val=None):
        tok = self.tokens[self.pos]
        if kind and tok[0] != kind:
            raise SyntaxError(f"Expected {kind} got {tok} at pos {self.pos}")
        if val and tok[1] != val:
            raise SyntaxError(f"Expected '{val}' got {tok} at pos {self.pos}")
        self.pos += 1
        return tok

    def match(self, kind, val=None):
        tok = self.peek()
        if tok[0] == kind and (val is None or tok[1] == val):
            self.pos += 1
            return tok
        return None

    def check(self, kind, val=None):
        tok = self.peek()
        return tok[0] == kind and (val is None or tok[1] == val)

    def parse(self):
        stmts = self.parse_block()
        self.consume('EOF')
        return stmts

    def parse_block(self):
        stmts = []
        while True:
            tok = self.peek()
            if tok[0] == 'EOF':
                break
            if tok[0] == 'KW' and tok[1] in ('end', 'else', 'elseif', 'until'):
                break
            s = self.parse_stmt()
            if s:
                stmts.append(s)
        return stmts

    def parse_stmt(self):
        tok = self.peek()

        if tok[0] == 'SEMI':
            self.consume()
            return None

        if tok[0] == 'OP' and tok[1] == '::':
            self.consume('OP', '::')
            name = self.consume('NAME')[1]
            self.consume('OP', '::')
            return {'type': 'label', 'name': name}

        if tok[0] == 'KW':
            kw = tok[1]
            if kw == 'goto':
                self.consume('KW', 'goto')
                name = self.consume('NAME')[1]
                return {'type': 'goto', 'name': name}
            if kw == 'local':
                return self.parse_local()
            if kw == 'return':
                return self.parse_return()
            if kw == 'if':
                return self.parse_if()
            if kw == 'while':
                return self.parse_while()
            if kw == 'repeat':
                return self.parse_repeat()
            if kw == 'for':
                return self.parse_for()
            if kw == 'do':
                return self.parse_do()
            if kw == 'function':
                return self.parse_function_stmt()
            if kw == 'break':
                self.consume()
                return {'type': 'break'}
            if kw == 'continue':
                self.consume()
                return {'type': 'continue'}

        if tok[0] == 'NAME' and tok[1] == 'export' and self.peek(1)[0] == 'NAME' and self.peek(1)[1] == 'type' and self.peek(2)[0] == 'NAME':
            self.consume()
            self.consume()
            self.consume('NAME')
            if self.check('OP', '<'):
                self._skip_angle()
            self.consume('OP', '=')
            self._skip_type()
            self.match('SEMI')
            return None

        if tok[0] == 'NAME' and tok[1] == 'type' and self.peek(1)[0] == 'NAME':
            self.consume()
            self.consume('NAME')
            if self.check('OP', '<'):
                self._skip_angle()
            self.consume('OP', '=')
            self._skip_type()
            self.match('SEMI')
            return None

        return self.parse_expr_stmt()

    def parse_local(self):
        self.consume('KW', 'local')
        if self.check('KW', 'function'):
            self.consume('KW', 'function')
            name = self.consume('NAME')[1]
            if self.check('OP', '<'):
                self._skip_angle()
            params, is_vararg = self.parse_params()
            if self.match('COLON'):
                self._skip_type()
            body = self.parse_block()
            self.consume('KW', 'end')
            return {'type': 'local_function', 'name': name, 'params': params,
                    'body': body, 'is_vararg': is_vararg}
        def parse_local_name():
            n = self.consume('NAME')[1]
            if self.match('OP', '<'):
                self.consume('NAME')
                self.consume('OP', '>')
            if self.match('COLON'):
                self._skip_type()
            return n
        names = [parse_local_name()]
        while self.match('COMMA'):
            names.append(parse_local_name())
        values = []
        if self.match('OP', '='):
            values = self.parse_expr_list()
        return {'type': 'local', 'names': names, 'values': values}

    def parse_return(self):
        self.consume('KW', 'return')
        values = []
        tok = self.peek()
        if not (tok[0] == 'EOF' or (tok[0] == 'KW' and tok[1] in ('end','else','elseif','until')) or tok[0] == 'SEMI'):
            values = self.parse_expr_list()
        self.match('SEMI')
        return {'type': 'return', 'values': values}

    def parse_if(self):
        self.consume('KW', 'if')
        cond = self.parse_expr()
        self.consume('KW', 'then')
        body = self.parse_block()
        elseifs = []
        else_body = None
        while self.check('KW', 'elseif'):
            self.consume()
            ec = self.parse_expr()
            self.consume('KW', 'then')
            eb = self.parse_block()
            elseifs.append({'cond': ec, 'body': eb})
        if self.match('KW', 'else'):
            else_body = self.parse_block()
        self.consume('KW', 'end')
        return {'type': 'if', 'cond': cond, 'body': body,
                'elseif': elseifs, 'else': else_body}

    def parse_while(self):
        self.consume('KW', 'while')
        cond = self.parse_expr()
        self.consume('KW', 'do')
        body = self.parse_block()
        self.consume('KW', 'end')
        return {'type': 'while', 'cond': cond, 'body': body}

    def parse_repeat(self):
        self.consume('KW', 'repeat')
        body = self.parse_block()
        self.consume('KW', 'until')
        cond = self.parse_expr()
        return {'type': 'repeat', 'body': body, 'cond': cond}

    def parse_for(self):
        self.consume('KW', 'for')
        name = self.consume('NAME')[1]
        if self.match('COLON'):
            self._skip_type()
        if self.match('OP', '='):
            start = self.parse_expr()
            self.consume('COMMA')
            limit = self.parse_expr()
            step = None
            if self.match('COMMA'):
                step = self.parse_expr()
            self.consume('KW', 'do')
            body = self.parse_block()
            self.consume('KW', 'end')
            return {'type': 'numeric_for', 'var': name, 'start': start,
                    'limit': limit, 'step': step, 'body': body}
        else:
            vars_ = [name]
            while self.match('COMMA'):
                vn = self.consume('NAME')[1]
                if self.match('COLON'):
                    self._skip_type()
                vars_.append(vn)
            self.consume('KW', 'in')
            iters = self.parse_expr_list()
            self.consume('KW', 'do')
            body = self.parse_block()
            self.consume('KW', 'end')
            return {'type': 'generic_for', 'vars': vars_, 'iters': iters, 'body': body}

    def parse_do(self):
        self.consume('KW', 'do')
        body = self.parse_block()
        self.consume('KW', 'end')
        return {'type': 'do', 'body': body}

    def parse_function_stmt(self):
        self.consume('KW', 'function')
        target = [self.consume('NAME')[1]]
        is_method = False
        while self.check('OP', '.'):
            self.consume()
            target.append(self.consume('NAME')[1])
        if self.check('COLON', ':'):
            self.consume()
            target.append(self.consume('NAME')[1])
            is_method = True
        if self.check('OP', '<'):
            self._skip_angle()
        params, is_vararg = self.parse_params()
        if self.match('COLON'):
            self._skip_type()
        if is_method:
            params = ['self'] + params
        body = self.parse_block()
        self.consume('KW', 'end')
        return {'type': 'function_def', 'target': target, 'params': params,
                'body': body, 'is_vararg': is_vararg}

    def parse_params(self):
        self.consume('LPAREN')
        params = []
        is_vararg = False
        if not self.check('RPAREN'):
            while True:
                if self.check('OP', '...'):
                    self.consume()
                    if self.match('COLON'):
                        self._skip_type()
                    is_vararg = True
                    break
                params.append(self.consume('NAME')[1])
                if self.match('COLON'):
                    self._skip_type()
                if not self.match('COMMA'):
                    break
        self.consume('RPAREN')
        return params, is_vararg

    def _skip_angle(self):
        self.consume('OP', '<')
        depth = 1
        while depth > 0 and self.peek()[0] != 'EOF':
            tok = self.consume()
            if tok[0] == 'OP' and tok[1] == '<':
                depth += 1
            elif tok[0] == 'OP' and tok[1] == '>':
                depth -= 1
            elif tok[0] == 'OP' and tok[1] == '>>':
                depth -= 2
            elif tok[0] == 'LPAREN':
                d = 1
                while d > 0 and self.peek()[0] != 'EOF':
                    t2 = self.consume()
                    if t2[0] == 'LPAREN':
                        d += 1
                    elif t2[0] == 'RPAREN':
                        d -= 1
            elif tok[0] == 'LBRACE':
                d = 1
                while d > 0 and self.peek()[0] != 'EOF':
                    t2 = self.consume()
                    if t2[0] == 'LBRACE':
                        d += 1
                    elif t2[0] == 'RBRACE':
                        d -= 1

    def _skip_balanced(self, open_t, close_t):
        self.consume(open_t)
        depth = 1
        while depth > 0 and self.peek()[0] != 'EOF':
            tok = self.consume()
            if tok[0] == open_t:
                depth += 1
            elif tok[0] == close_t:
                depth -= 1

    def _skip_type(self):
        if self.check('OP', '|') or self.check('OP', '&'):
            self.consume()
        self._skip_simple_type()
        while self.check('OP', '|') or self.check('OP', '&'):
            self.consume()
            self._skip_simple_type()

    def _skip_simple_type(self):
        tok = self.peek()
        if tok[0] == 'NAME' and tok[1] == 'typeof' and self.peek(1)[0] == 'LPAREN':
            self.consume()
            self._skip_balanced('LPAREN', 'RPAREN')
        elif tok[0] == 'OP' and tok[1] == '<':
            self._skip_angle()
            self._skip_balanced('LPAREN', 'RPAREN')
            if self.match('OP', '->'):
                self._skip_type()
                return
        elif tok[0] == 'LPAREN':
            self._skip_balanced('LPAREN', 'RPAREN')
            if self.match('OP', '->'):
                self._skip_type()
                return
        elif tok[0] == 'LBRACE':
            self._skip_balanced('LBRACE', 'RBRACE')
        elif tok[0] == 'KW' and tok[1] in ('nil', 'true', 'false'):
            self.consume()
        elif tok[0] == 'STRING':
            self.consume()
        elif tok[0] == 'OP' and tok[1] == '...':
            self.consume()
            self._skip_simple_type()
            return
        elif tok[0] == 'NAME':
            self.consume()
            while self.check('OP', '.'):
                self.consume()
                self.consume('NAME')
            if self.check('OP', '<'):
                self._skip_angle()
        else:
            raise SyntaxError(f"Unexpected token in type annotation: {tok}")
        self.match('OP', '?')

    COMPOUND_OPS = {
        '+=': '+', '-=': '-', '*=': '*', '/=': '/',
        '//=': '//', '%=': '%', '^=': '^', '..=': '..',
        '&=': '&', '|=': '|', '<<=': '<<', '>>=': '>>',
    }

    def parse_expr_stmt(self):
        expr = self.parse_suffixed_expr()
        tok = self.peek()
        if tok[0] == 'OP' and tok[1] in self.COMPOUND_OPS:
            self.consume()
            base_op = self.COMPOUND_OPS[tok[1]]
            value = self.parse_expr()
            return {'type': 'compound_assign', 'target': expr, 'op': base_op, 'value': value}
        if self.check('OP', '=') or self.check('COMMA'):
            targets = [expr]
            while self.match('COMMA'):
                targets.append(self.parse_suffixed_expr())
            self.consume('OP', '=')
            values = self.parse_expr_list()
            return {'type': 'assign', 'targets': targets, 'values': values}
        t = expr.get('type')
        if t == 'call':
            return {'type': 'call_stmt', 'fn': expr['fn'], 'args': expr['args']}
        if t == 'method_call':
            return {'type': 'method_call_stmt', 'obj': expr['obj'],
                    'method': expr['method'], 'args': expr['args']}
        raise SyntaxError(f"Unexpected expression statement: {expr}")

    def parse_expr_list(self):
        exprs = [self.parse_expr()]
        while self.match('COMMA'):
            exprs.append(self.parse_expr())
        return exprs

    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.check('KW', 'or'):
            self.consume()
            right = self.parse_and()
            left = {'type': 'binop', 'op': 'or', 'left': left, 'right': right}
        return left

    def parse_and(self):
        left = self.parse_compare()
        while self.check('KW', 'and'):
            self.consume()
            right = self.parse_compare()
            left = {'type': 'binop', 'op': 'and', 'left': left, 'right': right}
        return left

    def parse_compare(self):
        left = self.parse_bor()
        while self.check('OP') and self.peek()[1] in ('<','<=','>','>=','==','~='):
            op = self.consume()[1]
            right = self.parse_bor()
            left = {'type': 'binop', 'op': op, 'left': left, 'right': right}
        return left

    def parse_bor(self):
        left = self.parse_bxor()
        while self.check('OP', '|'):
            self.consume()
            right = self.parse_bxor()
            left = {'type': 'binop', 'op': '|', 'left': left, 'right': right}
        return left

    def parse_bxor(self):
        left = self.parse_band()
        while self.check('OP', '~'):
            self.consume()
            right = self.parse_band()
            left = {'type': 'binop', 'op': '~', 'left': left, 'right': right}
        return left

    def parse_band(self):
        left = self.parse_shift()
        while self.check('OP', '&'):
            self.consume()
            right = self.parse_shift()
            left = {'type': 'binop', 'op': '&', 'left': left, 'right': right}
        return left

    def parse_shift(self):
        left = self.parse_concat()
        while self.check('OP') and self.peek()[1] in ('<<', '>>'):
            op = self.consume()[1]
            right = self.parse_concat()
            left = {'type': 'binop', 'op': op, 'left': left, 'right': right}
        return left

    def parse_concat(self):
        left = self.parse_add()
        if self.check('OP', '..'):
            self.consume()
            right = self.parse_concat()
            return {'type': 'binop', 'op': '..', 'left': left, 'right': right}
        return left

    def parse_add(self):
        left = self.parse_mul()
        while self.check('OP') and self.peek()[1] in ('+', '-'):
            op = self.consume()[1]
            right = self.parse_mul()
            left = {'type': 'binop', 'op': op, 'left': left, 'right': right}
        return left

    def parse_mul(self):
        left = self.parse_unary()
        while self.check('OP') and self.peek()[1] in ('*', '/', '%', '//'):
            op = self.consume()[1]
            right = self.parse_unary()
            left = {'type': 'binop', 'op': op, 'left': left, 'right': right}
        return left

    def parse_unary(self):
        if self.check('KW', 'not'):
            self.consume()
            return {'type': 'unop', 'op': 'not', 'operand': self.parse_unary()}
        if self.check('OP', '-'):
            self.consume()
            return {'type': 'unop', 'op': '-', 'operand': self.parse_unary()}
        if self.check('OP', '#'):
            self.consume()
            return {'type': 'unop', 'op': '#', 'operand': self.parse_unary()}
        if self.check('OP', '~'):
            self.consume()
            return {'type': 'unop', 'op': '~', 'operand': self.parse_unary()}
        return self.parse_power()

    def parse_power(self):
        base = self.parse_suffixed_expr()
        if self.check('OP', '^'):
            self.consume()
            exp = self.parse_unary()
            return {'type': 'binop', 'op': '^', 'left': base, 'right': exp}
        return base

    def parse_suffixed_expr(self):
        expr = self.parse_primary()
        while True:
            if self.check('OP', '.'):
                self.consume()
                name = self.consume('NAME')[1]
                expr = {'type': 'field', 'obj': expr, 'name': name}
            elif self.check('LBRACK'):
                self.consume()
                key = self.parse_expr()
                self.consume('RBRACK')
                expr = {'type': 'index', 'obj': expr, 'key': key}
            elif self.check('COLON'):
                self.consume()
                method = self.consume('NAME')[1]
                args = self.parse_call_args()
                expr = {'type': 'method_call', 'obj': expr, 'method': method, 'args': args}
            elif self.check('LPAREN') or self.check('LBRACE') or self.check('STRING'):
                args = self.parse_call_args()
                expr = {'type': 'call', 'fn': expr, 'args': args}
            elif self.check('OP', '::'):
                self.consume()
                self._skip_type()
            else:
                break
        return expr

    def parse_call_args(self):
        if self.check('LPAREN'):
            self.consume('LPAREN')
            args = []
            if not self.check('RPAREN'):
                args = self.parse_expr_list()
            self.consume('RPAREN')
            return args
        if self.check('LBRACE'):
            return [self.parse_table_ctor()]
        if self.check('STRING'):
            tok = self.consume('STRING')
            return [{'type': 'string', 'value': tok[1]}]
        raise SyntaxError(f"Expected call args at {self.peek()}")

    def parse_primary(self):
        tok = self.peek()
        if tok[0] == 'NUMBER':
            self.consume()
            v = tok[1]
            clean = v.replace('_', '')
            if clean.startswith(('0x', '0X')):
                if '.' in clean or 'p' in clean.lower():
                    return {'type': 'number', 'value': float.fromhex(clean)}
                return {'type': 'number', 'value': int(clean, 16)}
            if clean.startswith(('0b', '0B')):
                return {'type': 'number', 'value': int(clean, 2)}
            return {'type': 'number', 'value': float(clean) if '.' in clean or 'e' in clean.lower() else int(clean)}
        if tok[0] == 'STRING':
            self.consume()
            return {'type': 'string', 'value': tok[1]}
        if tok[0] == 'KW' and tok[1] == 'true':
            self.consume()
            return {'type': 'bool', 'value': True}
        if tok[0] == 'KW' and tok[1] == 'false':
            self.consume()
            return {'type': 'bool', 'value': False}
        if tok[0] == 'KW' and tok[1] == 'nil':
            self.consume()
            return {'type': 'nil'}
        if tok[0] == 'OP' and tok[1] == '...':
            self.consume()
            return {'type': 'vararg'}
        if tok[0] == 'NAME':
            self.consume()
            return {'type': 'var', 'name': tok[1]}
        if tok[0] == 'LPAREN':
            self.consume()
            expr = self.parse_expr()
            self.consume('RPAREN')
            if expr.get('type') in ('call', 'method_call', 'vararg'):
                return {'type': 'paren', 'inner': expr}
            return expr
        if tok[0] == 'LBRACE':
            return self.parse_table_ctor()
        if tok[0] == 'KW' and tok[1] == 'if':
            self.consume('KW', 'if')
            cond = self.parse_expr()
            self.consume('KW', 'then')
            then_expr = self.parse_expr()
            elseifs = []
            while self.check('KW', 'elseif'):
                self.consume()
                ec = self.parse_expr()
                self.consume('KW', 'then')
                ee = self.parse_expr()
                elseifs.append((ec, ee))
            self.consume('KW', 'else')
            else_expr = self.parse_expr()
            return {'type': 'if_expr', 'cond': cond, 'then': then_expr,
                    'elseif': elseifs, 'else': else_expr}
        if tok[0] == 'KW' and tok[1] == 'function':
            self.consume()
            if self.check('OP', '<'):
                self._skip_angle()
            params, is_vararg = self.parse_params()
            if self.match('COLON'):
                self._skip_type()
            body = self.parse_block()
            self.consume('KW', 'end')
            return {'type': 'function', 'params': params, 'body': body, 'is_vararg': is_vararg}
        raise SyntaxError(f"Unexpected token {tok} at pos {self.pos}")

    def parse_table_ctor(self):
        self.consume('LBRACE')
        fields = []
        while not self.check('RBRACE'):
            if self.check('LBRACK'):
                self.consume()
                key = self.parse_expr()
                self.consume('RBRACK')
                self.consume('OP', '=')
                val = self.parse_expr()
                fields.append({'type': 'expr_field', 'key': key, 'value': val})
            elif self.peek()[0] == 'NAME' and self.peek(1)[0] == 'OP' and self.peek(1)[1] == '=':
                key = self.consume('NAME')[1]
                self.consume('OP', '=')
                val = self.parse_expr()
                fields.append({'type': 'string_field', 'key': key, 'value': val})
            else:
                val = self.parse_expr()
                fields.append({'type': 'array_field', 'value': val})
            if not self.match('COMMA') and not self.match('SEMI'):
                break
        self.consume('RBRACE')
        return {'type': 'table_constructor', 'fields': fields}


class VMCompileError(Exception):
    pass


def _peephole_proto(proto, opmap):
    rev = {}
    for name, vals in opmap.items():
        for v in (vals if isinstance(vals, list) else [vals]):
            rev[v] = name
    jmp_a = {'JUMP'}
    jmp_b = {'JUMP_FALSE', 'JUMP_TRUE', 'JUMP_FALSE_NK', 'JUMP_TRUE_NK',
             'JFALSE_EQ_K', 'JFALSE_NE_K', 'JUMP_FALSE_LT_K' if False else 'JFALSE_LT_K', 'JFALSE_LE_K', 'JFALSE_GT_K', 'JFALSE_GE_K',
             'JFALSE_GT_U', 'JFALSE_LT_U', 'JFALSE_EQ_U',
             'FOR_PREP', 'FOR_LOOP', 'FOR_LOOP_1', 'TFOR_LOOP', 'TFOR_CALL_LOOP'}
    no_fall = jmp_a | jmp_b | {'RETURN', 'RETURN_NONE', 'TAIL_CALL_1', 'MOD_K_RET', 'CALL', 'CALL_METHOD', 'TFOR_CALL'}
    ab2_read_ab = {'SET_VAR', 'SET_GLOBAL', 'SET_UPVAL', 'RETURN', 'UNM', 'LEN', 'NOT', 'BNOT', 'DUP', 'MOVE'}
    ab2c_read_bc = {'GET_TABLE', 'ADD', 'SUB', 'MUL', 'DIV', 'MOD', 'POW', 'CONCAT', 'IDIV', 'AND', 'OR',
                    'BAND', 'BOR', 'BXOR', 'SHL', 'SHR', 'EQ', 'NE', 'LT', 'LE', 'GT', 'GE'}
    ab2c_read_b = {'GET_FIELD', 'ADD_K', 'SUB_K', 'MUL_K', 'DIV_K', 'MOD_K', 'EQ_K', 'NE_K', 'LT_K', 'LE_K', 'GT_K', 'GE_K'}
    ab2c_read_abc = {'SET_TABLE', 'SET_FIELD'}

    def _dead_after(code, start_idx, reg, targets):
        limit = min(len(code), start_idx + 12)
        for j in range(start_idx, limit):
            if j in targets:
                return False
            ins = code[j]
            nm = rev.get(ins.op, '')
            if nm in ('FOR_LOOP', 'FOR_LOOP_1'):
                if reg in (ins.a + 1, ins.a + 2, ins.a + 3):
                    return False
                continue
            if nm in ('JUMP', 'JUMP_FALSE', 'JUMP_TRUE', 'JUMP_FALSE_NK', 'JUMP_TRUE_NK',
                      'JFALSE_EQ_K', 'JFALSE_NE_K', 'JFALSE_LT_K', 'JFALSE_LE_K', 'JFALSE_GT_K', 'JFALSE_GE_K',
                      'JFALSE_GT_U', 'JFALSE_LT_U', 'JFALSE_EQ_U',
                      'FOR_PREP', 'TFOR_LOOP', 'TFOR_CALL_LOOP',
                      'RETURN', 'RETURN_NONE', 'TAIL_CALL_1', 'MOD_K_RET'):
                return False
            if nm in ('LOAD_CONST', 'NEW_TABLE', 'LOAD_UPVAL', 'LOAD_GLOBAL'):
                if ins.a == reg:
                    return True
            elif nm in ab2c_read_bc:
                if ins.b == reg or ins.c == reg:
                    return False
                if ins.a == reg:
                    return True
            elif nm in ab2c_read_b:
                if ins.b == reg:
                    return False
                if ins.a == reg:
                    return True
            elif nm in ab2c_read_abc:
                if ins.a == reg or (nm == 'SET_TABLE' and ins.b == reg) or ins.c == reg:
                    return False
            elif nm == 'MOVE':
                if ins.b == reg:
                    return False
                if ins.a == reg:
                    return True
            elif nm == 'CALL':
                if ins.b == 255 or ins.c == 255:
                    return False
                if ins.a <= reg <= ins.a + ins.b:
                    return False
                if ins.c == 1 and ins.a == reg:
                    return True
            elif nm in ab2_read_ab:
                return False
            else:
                return False
        return False

    for _ in range(3):
        code = proto.instructions
        n = len(code)
        if n < 2:
            break
        targets = set()
        for ins in code:
            nm = rev.get(ins.op, '')
            if nm in jmp_a and ins.a is not None:
                targets.add(ins.a)
            elif nm in jmp_b and ins.b is not None:
                targets.add(ins.b)
        new_code = []
        old_to_new = [0] * (n + 1)
        i = 0
        changed = False
        while i < n:
            old_to_new[i] = len(new_code)
            ins1 = code[i]
            n1 = rev.get(ins1.op, '')
            if i + 2 < n and (i + 1) not in targets and (i + 2) not in targets:
                ins2 = code[i + 1]
                ins3 = code[i + 2]
                n2 = rev.get(ins2.op, '')
                n3 = rev.get(ins3.op, '')
                if n1 == 'LOAD_UPVAL' and n2 in ('GT', 'LT', 'EQ') and n3 == 'JUMP_FALSE' and ins1.a == ins2.c and ins2.a == ins3.a and ins1.a != ins2.b and _dead_after(code, i + 3, ins1.a, targets) and _dead_after(code, i + 3, ins2.a, targets):
                    jop = 'JFALSE_GT_U' if n2 == 'GT' else ('JFALSE_LT_U' if n2 == 'LT' else 'JFALSE_EQ_U')
                    new_code.append(Instruction(opmap[jop][0], ins2.b, ins3.b, ins1.b))
                    old_to_new[i + 1] = len(new_code) - 1
                    old_to_new[i + 2] = len(new_code) - 1
                    i += 3
                    changed = True
                    continue
                if n1 == 'MOVE' and n2 == 'MOVE' and n3 == 'CALL' and ins1.a == ins3.a and ins2.a == ins3.a + 1 and ins3.b == 1 and ins3.c == 1 and ins1.b < 256 and ins1.a < 256:
                    dst_r = ins3.a
                    consumed = 3
                    if i + 3 < n and (i + 3) not in targets and rev.get(code[i + 3].op, '') == 'MOVE' and code[i + 3].b == ins3.a and code[i + 3].a < 256 and _dead_after(code, i + 4, ins3.a, targets):
                        dst_r = code[i + 3].a
                        consumed = 4
                    new_code.append(Instruction(opmap['CALL_1_R'][0], dst_r + (ins1.b << 8), ins2.b, 0))
                    for k in range(1, consumed):
                        old_to_new[i + k] = len(new_code) - 1
                    i += consumed
                    changed = True
                    continue
            if i + 3 < n and (i + 1) not in targets and (i + 2) not in targets and (i + 3) not in targets:
                ins2, ins3, ins4 = code[i + 1], code[i + 2], code[i + 3]
                if rev.get(ins1.op, '') == 'MOVE' and rev.get(ins2.op, '') == 'MOVE' and rev.get(ins3.op, '') == 'MOVE' and rev.get(ins4.op, '') == 'CALL':
                    if ins1.a == ins4.a and ins2.a == ins4.a + 1 and ins3.a == ins4.a + 2 and ins4.b == 2 and ins4.c == 1 and ins1.b < 256 and ins1.a < 256:
                        dst_r = ins4.a
                        consumed = 4
                        if i + 4 < n and (i + 4) not in targets and rev.get(code[i + 4].op, '') == 'MOVE' and code[i + 4].b == ins4.a and code[i + 4].a < 256 and _dead_after(code, i + 5, ins4.a, targets):
                            dst_r = code[i + 4].a
                            consumed = 5
                        new_code.append(Instruction(opmap['CALL_2_R'][0], dst_r + (ins1.b << 8), ins2.b, ins3.b))
                        for k in range(1, consumed):
                            old_to_new[i + k] = len(new_code) - 1
                        i += consumed
                        changed = True
                        continue
            if i + 4 < n and (i + 1) not in targets and (i + 2) not in targets and (i + 3) not in targets and (i + 4) not in targets:
                ins2, ins3, ins4, ins5 = code[i + 1], code[i + 2], code[i + 3], code[i + 4]
                if rev.get(ins1.op, '') == 'MOVE' and rev.get(ins2.op, '') == 'MOVE' and rev.get(ins3.op, '') == 'MOVE' and rev.get(ins4.op, '') == 'MOVE' and rev.get(ins5.op, '') == 'CALL':
                    if ins1.a == ins5.a and ins2.a == ins5.a + 1 and ins3.a == ins5.a + 2 and ins4.a == ins5.a + 3 and ins5.b == 3 and ins5.c == 1 and ins1.b < 256 and ins1.a < 256 and ins2.b < 256 and ins3.b < 256:
                        dst_r = ins5.a
                        consumed = 5
                        if i + 5 < n and (i + 5) not in targets and rev.get(code[i + 5].op, '') == 'MOVE' and code[i + 5].b == ins5.a and code[i + 5].a < 256 and _dead_after(code, i + 6, ins5.a, targets):
                            dst_r = code[i + 5].a
                            consumed = 6
                        new_code.append(Instruction(opmap['CALL_3_R'][0], dst_r + (ins1.b << 8), ins2.b + (ins3.b << 8), ins4.b))
                        for k in range(1, consumed):
                            old_to_new[i + k] = len(new_code) - 1
                        i += consumed
                        changed = True
                        continue
                if rev.get(ins1.op, '') == 'JUMP_TRUE_NK' and rev.get(ins2.op, '') == 'LOAD_CONST' and rev.get(ins3.op, '') == 'MOVE' and rev.get(ins4.op, '') == 'JUMP' and rev.get(ins5.op, '') == 'MOVE':
                    if ins1.b == i + 4 and ins4.a == i + 5 and ins2.a == ins3.b and ins3.a == ins5.a and ins5.b == ins1.a and ins1.a != ins3.a:
                        new_code.append(Instruction(opmap['OR_K'][0], ins3.a, ins1.a, ins2.b))
                        for k in range(1, 5):
                            old_to_new[i + k] = len(new_code) - 1
                        i += 5
                        changed = True
                        continue
            if i + 1 < n and (i + 1) not in targets:
                ins2 = code[i + 1]
                n2 = rev.get(ins2.op, '')
                fused = None
                if n1 == 'MOVE' and n2 == 'CALL' and ins1.a == ins2.a + 1 and ins2.b == 1 and ins2.c == 1 and ins2.a < 256:
                    dst_r = ins2.a
                    consumed = 2
                    if i + 2 < n and (i + 2) not in targets and rev.get(code[i + 2].op, '') == 'MOVE' and code[i + 2].b == ins2.a and code[i + 2].a < 256 and _dead_after(code, i + 3, ins2.a, targets):
                        dst_r = code[i + 2].a
                        consumed = 3
                    fused = Instruction(opmap['CALL_1_R'][0], dst_r + (ins2.a << 8), ins1.b, 0)
                    new_code.append(fused)
                    for k in range(1, consumed):
                        old_to_new[i + k] = len(new_code) - 1
                    i += consumed
                    changed = True
                    continue
                if n1 == 'CALL' and ins1.b in (1, 2, 3) and ins1.c == 1 and ins1.a < 256:
                    dst_r = ins1.a
                    consumed = 1
                    if n2 == 'MOVE' and ins2.b == ins1.a and ins2.a < 256 and _dead_after(code, i + 2, ins1.a, targets):
                        dst_r = ins2.a
                        consumed = 2
                    if ins1.b == 1:
                        fused = Instruction(opmap['CALL_1_R'][0], dst_r + (ins1.a << 8), ins1.a + 1, 0)
                    elif ins1.b == 2:
                        fused = Instruction(opmap['CALL_2_R'][0], dst_r + (ins1.a << 8), ins1.a + 1, ins1.a + 2)
                    else:
                        fused = Instruction(opmap['CALL_3_R'][0], dst_r + (ins1.a << 8), (ins1.a + 1) + ((ins1.a + 2) << 8), ins1.a + 3)
                    new_code.append(fused)
                    if consumed == 2:
                        old_to_new[i + 1] = len(new_code) - 1
                    i += consumed
                    changed = True
                    continue
                if n1 == 'TFOR_CALL' and n2 == 'TFOR_LOOP':
                    fused = Instruction(opmap['TFOR_CALL_LOOP'][0], ins1.a, ins2.b, ins1.c)
                elif n1 == 'LOAD_CONST' and n2 == 'SET_TABLE' and ins1.a == ins2.b and ins1.a != ins2.a and ins1.a != ins2.c and _dead_after(code, i + 2, ins1.a, targets):
                    fused = Instruction(opmap['SET_FIELD'][0], ins2.a, ins1.b, ins2.c)
                elif n1 == 'CALL' and n2 == 'RETURN' and ins1.a == ins2.a and ins1.c == 1 and ins2.b == 1:
                    fused = Instruction(opmap['TAIL_CALL_1'][0], ins1.a, ins1.b, 0)
                elif n1 == 'MOD_K' and n2 == 'RETURN' and ins1.a == ins2.a and ins2.b == 1:
                    fused = Instruction(opmap['MOD_K_RET'][0], ins1.b, ins1.c, 0)
                elif n1 == 'MUL' and n2 == 'ADD' and ins1.b < 256 and ins1.c < 256 and (ins1.a == ins2.b or ins1.a == ins2.c):
                    other = ins2.c if ins1.a == ins2.b else ins2.b
                    if other != ins1.a and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                        fused = Instruction(opmap['MUL_ADD'][0], ins2.a, ins1.b + (ins1.c << 8), other)
                elif n1 == 'ADD' and n2 == 'MOD_K' and ins1.a == ins2.b and ins1.b < 256 and ins1.c < 256 and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                    fused = Instruction(opmap['ADD_MOD_K'][0], ins2.a, ins1.b + (ins1.c << 8), ins2.c)
                elif n1 == 'MUL' and n2 == 'MOD_K' and ins1.a == ins2.b and ins1.b < 256 and ins1.c < 256 and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                    fused = Instruction(opmap['MUL_MOD_K'][0], ins2.a, ins1.b + (ins1.c << 8), ins2.c)
                elif n1 == 'MUL' and n2 == 'ADD_K' and ins1.a == ins2.b and ins1.b < 256 and ins1.c < 256 and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                    fused = Instruction(opmap['MUL_ADD_K'][0], ins2.a, ins1.b + (ins1.c << 8), ins2.c)
                elif n1 == 'ADD_K' and n2 == 'MUL' and (ins1.a == ins2.b or ins1.a == ins2.c):
                    other = ins2.c if ins1.a == ins2.b else ins2.b
                    if other != ins1.a and ins1.b < 256 and other < 256 and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                        fused = Instruction(opmap['ADD_K_MUL'][0], ins2.a, ins1.b + (other << 8), ins1.c)
                elif n1 == 'MUL_K' and n2 == 'ADD' and (ins1.a == ins2.b or ins1.a == ins2.c):
                    other = ins2.c if ins1.a == ins2.b else ins2.b
                    if other != ins1.a and ins1.b < 256 and other < 256 and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                        fused = Instruction(opmap['MUL_K_ADD'][0], ins2.a, ins1.b + (other << 8), ins1.c)
                elif n1 == 'LOAD_UPVAL' and n2 == 'MOD' and ins1.a == ins2.c and ins1.a != ins2.b and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                    fused = Instruction(opmap['MOD_U'][0], ins2.a, ins2.b, ins1.b)
                elif n1 == 'ADD' and n2 == 'MOD_U' and ins1.a == ins2.b and ins1.b < 256 and ins1.c < 256 and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                    fused = Instruction(opmap['ADD_MOD_U'][0], ins2.a, ins1.b + (ins1.c << 8), ins2.c)
                elif n1 == 'MUL' and n2 == 'MOD_U' and ins1.a == ins2.b and ins1.b < 256 and ins1.c < 256 and (ins1.a == ins2.a or _dead_after(code, i + 2, ins1.a, targets)):
                    fused = Instruction(opmap['MUL_MOD_U'][0], ins2.a, ins1.b + (ins1.c << 8), ins2.c)
                if fused is not None:
                    new_code.append(fused)
                    old_to_new[i + 1] = len(new_code) - 1
                    i += 2
                    changed = True
                    continue
            new_code.append(ins1)
            i += 1
        old_to_new[n] = len(new_code)
        if not changed:
            break
        for ins in new_code:
            nm = rev.get(ins.op, '')
            if nm in jmp_a and ins.a is not None and 0 <= ins.a <= n:
                ins.a = old_to_new[ins.a]
            elif nm in jmp_b and ins.b is not None and 0 <= ins.b <= n:
                ins.b = old_to_new[ins.b]
        proto.instructions = new_code
    for cp in proto.protos:
        _peephole_proto(cp, opmap)


def _synthesize_macros(root_proto, opmap, rng, max_macros=90):
    rev = {}
    for name, vals in opmap.items():
        for v in (vals if isinstance(vals, list) else [vals]):
            rev[v] = name
    jmp_a = {'JUMP'}
    jmp_b = {'JUMP_FALSE', 'JUMP_TRUE', 'JUMP_FALSE_NK', 'JUMP_TRUE_NK',
             'JFALSE_EQ_K', 'JFALSE_NE_K', 'JFALSE_LT_K', 'JFALSE_LE_K', 'JFALSE_GT_K', 'JFALSE_GE_K',
             'JFALSE_GT_U', 'JFALSE_LT_U', 'JFALSE_EQ_U',
             'FOR_PREP', 'FOR_LOOP', 'FOR_LOOP_1', 'TFOR_LOOP', 'TFOR_CALL_LOOP'}
    macro_safe = {
        'LOAD_CONST', 'LOAD_UPVAL', 'SET_UPVAL', 'LOAD_GLOBAL', 'MOVE', 'NEW_TABLE',
        'GET_TABLE', 'SET_TABLE', 'GET_FIELD', 'SET_FIELD', 'SET_LIST',
        'ADD', 'SUB', 'MUL', 'DIV', 'MOD', 'POW', 'CONCAT', 'IDIV', 'BAND', 'BOR', 'BXOR', 'SHL', 'SHR',
        'ADD_K', 'SUB_K', 'MUL_K', 'DIV_K', 'MOD_K',
        'UNM', 'LEN', 'NOT', 'BNOT',
        'MUL_ADD', 'ADD_MOD_K', 'MUL_MOD_K', 'MUL_ADD_K', 'ADD_K_MUL', 'MUL_K_ADD',
        'MOD_U', 'ADD_MOD_U', 'MUL_MOD_U', 'OR_K', 'CALL_1_R', 'CALL_2_R', 'CALL_3_R',
    }
    if_ops = {'JUMP_FALSE', 'JUMP_TRUE', 'JUMP_FALSE_NK', 'JUMP_TRUE_NK',
              'JFALSE_EQ_K', 'JFALSE_NE_K', 'JFALSE_LT_K', 'JFALSE_LE_K', 'JFALSE_GT_K', 'JFALSE_GE_K',
              'JFALSE_GT_U', 'JFALSE_LT_U', 'JFALSE_EQ_U'}

    def _try_match_if(code, idx, n, targets, depth=0):
        if depth > 1 or idx >= n:
            return None
        ins = code[idx]
        nm = rev.get(ins.op, '')
        if nm not in if_ops or ins.b is None:
            return None
        else_pc = ins.b
        if else_pc <= idx + 1 or else_pc > n or else_pc - idx > 20:
            return None
        has_else = (else_pc < n and rev.get(code[else_pc - 1].op, '') == 'JUMP' and code[else_pc - 1].a is not None and code[else_pc - 1].a > else_pc and code[else_pc - 1].a - else_pc <= 20)
        if has_else:
            end_pc = code[else_pc - 1].a
            then_end = else_pc - 1
            for k in range(idx + 1, then_end):
                if k in targets or rev.get(code[k].op, '') not in macro_safe:
                    return None
            for k in range(else_pc, end_pc):
                if (k != else_pc and k in targets) or rev.get(code[k].op, '') not in macro_safe:
                    return None
            return (end_pc, ('IF_ELSE', nm, ins.a, ins.c, code[idx+1:then_end], code[else_pc:end_pc]))
        else:
            for k in range(idx + 1, else_pc):
                if k in targets or rev.get(code[k].op, '') not in macro_safe:
                    return None
            return (else_pc, ('IF_THEN', nm, ins.a, ins.c, code[idx+1:else_pc]))

    def _ins_reads(ins):
        nm = rev.get(ins.op, '')
        a, b, c = ins.a, ins.b, ins.c
        if nm in ('ADD','SUB','MUL','DIV','MOD','POW','CONCAT','IDIV','AND','OR','BAND','BOR','BXOR','SHL','SHR','EQ','NE','LT','LE','GT','GE','GET_TABLE'):
            return (b, c)
        if nm == 'SET_TABLE':
            return (a, b, c)
        if nm in ('SET_FIELD', 'SET_LIST'):
            return (a, c)
        if nm in ('GET_FIELD','ADD_K','SUB_K','MUL_K','DIV_K','MOD_K','EQ_K','NE_K','LT_K','LE_K','GT_K','GE_K','MOD_U','OR_K','MOVE','DUP','UNM','LEN','NOT','BNOT'):
            return (b,)
        if nm in ('MUL_ADD',):
            return (b & 255, b >> 8, c)
        if nm in ('ADD_MOD_K','MUL_MOD_K','MUL_ADD_K','ADD_K_MUL','MUL_K_ADD','ADD_MOD_U','MUL_MOD_U'):
            return (b & 255, b >> 8)
        if nm in ('SET_GLOBAL','SET_UPVAL'):
            return (b,)
        if nm in ('JUMP_FALSE','JUMP_TRUE','JUMP_FALSE_NK','JUMP_TRUE_NK','JFALSE_EQ_K','JFALSE_NE_K','JFALSE_LT_K','JFALSE_LE_K','JFALSE_GT_K','JFALSE_GE_K','JFALSE_GT_U','JFALSE_LT_U','JFALSE_EQ_U','JUMP_REG','MOD_K_RET'):
            return (a,)
        if nm == 'FOR_PREP':
            return (a, a+1, a+2)
        if nm in ('FOR_LOOP','FOR_LOOP_1'):
            return (a+1, a+2, a+3)
        if nm in ('TFOR_CALL','TFOR_CALL_LOOP'):
            return (a, a+1, a+2)
        if nm == 'TFOR_LOOP':
            return (a,)
        if nm == 'CALL':
            if b == 255:
                return range(a, a + 16)
            return range(a, a + b + 1)
        if nm == 'CALL_METHOD':
            rc = c - 256 if c >= 256 else c
            if rc == 255:
                return range(a, a + 16)
            return range(a, a + rc + 1)
        if nm == 'TAIL_CALL_1':
            if b == 255:
                return range(a, a + 16)
            return range(a, a + b + 1)
        if nm == 'CALL_1_R':
            return (a >> 8, b)
        if nm == 'CALL_2_R':
            return (a >> 8, b, c)
        if nm == 'CALL_3_R':
            return (a >> 8, b & 255, b >> 8, c)
        if nm == 'RETURN':
            if b == 255:
                return range(a, a + 16)
            return range(a, a + b)
        if nm == 'SET_LIST_MULTI':
            return range(a, a + 16)
        return ()

    used_bytes = set(v for vals in opmap.values() for v in vals)
    free_bytes = [x for x in range(1, 240) if x not in used_bytes]
    if rng is not None:
        rng.shuffle(free_bytes)
    avail = max(0, len(free_bytes) - 18)
    limit = min(max_macros, avail)
    if limit <= 0:
        return {}
    limit_pass1 = max(1, limit - 16)

    protos = []
    def collect(p):
        protos.append(p)
        for cp in p.protos:
            collect(cp)
    collect(root_proto)

    candidates = []
    for p in protos:
        code = p.instructions
        n = len(code)
        if n < 2:
            continue
        targets = set()
        loop_spans = []
        for idx, ins in enumerate(code):
            nm = rev.get(ins.op, '')
            if nm in jmp_a and ins.a is not None:
                targets.add(ins.a)
                if ins.a <= idx:
                    loop_spans.append((ins.a, idx))
            elif nm in jmp_b and ins.b is not None:
                targets.add(ins.b)
                if ins.b <= idx:
                    loop_spans.append((ins.b, idx))
        cap_regs = set()
        for cp in p.protos:
            for knd, uidx in cp.upvals:
                if knd == 0:
                    cap_regs.add(uidx)
        i = 0
        while i < n:
            items = []
            start = i
            j = i
            while j < n and len(items) < 20:
                if j > start and j in targets:
                    break
                nm_j = rev.get(code[j].op, '')
                if nm_j in macro_safe:
                    items.append(('OP', nm_j, code[j].a, code[j].b, code[j].c))
                    j += 1
                    continue
                m_if = _try_match_if(code, j, n, targets)
                if m_if is not None:
                    end_if, if_node = m_if
                    kind_if = if_node[0]
                    if kind_if == 'IF_THEN':
                        _, inm, ia, ic, t_ins = if_node
                        t_run = tuple((rev[x.op], x.a, x.b, x.c) for x in t_ins)
                        items.append(('IF_THEN', inm, ia, ic, t_run))
                    else:
                        _, inm, ia, ic, t_ins, e_ins = if_node
                        t_run = tuple((rev[x.op], x.a, x.b, x.c) for x in t_ins)
                        e_run = tuple((rev[x.op], x.a, x.b, x.c) for x in e_ins)
                        items.append(('IF_ELSE', inm, ia, ic, t_run, e_run))
                    j = end_if
                    continue
                break
            is_ret = False
            if j < n and j not in targets and len(items) >= 1:
                jnm = rev.get(code[j].op, '')
                if (jnm == 'RETURN' and code[j].b == 1) or jnm == 'MOD_K_RET':
                    items.append(('OP', jnm, code[j].a, code[j].b, code[j].c))
                    j += 1
                    is_ret = True
            if j - start >= 2:
                in_loop = any(lo <= start and j - 1 <= hi for lo, hi in loop_spans)
                score = (j - start - 1) * (12 if in_loop else 1) + (5 if is_ret else 0)
                candidates.append((score, p, start, j, is_ret, cap_regs, tuple(items)))
                i = j
            else:
                i = start + 1

    candidates.sort(key=lambda x: -x[0])
    chosen_by_proto = {}
    macro_defs = {}
    m_idx = 0
    for score, p, start, end, is_ret, cap_regs, items in candidates:
        if m_idx >= limit_pass1:
            break
        code = p.instructions
        if is_ret:
            live_out = set(cap_regs)
        else:
            live_out = set(cap_regs)
            for k in range(len(code)):
                if start <= k < end:
                    continue
                for r in _ins_reads(code[k]):
                    live_out.add(r)
        m_name = f"MACRO_RET_{m_idx}" if is_ret else f"MACRO_{m_idx}"
        m_byte = free_bytes[m_idx]
        m_idx += 1
        opmap[m_name] = [m_byte]
        macro_defs[m_name] = (items, live_out)
        chosen_by_proto.setdefault(id(p), []).append((start, end, m_byte))

    for p in protos:
        spans = chosen_by_proto.get(id(p))
        if not spans:
            continue
        spans.sort(key=lambda x: x[0])
        code = p.instructions
        n = len(code)
        new_code = []
        old_to_new = [0] * (n + 1)
        si = 0
        i = 0
        while i < n:
            old_to_new[i] = len(new_code)
            if si < len(spans) and i == spans[si][0]:
                st, en, mb = spans[si]
                new_code.append(Instruction(mb, 0))
                for k in range(st + 1, en):
                    old_to_new[k] = len(new_code) - 1
                i = en
                si += 1
            else:
                new_code.append(code[i])
                i += 1
        old_to_new[n] = len(new_code)
        for ins in new_code:
            nm = rev.get(ins.op, '')
            if nm in jmp_a and ins.a is not None and 0 <= ins.a <= n:
                ins.a = old_to_new[ins.a]
            elif nm in jmp_b and ins.b is not None and 0 <= ins.b <= n:
                ins.b = old_to_new[ins.b]
        p.instructions = new_code

    for p in protos:
        if m_idx >= limit:
            break
        code = p.instructions
        n = len(code)
        if n < 3:
            continue
        tcounts = {}
        for ins in code:
            nm = rev.get(ins.op, '')
            if nm in jmp_a and ins.a is not None:
                tcounts[ins.a] = tcounts.get(ins.a, 0) + 1
            elif nm in jmp_b and ins.b is not None:
                tcounts[ins.b] = tcounts.get(ins.b, 0) + 1
        new_code = []
        old_to_new = [0] * (n + 1)
        i = 0
        changed_l = False
        while i < n:
            old_to_new[i] = len(new_code)
            if m_idx < limit and i + 2 < n:
                i0, i1, i2 = code[i], code[i + 1], code[i + 2]
                n0 = rev.get(i0.op, '')
                n1 = next((k for k, v in opmap.items() if k.startswith('MACRO_') and not k.startswith('MACRO_RET_') and v[0] == i1.op), None)
                n2 = rev.get(i2.op, '')
                if n0 == 'FOR_PREP' and n1 is not None and n2 == 'FOR_LOOP_1' and i0.a == i2.a and i0.b == i + 3 and i2.b == i + 1 and tcounts.get(i + 1, 0) == 1 and tcounts.get(i + 2, 0) == 0:
                    body_items, body_live = macro_defs[n1]
                    loop_live = set(body_live)
                    for it in body_items:
                        if it[0] == 'OP':
                            for rr in _ins_reads(Instruction(opmap.get(it[1], [0])[0], it[2], it[3], it[4])):
                                loop_live.add(rr)
                        else:
                            loop_live.update(range(64))
                    m_name = f"MACRO_LP_{m_idx}"
                    m_byte = free_bytes[m_idx]
                    m_idx += 1
                    opmap[m_name] = [m_byte]
                    macro_defs[m_name] = ((('FOR_1', i0.a, body_items, loop_live),), loop_live)
                    new_code.append(Instruction(m_byte, 0))
                    old_to_new[i + 1] = len(new_code) - 1
                    old_to_new[i + 2] = len(new_code) - 1
                    i += 3
                    changed_l = True
                    continue
                if n0 == 'TFOR_CALL_LOOP' and n1 is not None and n2 == 'JUMP' and i0.c in (1, 2) and i0.b == i + 3 and i2.a == i and tcounts.get(i + 1, 0) == 0 and tcounts.get(i + 2, 0) == 0:
                    body_items, body_live = macro_defs[n1]
                    loop_live = set(body_live)
                    for it in body_items:
                        if it[0] == 'OP':
                            for rr in _ins_reads(Instruction(opmap.get(it[1], [0])[0], it[2], it[3], it[4])):
                                loop_live.add(rr)
                        else:
                            loop_live.update(range(64))
                    m_name = f"MACRO_LP_{m_idx}"
                    m_byte = free_bytes[m_idx]
                    m_idx += 1
                    opmap[m_name] = [m_byte]
                    macro_defs[m_name] = ((('TFOR', i0.a, i0.c, body_items, loop_live),), loop_live)
                    new_code.append(Instruction(m_byte, 0))
                    old_to_new[i + 1] = len(new_code) - 1
                    old_to_new[i + 2] = len(new_code) - 1
                    i += 3
                    changed_l = True
                    continue
            new_code.append(code[i])
            i += 1
        if changed_l:
            old_to_new[n] = len(new_code)
            for ins in new_code:
                nm = rev.get(ins.op, '')
                if nm in jmp_a and ins.a is not None and 0 <= ins.a <= n:
                    ins.a = old_to_new[ins.a]
                elif nm in jmp_b and ins.b is not None and 0 <= ins.b <= n:
                    ins.b = old_to_new[ins.b]
            p.instructions = new_code

    return macro_defs


def _build_macro_body(macro_entry, G, S, consts_v, ubox_v, env_v, band_v, rshift_v, use_buf, N, rel_vr="", call_ctx=None):
    items, live_out = macro_entry
    write_ops = {'LOAD_CONST','LOAD_UPVAL','LOAD_GLOBAL','MOVE','NEW_TABLE','GET_TABLE','GET_FIELD',
                 'ADD','SUB','MUL','DIV','MOD','POW','CONCAT','IDIV','BAND','BOR','BXOR','SHL','SHR',
                 'ADD_K','SUB_K','MUL_K','DIV_K','MOD_K','UNM','LEN','NOT','BNOT','OR_K',
                 'MUL_ADD','ADD_MOD_K','MUL_MOD_K','MUL_ADD_K','ADD_K_MUL','MUL_K_ADD','MOD_U','ADD_MOD_U','MUL_MOD_U'}
    bin_sym = {
        'ADD': '+', 'SUB': '-', 'MUL': '*', 'DIV': '/', 'MOD': '%', 'POW': '^', 'CONCAT': '..',
    }
    bit_fn = {
        'BAND': 'bit32.band', 'BOR': 'bit32.bor', 'BXOR': 'bit32.bxor',
        'SHL': 'bit32.lshift', 'SHR': 'bit32.rshift',
    }
    k_sym = {'ADD_K': '+', 'SUB_K': '-', 'MUL_K': '*', 'DIV_K': '/', 'MOD_K': '%'}

    def _cond_expr(inm, ia, ic, R_fn):
        if inm in ('JUMP_FALSE', 'JUMP_FALSE_NK'):
            return R_fn(ia)
        if inm in ('JUMP_TRUE', 'JUMP_TRUE_NK'):
            return f"not {R_fn(ia)}"
        if inm == 'JFALSE_EQ_K':
            return f"{R_fn(ia)}=={consts_v}[{ic}+1]"
        if inm == 'JFALSE_NE_K':
            return f"{R_fn(ia)}~={consts_v}[{ic}+1]"
        if inm == 'JFALSE_LT_K':
            return f"{R_fn(ia)}<{consts_v}[{ic}+1]"
        if inm == 'JFALSE_LE_K':
            return f"{R_fn(ia)}<={consts_v}[{ic}+1]"
        if inm == 'JFALSE_GT_K':
            return f"{R_fn(ia)}>{consts_v}[{ic}+1]"
        if inm == 'JFALSE_GE_K':
            return f"{R_fn(ia)}>={consts_v}[{ic}+1]"
        if inm == 'JFALSE_GT_U':
            return f"{R_fn(ia)}>{ubox_v}[{ic}].v"
        if inm == 'JFALSE_LT_U':
            return f"{R_fn(ia)}<{ubox_v}[{ic}].v"
        if inm == 'JFALSE_EQ_U':
            return f"{R_fn(ia)}=={ubox_v}[{ic}].v"
        return "false"

    def _emit_flat(ops_list, must_write, cache, is_top=False):
        last_write = {}
        if is_top:
            for idx_op, it in enumerate(ops_list):
                if it[0] == 'OP':
                    _, nm, a, b, c = it
                    if nm in write_ops:
                        last_write[a] = idx_op
                    elif nm in ('CALL_1_R', 'CALL_2_R', 'CALL_3_R'):
                        last_write[a & 255] = idx_op
        parts = []
        written_regs = set()
        def R(r):
            if r in cache:
                return cache[r]
            lv = N()
            parts.append(f"local {lv}={G(r)} ")
            cache[r] = lv
            return lv
        def W(r, expr, idx_op):
            lv = N()
            parts.append(f"local {lv}={expr} ")
            written_regs.add(r)
            if not is_top or (r in must_write and last_write.get(r) == idx_op):
                if r in must_write:
                    parts.append(S(r, lv))
            cache[r] = lv

        for idx_op, it in enumerate(ops_list):
            if it[0] == 'FOR_1':
                _, fa, fbody, flive = it
                iv_v, lim_v, st_v, loop_v = N(), N(), N(), N()
                b_str, _ = _emit_flat(fbody, flive, {}, is_top=True)
                parts.append(
                    f"local {iv_v}={G(fa)} local {lim_v}={G(f'{fa}+1')} local {st_v}={G(f'{fa}+2')} "
                    f"if ({st_v}>0 and {iv_v}<={lim_v}) or ({st_v}<0 and {iv_v}>={lim_v}) then "
                    f"for {loop_v}={iv_v},{lim_v} do {S(f'{fa}+3', loop_v)}{b_str}end end "
                )
                cache.clear()
                continue
            if it[0] == 'TFOR':
                _, ta, tc, tbody, tlive = it
                itf_v, stt_v, ctl_v, r1_v, r2_v, mt_v = N(), N(), N(), N(), N(), N()
                b_str, _ = _emit_flat(tbody, tlive, {}, is_top=True)
                parts.append(
                    f"local {itf_v}={G(ta)} local {stt_v}={G(f'{ta}+1')} local {ctl_v}={G(f'{ta}+2')} "
                    f"if type({itf_v})~='function' then local {mt_v}=getmetatable({itf_v}) "
                    f"if type({mt_v})=='table' and type({mt_v}.__iter)=='function' then {itf_v},{stt_v},{ctl_v}={mt_v}.__iter({itf_v}) "
                    f"elseif type({itf_v})=='table' then {itf_v},{stt_v},{ctl_v}=next,{itf_v},nil end "
                    f"{S(ta, itf_v)}{S(f'{ta}+1', stt_v)}{S(f'{ta}+2', ctl_v)}end "
                )
                if tc == 1:
                    parts.append(
                        f"while true do local {r1_v}={itf_v}({stt_v},{ctl_v}) "
                        f"if {r1_v}==nil then break end {ctl_v}={r1_v} "
                        f"{S(f'{ta}+3', r1_v)}{b_str}end {S(f'{ta}+2', 'nil')}"
                    )
                else:
                    parts.append(
                        f"while true do local {r1_v},{r2_v}={itf_v}({stt_v},{ctl_v}) "
                        f"if {r1_v}==nil then break end {ctl_v}={r1_v} "
                        f"{S(f'{ta}+4', r2_v)}{S(f'{ta}+3', r1_v)}{b_str}end {S(f'{ta}+2', 'nil')}"
                    )
                cache.clear()
                continue
            if it[0] != 'OP':
                kind_if = it[0]
                inm, ia, ic = it[1], it[2], it[3]
                cond_s = _cond_expr(inm, ia, ic, R)
                later_reads = set(must_write)
                for rem in ops_list[idx_op + 1:]:
                    if rem[0] == 'OP':
                        _, rnm, ra, rb, rc = rem
                        for rr in (ra, rb, rc):
                            if rr is not None:
                                later_reads.add(rr)
                                later_reads.add(rr & 255)
                                later_reads.add(rr >> 8)
                    else:
                        later_reads.update(range(64))
                        break
                t_ops = [('OP', *x) for x in it[4]]
                t_parts, t_wr = _emit_flat(t_ops, later_reads, dict(cache), is_top=False)
                e_wr = set()
                e_parts = ""
                if kind_if == 'IF_ELSE':
                    e_ops = [('OP', *x) for x in it[5]]
                    e_parts, e_wr = _emit_flat(e_ops, later_reads, dict(cache), is_top=False)
                for wr in (t_wr | e_wr):
                    if wr in cache and wr in later_reads:
                        parts.append(S(wr, cache[wr]))
                parts.append(f"if {cond_s} then {t_parts}")
                written_regs.update(t_wr)
                if kind_if == 'IF_ELSE':
                    parts.append(f"else {e_parts}")
                    written_regs.update(e_wr)
                parts.append("end ")
                for wr in (t_wr | e_wr):
                    cache.pop(wr, None)
                continue

            _, nm, a, b, c = it
            if nm == 'LOAD_CONST':
                W(a, f"{consts_v}[{b}+1]", idx_op)
            elif nm == 'LOAD_UPVAL':
                W(a, f"{ubox_v}[{b}].v", idx_op)
            elif nm == 'SET_UPVAL':
                parts.append(f"{ubox_v}[{a}].v={R(b)} ")
                cache.clear()
            elif nm == 'LOAD_GLOBAL':
                W(a, f"{env_v}[{consts_v}[{b}+1]]", idx_op)
            elif nm == 'MOVE':
                W(a, R(b), idx_op)
            elif nm == 'NEW_TABLE':
                W(a, "{}", idx_op)
            elif nm == 'GET_TABLE':
                W(a, f"{R(b)}[{R(c)}]", idx_op)
            elif nm == 'SET_TABLE':
                parts.append(f"{R(a)}[{R(b)}]={R(c)} ")
            elif nm == 'GET_FIELD':
                W(a, f"{R(b)}[{consts_v}[{c}+1]]", idx_op)
            elif nm == 'SET_FIELD':
                parts.append(f"{R(a)}[{consts_v}[{b}+1]]={R(c)} ")
            elif nm == 'SET_LIST':
                parts.append(f"{R(a)}[{consts_v}[{b}+1]]={R(c)} ")
            elif nm in bin_sym:
                W(a, f"{R(b)}{bin_sym[nm]}{R(c)}", idx_op)
            elif nm == 'IDIV':
                W(a, f"({R(b)}//{R(c)})", idx_op)
            elif nm in bit_fn:
                W(a, f"{bit_fn[nm]}({R(b)},{R(c)})", idx_op)
            elif nm in k_sym:
                W(a, f"{R(b)}{k_sym[nm]}{consts_v}[{c}+1]", idx_op)
            elif nm == 'UNM':
                W(a, f"-{R(b)}", idx_op)
            elif nm == 'LEN':
                W(a, f"#{R(b)}", idx_op)
            elif nm == 'NOT':
                W(a, f"not {R(b)}", idx_op)
            elif nm == 'BNOT':
                W(a, f"bit32.bnot({R(b)})", idx_op)
            elif nm == 'MUL_ADD':
                W(a, f"{R(b & 255)}*{R(b >> 8)}+{R(c)}", idx_op)
            elif nm == 'ADD_MOD_K':
                W(a, f"({R(b & 255)}+{R(b >> 8)})%{consts_v}[{c}+1]", idx_op)
            elif nm == 'MUL_MOD_K':
                W(a, f"({R(b & 255)}*{R(b >> 8)})%{consts_v}[{c}+1]", idx_op)
            elif nm == 'MUL_ADD_K':
                W(a, f"{R(b & 255)}*{R(b >> 8)}+{consts_v}[{c}+1]", idx_op)
            elif nm == 'ADD_K_MUL':
                W(a, f"({R(b & 255)}+{consts_v}[{c}+1])*{R(b >> 8)}", idx_op)
            elif nm == 'MUL_K_ADD':
                W(a, f"{R(b & 255)}*{consts_v}[{c}+1]+{R(b >> 8)}", idx_op)
            elif nm == 'MOD_U':
                W(a, f"{R(b)}%{ubox_v}[{c}].v", idx_op)
            elif nm == 'ADD_MOD_U':
                W(a, f"({R(b & 255)}+{R(b >> 8)})%{ubox_v}[{c}].v", idx_op)
            elif nm == 'MUL_MOD_U':
                W(a, f"({R(b & 255)}*{R(b >> 8)})%{ubox_v}[{c}].v", idx_op)
            elif nm == 'OR_K':
                W(a, f"({R(b)} or {consts_v}[{c}+1])", idx_op)
            elif nm in ('CALL_1_R', 'CALL_2_R', 'CALL_3_R'):
                dst_r = a & 255
                fn_r = a >> 8
                fn_lv = R(fn_r)
                if nm == 'CALL_1_R':
                    args_str = R(b)
                elif nm == 'CALL_2_R':
                    args_str = f"{R(b)},{R(c)}"
                else:
                    args_str = f"{R(b & 255)},{R(b >> 8)},{R(c)}"
                res_lv = N()
                if call_ctx and call_ctx.get('use_fast'):
                    mcp_v = N()
                    parts.append(
                        f"local {res_lv} local {mcp_v}={call_ctx['vmcp']}[{fn_lv}] "
                        f"if {mcp_v} and not {mcp_v}.{call_ctx['f_va']} and {mcp_v}.{call_ctx['f_pr']}<=4 then "
                        f"{res_lv}=(if {mcp_v}.{call_ctx['f_hascaps']} then {call_ctx['exec_v']} else {call_ctx['exec_nc_v']})({mcp_v},{call_ctx['vmub']}[{fn_lv}],{args_str}) "
                        f"else {res_lv}={fn_lv}({args_str}) end "
                    )
                else:
                    parts.append(f"local {res_lv}={fn_lv}({args_str}) ")
                written_regs.add(dst_r)
                if not is_top or (dst_r in must_write and last_write.get(dst_r) == idx_op):
                    if dst_r in must_write:
                        parts.append(S(dst_r, res_lv))
                cache[dst_r] = res_lv
            elif nm == 'RETURN':
                parts.append(f"{rel_vr}return {R(a)} ")
            elif nm == 'MOD_K_RET':
                parts.append(f"{rel_vr}return {R(a)}%{consts_v}[{b}+1] ")
        return "".join(parts), written_regs

    body_str, _ = _emit_flat(items, live_out, {}, is_top=True)
    return body_str


def try_compile_vm(source, rng=None, debug=False, target="luau", cff_mode="full", **kwargs):
    try:
        is_fast = kwargs.get('fast_vm', False)
        opmap = make_opmap(fast_vm=is_fast)
        _patch_global_ops(opmap)
        tokens = tokenize(source, target=target)
        parser = Parser(tokens)
        ast = parser.parse()
        compiler = Compiler()
        compiler.compile_chunk(ast)
        macro_defs = {}
        if is_fast:
            _peephole_proto(compiler.proto, opmap)
            macro_defs = _synthesize_macros(compiler.proto, opmap, rng)
            if macro_defs:
                _patch_global_ops(opmap)
        if rng is not None and cff_mode != "none":
            from bytecode_cff import flatten_bytecode, flatten_bytecode_full
            if cff_mode == "legacy":
                flatten_bytecode(compiler.proto, rng, opmap)
            else:
                flatten_bytecode_full(compiler.proto, rng, opmap, target, skip_loops=is_fast)
        bytecode_mltn = compiler.serialize(opmap=opmap)
        if macro_defs:
            opmap['__macros__'] = macro_defs
        return bytecode_mltn, opmap, "mltn"
    except Exception as e:
        if debug:
            import traceback
            traceback.print_exc()
        return None


def _patch_global_ops(opmap):
    g = globals()
    for name, values in opmap.items():
        g['OP_' + name] = values
    all_values = flatten_op_values(opmap)
    marker, dict_marker = mltn.pick_two_markers(all_values)
    g['REPEAT_MARKER'] = marker
    g['DICT_MARKER'] = dict_marker
    field_dict_marker = mld.pick_field_dict_marker(
        all_values + [marker, dict_marker]
    )
    g['FIELD_DICT_MARKER'] = field_dict_marker


def _get_vm_dialect_prims(target, gen_name_fn):
    N = gen_name_fn
    is_native_ops = target in ("lua53", "lua54", "lua55", "fivem")
    is_luajit = target in ("luajit", "glua")
    is_lua51 = (target == "lua51")

    bitlib_v = N()
    band_v = N()
    bor_v = N()
    bxor_v = N()
    bnot_v = N()
    lshift_v = N()
    rshift_v = N()
    unpack_v = N()
    pack_v = N()

    if is_native_ops:
        prologue = (
            f"local {unpack_v}=table.unpack "
            f"local {pack_v}=table.pack "
        )
        def band_e(a, b): return f"(({a})&({b}))"
        def bor_e(a, b): return f"(({a})|({b}))"
        def bxor_e(a, b): return f"(({a})~({b}))"
        def bnot_e(a): return f"((~({a}))&4294967295)"
        def lshift_e(a, b): return f"((({a})<<({b}))&4294967295)"
        def rshift_e(a, b): return f"(((({a})&4294967295)>>({b}))&4294967295)"
        def idiv_e(a, b): return f"(({a})//({b}))"
    elif is_luajit:
        prologue = (
            f"local {bitlib_v}=bit "
            f"local {band_v},{bor_v},{bxor_v},{bnot_v},{lshift_v},{rshift_v}={bitlib_v}.band,{bitlib_v}.bor,{bitlib_v}.bxor,{bitlib_v}.bnot,{bitlib_v}.lshift,{bitlib_v}.rshift "
            f"local {unpack_v}=unpack "
            f"local function {pack_v}(...) return {{n=select('#',...),...}} end "
        )
        def band_e(a, b): return f"{band_v}({a},{b})"
        def bor_e(a, b): return f"{bor_v}({a},{b})"
        def bxor_e(a, b): return f"{bxor_v}({a},{b})"
        def bnot_e(a): return f"{bnot_v}({a})"
        def lshift_e(a, b): return f"{lshift_v}({a},{b})"
        def rshift_e(a, b): return f"{rshift_v}({a},{b})"
        def idiv_e(a, b): return f"math.floor(({a})/({b}))"
    elif is_lua51:
        prologue = (
            f"local {unpack_v}=unpack "
            f"local function {pack_v}(...) return {{n=select('#',...),...}} end "
            f"local function {band_v}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 and b>0 do if a%2==1 and b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bor_v}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 or b>0 do if a%2==1 or b%2==1 then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bxor_v}(a,b) local r,m=0,1 a,b=a%4294967296,b%4294967296 while a>0 or b>0 do local ra,rb=a%2,b%2 if ra~=rb then r=r+m end a,b=math.floor(a/2),math.floor(b/2) m=m*2 end return r end "
            f"local function {bnot_v}(a) return 4294967295-(a%4294967296) end "
            f"local function {lshift_v}(a,b) return ((a%4294967296)*(2^b))%4294967296 end "
            f"local function {rshift_v}(a,b) return math.floor((a%4294967296)/(2^b)) end "
        )
        def band_e(a, b): return f"{band_v}({a},{b})"
        def bor_e(a, b): return f"{bor_v}({a},{b})"
        def bxor_e(a, b): return f"{bxor_v}({a},{b})"
        def bnot_e(a): return f"{bnot_v}({a})"
        def lshift_e(a, b): return f"{lshift_v}({a},{b})"
        def rshift_e(a, b): return f"{rshift_v}({a},{b})"
        def idiv_e(a, b): return f"math.floor(({a})/({b}))"
    else:
        prologue = (
            f"local {bitlib_v}=bit32 "
            f"local {band_v},{bor_v},{bxor_v},{bnot_v},{lshift_v},{rshift_v}={bitlib_v}.band,{bitlib_v}.bor,{bitlib_v}.bxor,{bitlib_v}.bnot,{bitlib_v}.lshift,{bitlib_v}.rshift "
            f"local {unpack_v}=table.unpack "
            f"local {pack_v}=table.pack "
        )
        def band_e(a, b): return f"{band_v}({a},{b})"
        def bor_e(a, b): return f"{bor_v}({a},{b})"
        def bxor_e(a, b): return f"{bxor_v}({a},{b})"
        def bnot_e(a): return f"{bnot_v}({a})"
        def lshift_e(a, b): return f"{lshift_v}({a},{b})"
        def rshift_e(a, b): return f"{rshift_v}({a},{b})"
        def idiv_e(a, b): return f"(({a})//({b}))" if target in ("luau", "roblox") else f"math.floor(({a})/({b}))"

    return {
        "prologue": prologue,
        "unpack": unpack_v,
        "pack": pack_v,
        "band": band_e,
        "bor": bor_e,
        "bxor": bxor_e,
        "bnot": bnot_e,
        "lshift": lshift_e,
        "rshift": rshift_e,
        "idiv": idiv_e,
    }

def bytecode_to_lua(bytecode, rng, gen_name_fn, opmap=None, data_expr=None, detect_var=None, key_expr=None, target="luau", fast_vm=False):
    N = gen_name_fn
    prims = _get_vm_dialect_prims(target, N)
    prologue = prims["prologue"]
    unpack_v = prims["unpack"]
    pack_v = prims["pack"]
    band_e = prims["band"]
    bor_e = prims["bor"]
    bxor_e = prims["bxor"]
    bnot_e = prims["bnot"]
    lshift_e = prims["lshift"]
    rshift_e = prims["rshift"]
    idiv_e = prims["idiv"]
    data_v    = N(); u16_v     = N(); u16s_v    = N(); ldc_v     = N()
    ldi_v     = N(); ldp_v     = N(); consts_v  = N()
    protos_v  = N(); env_v     = N(); mk_v      = N(); fn_v      = N()
    args_v    = N(); i_v       = N(); j_v       = N(); nargs_v   = N()
    exec_v    = N()
    ok_v      = N(); err_v     = N()
    ubox_v    = N(); upidx_v   = N()

    p_d = N(); p_i = N(); p_v = N(); p_t = N(); p_j = N(); p_s = N(); p_k = N()
    p_bytes = N(); p_sign = N(); p_exp = N(); p_mant = N(); p_n = N(); p_ln = N()
    p_f32b = N(); p_f32sign = N(); p_f32exp = N(); p_f32mant = N(); p_f32n = N()
    p_raw = N(); p_newstate = N(); p_mask = N(); p_op = N(); p_a = N(); p_b = N(); p_cc = N(); p_o = N()
    p_rstate = N(); p_rprev = N()
    p_isvararg = N(); p_params = N(); p_nupvals = N(); p_updescs = N(); p_kind = N(); p_idx = N()
    p_loopu = N(); p_loopp = N()
    p_nprotos = N(); p_protos = N(); p_sz = N(); p_p = N(); p_ni = N()
    p_nconsts = N(); p_consts = N(); p_ci = N(); p_cv = N()
    p_nins = N(); p_pseed = N(); p_ins = N(); p_ii = N(); p_iv = N(); p_ns = N(); p_np = N()
    p_ubox = N(); p_vr = N(); p_rb = N(); p_args = N(); p_nargs = N(); p_va = N(); p_van = N()
    p_x = N(); p_val = N(); p_r = N()
    p_pc = N(); p_rd = N(); p_op2 = N(); p_a2 = N(); p_b2 = N(); p_c2 = N()
    p_fnv = N(); p_nargs2 = N(); p_nret = N(); p_callargs = N(); p_ncallargs = N(); p_jj = N(); p_kk = N(); p_res = N()
    idchk_v = N(); p_idfn = N(); p_idok1 = N(); p_idsrc = N(); p_idok2 = N(); p_idups = N(); p_idok3 = N(); p_idisl = N(); p_idok4 = N(); p_idisf = N()
    detect_taint = f"{detect_var}=true " if detect_var else ""
    p_objv = N(); p_mkey = N(); p_rawc = N(); p_multi = N(); p_mfn = N()
    p_cp = N(); p_childubox = N(); p_ud = N(); p_itf = N(); p_stt = N(); p_ctl = N(); p_r1 = N(); p_r2 = N()
    p_rbb = N(); p_getreg = N(); p_setreg = N(); p_boxreg = N(); p_proto = N()
    p_vtop = N()
    p_lim = N(); p_st = N()
    p_regparam = N()
    p_tj1 = N(); p_tj2 = N(); p_tj3 = N()
    p_cblen = N(); p_cbb = N(); p_cbi = N(); p_pseed2 = N(); p_rstate2 = N(); p_rprev2 = N()
    p_smv = N()
    p_chk = N(); chk_v = N(); p_pc2 = N(); p_exec_canary = N(); p_canary_ok = N()
    p_ti = N(); p_cnow = N()
    chk_mod = 2147483648
    chk_c_op = rng.randint(1000, 9999)
    chk_c_a = rng.randint(10000, 999999)
    chk_c_b = rng.randint(1000000, 99999999)
    chk_c_cc = rng.randint(100000000, 999999999)
    chk_c_add = rng.randint(1000000000, 4294967295)
    canary_window = rng.randint(768, 2048)
    canary_budget = round(canary_window * rng.uniform(0.0008, 0.0016) + rng.uniform(0.25, 0.55), 4)
    p_trapidx = N()
    f_trap = N()
    f_va = N()
    f_pr = N()
    f_up = N()
    f_pt = N()
    f_ct = N()
    f_in = N()
    p_strref = N(); p_strpool = N(); p_poolseed = N(); p_poollen = N(); p_poolraw = N()
    p_poolcount = N(); p_poolidx = N(); p_poolslen = N(); p_poolstr = N(); p_poolst = N(); p_poolpv = N()
    p_bodystart = N(); p_pst = N(); p_ppv = N(); p_ns = N(); p_mk = N()
    dec_v = N()
    p_marker = N(); p_dmarker = N(); p_opslen = N(); p_dictlen = N()
    p_opsbytes = N(); p_dictbytes = N(); p_rst = N(); p_rpv = N()
    p_dictionary = N(); p_dn = N(); p_dplen = N(); p_dflat = N(); p_dfi = N(); p_dpat = N()
    p_flatstream = N(); p_fi = N(); p_ops = N(); p_didx = N(); p_dcount = N(); p_dk = N()
    p_rlei = N(); p_rop = N(); p_rcount = N(); p_rk = N()
    p_out = N()
    p_fi = N()
    p_rv = N()
    p_fdictmarker = N(); p_fielddictlen = N(); p_fielddictbytes = N(); p_fielddict = N()
    p_fdn = N(); p_fdfi = N(); p_fdop = N(); p_fdflen = N(); p_fdfields = N(); p_fdk = N()
    p_fieldslen = N(); p_fieldsbytes = N(); p_fpos = N()
    p_logops = N(); p_lk = N(); p_lo = N(); p_fdidx = N(); p_fdent = N()
    c_raw_v = N()
    use_fast = fast_vm and target in ("luau", "roblox")
    p_hasrb = N(); p_sv = N()
    p_iop = N(); p_ia = N(); p_ib = N(); p_ic = N(); p_ichk = N(); p_nins2 = N()
    f_iop = N(); f_ia = N(); f_ib = N(); f_ic = N(); f_ichk = N()
    p_a_tmp = N(); p_b_tmp = N(); p_c_tmp = N()
    p_vmcp = N(); p_vmub = N(); p_mcp = N(); p_fnt = N()
    p_fpool = N(); p_fplen = N()
    p_norm = N(); f_hascaps = N(); p_hascaps = N(); p_nop = N()
    p_a1 = N(); p_a2p = N(); p_a3 = N(); p_a4 = N()
    exec_nc_v = N(); p_efn = N()
    rel_vr = ""

    def G(r):
        if use_fast:
            return f"(if {p_rb} and {p_rb}[{r}]~=nil then {p_rb}[{r}].v else {p_vr}[{r}])"
        return f"{p_getreg}({r})"

    def S(r, val):
        if use_fast:
            return f"local {p_sv}={val} if {p_rb} and {p_rb}[{r}]~=nil then {p_rb}[{r}].v={p_sv} else {p_vr}[{r}]={p_sv} end "
        return f"{p_setreg}({r},{val}) "

    raw_om = opmap if opmap is not None else _DEFAULT_OPMAP
    macro_defs = raw_om.get('__macros__', {})
    om = {k: v for k, v in raw_om.items() if k != '__macros__'}
    def O(name):
        return " or ".join(f"{p_op2}=={v}" for v in om[name])
    used_op_nums = set(v for vals in om.values() for v in vals)
    free_op_nums = [x for x in range(256) if x not in used_op_nums]
    rng.shuffle(free_op_nums)
    decoy_op_nums = free_op_nums[:min(14, len(free_op_nums))]

    if use_fast:
        hot_set = [
            'FOR_LOOP_1', 'FOR_LOOP', 'FOR_PREP', 'TFOR_CALL_LOOP', 'JUMP',
            'CALL', 'TAIL_CALL_1', 'CALL_1_R', 'CALL_2_R', 'CALL_3_R',
            'RETURN', 'CLOSURE', 'CLOSE_UPVAL', 'JFALSE_GT_U', 'JFALSE_EQ_K',
        ] + list(macro_defs.keys())
        hot_present = [n for n in hot_set if n in om]
        cold_present = [n for n in om.keys() if n not in set(hot_present)]
        rng.shuffle(hot_present)
        rng.shuffle(cold_present)
        canon_names = hot_present + cold_present
        hot_split = len(hot_present)
        canon_id = {name: idx + 1 for idx, name in enumerate(canon_names)}
        norm_entries = []
        for _oname, _ovals in om.items():
            _cid = canon_id[_oname]
            for _ov in (_ovals if isinstance(_ovals, list) else [_ovals]):
                norm_entries.append((_ov, _cid))
        for _dv in decoy_op_nums:
            norm_entries.append((_dv, 0))
        rng.shuffle(norm_entries)
        norm_tbl_decl = f"local {p_norm}={{{','.join(f'[{k}]={val}' for k, val in norm_entries)}}} "
    else:
        canon_names = []
        canon_id = {}
        norm_tbl_decl = ""

    def OV(name):
        return canon_id[name] if use_fast else om[name][0]


    uv_v = N()
    euv_v = N()
    p_eseed = N(); p_estate = N(); p_eprev = N(); p_eres = N(); p_esh = N()
    p_eraw = N(); p_enewstate = N(); p_emask = N(); p_eb = N()
    p_zz = N(); p_zsh = N(); p_zb = N()

    AB2  = f"{p_a},{p_i}={uv_v}({p_d},{p_i}) {p_b},{p_i}={uv_v}({p_d},{p_i}) "
    AB2C = f"{p_a},{p_i}={uv_v}({p_d},{p_i}) {p_b},{p_i}={uv_v}({p_d},{p_i}) {p_cc},{p_i}={uv_v}({p_d},{p_i}) "
    A2   = f"{p_a},{p_i}={uv_v}({p_d},{p_i}) "

    fmt_mask = rng.randint(17, 240)
    fmt_tbl_v = N()
    fmt_v = N()
    fmt_entries = []
    ab2_ops = {'LOAD_CONST','LOAD_VAR','SET_VAR','LOAD_GLOBAL','SET_GLOBAL','CLOSURE','LOAD_UPVAL','SET_UPVAL','RETURN','VARARG','JUMP_FALSE','JUMP_TRUE','JUMP_FALSE_NK','JUMP_TRUE_NK','UNM','LEN','NOT','BNOT','FOR_PREP','FOR_LOOP','FOR_LOOP_1','TFOR_LOOP','DUP','MOVE'}
    ab2c_ops = {'GET_TABLE','SET_TABLE','SET_LIST','SET_LIST_MULTI','GET_FIELD','SET_FIELD','ADD','SUB','MUL','DIV','MOD','POW','CONCAT','IDIV','AND','OR','BAND','BOR','BXOR','SHL','SHR','EQ','NE','LT','LE','GT','GE','ADD_K','SUB_K','MUL_K','DIV_K','MOD_K','EQ_K','NE_K','LT_K','LE_K','GT_K','GE_K','JFALSE_EQ_K','JFALSE_NE_K','JFALSE_LT_K','JFALSE_LE_K','JFALSE_GT_K','JFALSE_GE_K','JFALSE_GT_U','JFALSE_LT_U','JFALSE_EQ_U','OR_K','CALL','CALL_METHOD','TAIL_CALL_1','CALL_1_R','CALL_2_R','CALL_3_R','TFOR_CALL','TFOR_CALL_LOOP','MUL_ADD','ADD_MOD_K','MUL_MOD_K','MUL_ADD_K','ADD_K_MUL','MUL_K_ADD','MOD_K_RET','MOD_U','ADD_MOD_U','MUL_MOD_U'}
    for op_name, vals in om.items():
        fc = 2 if op_name in ab2_ops else (3 if op_name in ab2c_ops else 1)
        for v in vals:
            fmt_entries.append((v, fc ^ fmt_mask))
    for dv in decoy_op_nums:
        fmt_entries.append((dv, rng.randint(1, 3) ^ fmt_mask))
    rng.shuffle(fmt_entries)
    fmt_tbl_decl = f"local {fmt_tbl_v}={{{','.join(f'[{k}]={val}' for k, val in fmt_entries)}}} "

    def ldi_cases():
        return (
            f"local {fmt_v}={bxor_e(f'{fmt_tbl_v}[{p_o}]', fmt_mask)} "
            f"if {fmt_v}==2 then {AB2}"
            f"elseif {fmt_v}==3 then {AB2C}"
            f"else {A2}end "
        )

    dexpr = data_expr if data_expr is not None else "{}"

    use_buf = target in ("luau", "roblox")
    buf_scratch_v = gen_name_fn() if use_buf else ""
    band_v = N() if use_buf else ""
    rshift_v = N() if use_buf else ""
    buf_init = (f"local {buf_scratch_v}=buffer.create(8) local {band_v}=bit32.band local {rshift_v}=bit32.rshift ") if use_buf else ""
    f64_body = (
        f"for {p_j}=0,7 do buffer.writeu8({buf_scratch_v},{p_j},{p_d}[{p_i}+{p_j}]) end "
        f"return buffer.readf64({buf_scratch_v},0),{p_i}+8 "
        if use_buf else
        f"local {p_bytes}={{}} for {p_j}=0,7 do {p_bytes}[{p_j}+1]={p_d}[{p_i}+{p_j}] end {p_i}={p_i}+8 "
        f"local {p_sign}={p_bytes}[8]>=128 and 1 or 0 "
        f"local {p_exp}=(({p_bytes}[8]%128)*16)+math.floor({p_bytes}[7]/16) "
        f"local {p_mant}={p_bytes}[7]%16 "
        f"for {p_j}=6,1,-1 do {p_mant}={p_mant}*256+{p_bytes}[{p_j}] end "
        f"if {p_exp}==2047 then "
        f"if {p_mant}==0 then return ({p_sign}==1 and -math.huge or math.huge),{p_i} "
        f"else return (0/0),{p_i} end end "
        f"local {p_n} "
        f"if {p_exp}==0 then {p_n}={p_mant}*(2^(-1074)) "
        f"else {p_n}=(1+{p_mant}*(2^(-52)))*(2^({p_exp}-1023)) end "
        f"return ({p_sign}==1 and -{p_n} or {p_n}),{p_i} "
    )
    f32_body = (
        f"for {p_j}=0,3 do buffer.writeu8({buf_scratch_v},{p_j},{p_d}[{p_i}+{p_j}]) end "
        f"return buffer.readf32({buf_scratch_v},0),{p_i}+4 "
        if use_buf else
        f"local {p_f32b}={{}} for {p_j}=0,3 do {p_f32b}[{p_j}+1]={p_d}[{p_i}+{p_j}] end {p_i}={p_i}+4 "
        f"local {p_f32sign}={p_f32b}[4]>=128 and 1 or 0 "
        f"local {p_f32exp}=(({p_f32b}[4]%128)*2)+math.floor({p_f32b}[3]/128) "
        f"local {p_f32mant}=(({p_f32b}[3]%128)*65536)+({p_f32b}[2]*256)+{p_f32b}[1] "
        f"if {p_f32exp}==255 then "
        f"if {p_f32mant}==0 then return ({p_f32sign}==1 and -math.huge or math.huge),{p_i} "
        f"else return (0/0),{p_i} end end "
        f"local {p_f32n} "
        f"if {p_f32exp}==0 then {p_f32n}={p_f32mant}*(2^(-149)) "
        f"else {p_f32n}=(1+{p_f32mant}*(2^(-23)))*(2^({p_f32exp}-127)) end "
        f"return ({p_f32sign}==1 and -{p_f32n} or {p_f32n}),{p_i} "
    )
    def make_handlers(G, S, nocap=False):
        def _bin_op_variants(symbol, commutative):
            gb = G(p_b2)
            gc = G(p_c2)
            variants = [
                S(p_a2, f"{gb}{symbol}{gc}"),
                f"local {p_x}={gc} {S(p_a2, f'{gb}{symbol}{p_x}')}",
                f"local {p_x}={gb} {S(p_a2, f'{p_x}{symbol}{gc}')}",
            ]
            if commutative:
                variants.append(S(p_a2, f"{gc}{symbol}{gb}"))
            return variants

        def _call_op_variants(fn, commutative):
            gb = G(p_b2)
            gc = G(p_c2)
            variants = [
                S(p_a2, fn(gb, gc)),
                f"local {p_x}={gc} {S(p_a2, fn(gb, p_x))}",
                f"local {p_x}={gb} {S(p_a2, fn(p_x, gc))}",
            ]
            if commutative:
                variants.append(S(p_a2, fn(gc, gb)))
            return variants

        def _unary_op_variants(expr_fn):
            gb = G(p_b2)
            return [
                S(p_a2, expr_fn(gb)),
                f"local {p_x}={gb} {S(p_a2, expr_fn(p_x))}",
            ]

        def _logic_and_variants():
            gb = G(p_b2)
            gc = G(p_c2)
            return [
                f"local {p_x}={gb} if not {p_x} then {S(p_a2, p_x)}else {S(p_a2, gc)}end ",
            ]

        def _logic_or_variants():
            gb = G(p_b2)
            gc = G(p_c2)
            return [
                f"local {p_x}={gb} if {p_x} then {S(p_a2, p_x)}else {S(p_a2, gc)}end ",
            ]

        def _eqne_variants(symbol):
            gb = G(p_b2)
            gc = G(p_c2)
            return [
                S(p_a2, f"({gb}{symbol}{gc})"),
                f"local {p_x}={gc} {S(p_a2, f'({gb}{symbol}{p_x})')}",
                f"local {p_x}={gb} {S(p_a2, f'({p_x}{symbol}{gc})')}",
                S(p_a2, f"({gc}{symbol}{gb})"),
            ]

        def _ordered_variants(symbol, mirror_symbol):
            gb = G(p_b2)
            gc = G(p_c2)
            return [
                S(p_a2, f"({gb}{symbol}{gc})"),
                f"local {p_x}={gc} {S(p_a2, f'({gb}{symbol}{p_x})')}",
                f"local {p_x}={gb} {S(p_a2, f'({p_x}{symbol}{gc})')}",
                S(p_a2, f"({gc}{mirror_symbol}{gb})"),
            ]

        def make_op_body(op_name):
            if op_name == 'ADD': return rng.choice(_bin_op_variants('+', True))
            if op_name == 'SUB': return rng.choice(_bin_op_variants('-', False))
            if op_name == 'MUL': return rng.choice(_bin_op_variants('*', True))
            if op_name == 'DIV': return rng.choice(_bin_op_variants('/', False))
            if op_name == 'MOD': return rng.choice(_bin_op_variants('%', False))
            if op_name == 'POW': return rng.choice(_bin_op_variants('^', False))
            if op_name == 'CONCAT': return rng.choice(_bin_op_variants('..', False))
            if op_name == 'IDIV': return rng.choice(_call_op_variants(idiv_e, False))
            if op_name == 'BAND': return rng.choice(_call_op_variants(band_e, True))
            if op_name == 'BOR': return rng.choice(_call_op_variants(bor_e, True))
            if op_name == 'BXOR': return rng.choice(_call_op_variants(bxor_e, True))
            if op_name == 'SHL': return rng.choice(_call_op_variants(lshift_e, False))
            if op_name == 'SHR': return rng.choice(_call_op_variants(rshift_e, False))
            if op_name == 'UNM': return rng.choice(_unary_op_variants(lambda v: f"-{v}"))
            if op_name == 'LEN': return rng.choice(_unary_op_variants(lambda v: f"#{v}"))
            if op_name == 'NOT': return rng.choice(_unary_op_variants(lambda v: f"not {v}"))
            if op_name == 'BNOT': return rng.choice(_unary_op_variants(bnot_e))
            if op_name == 'AND': return rng.choice(_logic_and_variants())
            if op_name == 'OR': return rng.choice(_logic_or_variants())
            if op_name == 'EQ': return rng.choice(_eqne_variants('=='))
            if op_name == 'NE': return rng.choice(_eqne_variants('~='))
            if op_name == 'LT': return rng.choice(_ordered_variants('<', '>'))
            if op_name == 'LE': return rng.choice(_ordered_variants('<=', '>='))
            if op_name == 'GT': return rng.choice(_ordered_variants('>', '<'))
            if op_name == 'GE': return rng.choice(_ordered_variants('>=', '<='))
            return ""

        def build_op_handler(op_name):
            if op_name in macro_defs:
                return _build_macro_body(macro_defs[op_name], G, S, consts_v, ubox_v, env_v, band_v, rshift_v, use_buf, N, rel_vr=rel_vr, call_ctx={'use_fast': use_fast, 'vmcp': p_vmcp, 'vmub': p_vmub, 'f_va': f_va, 'f_pr': f_pr, 'f_hascaps': f_hascaps, 'exec_v': exec_v, 'exec_nc_v': exec_nc_v})
            if op_name in (
                "ADD", "SUB", "MUL", "DIV", "MOD", "POW", "CONCAT", "IDIV",
                "BAND", "BOR", "BXOR", "BNOT", "SHL", "SHR",
                "UNM", "LEN", "NOT", "AND", "OR",
                "EQ", "NE", "LT", "LE", "GT", "GE",
            ):
                body = make_op_body(op_name)
            elif op_name == "ADD_K":
                body = S(p_a2, f"{G(p_b2)}+{consts_v}[{p_c2}+1]")
            elif op_name == "SUB_K":
                body = S(p_a2, f"{G(p_b2)}-{consts_v}[{p_c2}+1]")
            elif op_name == "MUL_K":
                body = S(p_a2, f"{G(p_b2)}*{consts_v}[{p_c2}+1]")
            elif op_name == "DIV_K":
                body = S(p_a2, f"{G(p_b2)}/{consts_v}[{p_c2}+1]")
            elif op_name == "MOD_K":
                body = S(p_a2, f"{G(p_b2)}%{consts_v}[{p_c2}+1]")
            elif op_name == "OR_K":
                body = S(p_a2, f"({G(p_b2)} or {consts_v}[{p_c2}+1])")
            elif op_name == "MOD_K_RET":
                body = f"return {G(p_a2)}%{consts_v}[{p_b2}+1] "
            elif op_name == "MOD_U":
                body = S(p_a2, f"{G(p_b2)}%{ubox_v}[{p_c2}].v")
            elif op_name == "ADD_MOD_U":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"({r1e}+{r2e})%{ubox_v}[{p_c2}].v")
            elif op_name == "MUL_MOD_U":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"({r1e}*{r2e})%{ubox_v}[{p_c2}].v")
            elif op_name == "JFALSE_GT_U":
                body = f"if not ({G(p_a2)}>{ubox_v}[{p_c2}].v) then {p_pc}={p_b2}+1 end "
            elif op_name == "JFALSE_LT_U":
                body = f"if not ({G(p_a2)}<{ubox_v}[{p_c2}].v) then {p_pc}={p_b2}+1 end "
            elif op_name == "JFALSE_EQ_U":
                body = f"if {G(p_a2)}~={ubox_v}[{p_c2}].v then {p_pc}={p_b2}+1 end "
            elif op_name == "CALL_1_R":
                dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
                fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
                a1e = G(p_b2)
                body = (
                    f"local {p_fnv}={fn_e} "
                    + (
                        f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                        f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                        f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                        f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e})')}"
                        f"else "
                        if use_fast else ""
                    ) +
                    f"{S(dst_e, f'{p_fnv}({a1e})')}"
                    + ("end " if use_fast else "")
                )
            elif op_name == "CALL_2_R":
                dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
                fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
                a1e, a2e = G(p_b2), G(p_c2)
                body = (
                    f"local {p_fnv}={fn_e} "
                    + (
                        f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                        f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                        f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                        f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e},{a2e})')}"
                        f"else "
                        if use_fast else ""
                    ) +
                    f"{S(dst_e, f'{p_fnv}({a1e},{a2e})')}"
                    + ("end " if use_fast else "")
                )
            elif op_name == "CALL_3_R":
                dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
                fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
                a1e = G(f"{band_v}({p_b2},255)" if use_buf else f"({p_b2}%256)")
                a2e = G(f"{rshift_v}({p_b2},8)" if use_buf else f"math.floor({p_b2}/256)")
                a3e = G(p_c2)
                body = (
                    f"local {p_fnv}={fn_e} "
                    + (
                        f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                        f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                        f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                        f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e},{a2e},{a3e})')}"
                        f"else "
                        if use_fast else ""
                    ) +
                    f"{S(dst_e, f'{p_fnv}({a1e},{a2e},{a3e})')}"
                    + ("end " if use_fast else "")
                )
            elif op_name == "MUL_ADD":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"{r1e}*{r2e}+{G(p_c2)}")
            elif op_name == "ADD_MOD_K":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"({r1e}+{r2e})%{consts_v}[{p_c2}+1]")
            elif op_name == "MUL_MOD_K":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"({r1e}*{r2e})%{consts_v}[{p_c2}+1]")
            elif op_name == "MUL_ADD_K":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"{r1e}*{r2e}+{consts_v}[{p_c2}+1]")
            elif op_name == "ADD_K_MUL":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"({r1e}+{consts_v}[{p_c2}+1])*{r2e}")
            elif op_name == "MUL_K_ADD":
                r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
                r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
                body = S(p_a2, f"{r1e}*{consts_v}[{p_c2}+1]+{r2e}")
            elif op_name == "EQ_K":
                body = S(p_a2, f"({G(p_b2)}=={consts_v}[{p_c2}+1])")
            elif op_name == "NE_K":
                body = S(p_a2, f"({G(p_b2)}~={consts_v}[{p_c2}+1])")
            elif op_name == "LT_K":
                body = S(p_a2, f"({G(p_b2)}<{consts_v}[{p_c2}+1])")
            elif op_name == "LE_K":
                body = S(p_a2, f"({G(p_b2)}<={consts_v}[{p_c2}+1])")
            elif op_name == "GT_K":
                body = S(p_a2, f"({G(p_b2)}>{consts_v}[{p_c2}+1])")
            elif op_name == "GE_K":
                body = S(p_a2, f"({G(p_b2)}>={consts_v}[{p_c2}+1])")
            elif op_name == "JFALSE_EQ_K":
                body = f"if {G(p_a2)}~={consts_v}[{p_c2}+1] then {p_pc}={p_b2}+1 end "
            elif op_name == "JFALSE_NE_K":
                body = f"if {G(p_a2)}=={consts_v}[{p_c2}+1] then {p_pc}={p_b2}+1 end "
            elif op_name == "JFALSE_LT_K":
                body = f"if not ({G(p_a2)}<{consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
            elif op_name == "JFALSE_LE_K":
                body = f"if not ({G(p_a2)}<={consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
            elif op_name == "JFALSE_GT_K":
                body = f"if not ({G(p_a2)}>{consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
            elif op_name == "JFALSE_GE_K":
                body = f"if not ({G(p_a2)}>={consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
            elif op_name == "LOAD_CONST":
                body = (
                    S(p_a2, f"{consts_v}[{p_b2}+1]")
                    if rng.randint(0, 1) == 0 else
                    f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, p_x)}"
                )
            elif op_name in ("LOAD_VAR", "MOVE"):
                body = (
                    S(p_a2, G(p_b2))
                    if rng.randint(0, 1) == 0 else
                    f"local {p_x}={G(p_b2)} {S(p_a2, p_x)}"
                )
            elif op_name == "SET_VAR":
                body = (
                    S(p_b2, G(p_a2))
                    if rng.randint(0, 1) == 0 else
                    f"local {p_x}={G(p_a2)} {S(p_b2, p_x)}"
                )
            elif op_name == "LOAD_GLOBAL":
                body = (
                    S(p_a2, f"{env_v}[{consts_v}[{p_b2}+1]]")
                    if rng.randint(0, 1) == 0 else
                    f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, f'{env_v}[{p_x}]')}"
                )
            elif op_name == "SET_GLOBAL":
                body = (
                    f"{env_v}[{consts_v}[{p_a2}+1]]={G(p_b2)} "
                    if rng.randint(0, 1) == 0 else
                    f"local {p_x}={consts_v}[{p_a2}+1] {env_v}[{p_x}]={G(p_b2)} "
                )
            elif op_name == "LOAD_UPVAL":
                body = (
                    f"local {p_x}={ubox_v}[{p_b2}] "
                    f"if {p_x} then {S(p_a2, f'{p_x}.v')}else {S(p_a2, 'nil')}end "
                )
            elif op_name == "SET_UPVAL":
                body = (
                    f"local {p_x}={ubox_v}[{p_a2}] "
                    f"if {p_x} then {p_x}.v={G(p_b2)} end "
                )
            elif op_name == "GET_TABLE":
                body = (
                    S(p_a2, f"{G(p_b2)}[{G(p_c2)}]")
                    if rng.randint(0, 1) == 0 else
                    f"local {p_t}={G(p_b2)} local {p_x}={G(p_c2)} {S(p_a2, f'{p_t}[{p_x}]')}"
                )
            elif op_name == "SET_TABLE":
                body = (
                    f"{G(p_a2)}[{G(p_b2)}]={G(p_c2)} "
                    if rng.randint(0, 1) == 0 else
                    f"local {p_t}={G(p_a2)} local {p_x}={G(p_b2)} {p_t}[{p_x}]={G(p_c2)} "
                )
            elif op_name == "NEW_TABLE":
                body = S(p_a2, "{}")
            elif op_name == "SET_LIST":
                body = f"{G(p_a2)}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
            elif op_name == "SET_LIST_MULTI":
                body = (
                    f"local {p_jj}={p_b2} local {p_kk}={consts_v}[{p_c2}+1] "
                    f"local {p_t}={G(p_a2)} "
                    f"while {p_jj}<{p_vtop} do {p_t}[{p_kk}]={G(p_jj)} {p_kk}={p_kk}+1 {p_jj}={p_jj}+1 end "
                )
            elif op_name == "GET_FIELD":
                body = (
                    S(p_a2, f"{G(p_b2)}[{consts_v}[{p_c2}+1]]")
                    if rng.randint(0, 1) == 0 else
                    f"local {p_t}={G(p_b2)} {S(p_a2, f'{p_t}[{consts_v}[{p_c2}+1]]')}"
                )
            elif op_name == "SET_FIELD":
                body = (
                    f"{G(p_a2)}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
                    if rng.randint(0, 1) == 0 else
                    f"local {p_t}={G(p_a2)} {p_t}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
                )
            elif op_name == "JUMP":
                body = f"{p_pc}={p_a2}+1 " if rng.randint(0, 1) == 0 else f"{p_pc}=1+{p_a2} "
            elif op_name == "JUMP_REG":
                body = f"{p_pc}=({G(p_a2)} or {p_nins2})+1 "
            elif op_name in ("JUMP_FALSE", "JUMP_FALSE_NK"):
                body = (
                    f"if not {G(p_a2)} then {p_pc}={p_b2}+1 end "
                    if rng.randint(0, 1) == 0 else
                    f"local {p_x}={G(p_a2)} if not {p_x} then {p_pc}={p_b2}+1 end "
                )
            elif op_name in ("JUMP_TRUE", "JUMP_TRUE_NK"):
                body = (
                    f"if {G(p_a2)} then {p_pc}={p_b2}+1 end "
                    if rng.randint(0, 1) == 0 else
                    f"local {p_x}={G(p_a2)} if {p_x} then {p_pc}={p_b2}+1 end "
                )
            elif op_name == "CALL":
                a2p1, a2p2, a2p3 = f"{p_a2}+1", f"{p_a2}+2", f"{p_a2}+3"
                g1, g2, g3 = G(a2p1), G(a2p2), G(a2p3)
                direct_call = (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} then "
                    f"local {p_t}={p_vmub}[{p_fnv}] "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"if not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 and {p_nargs2}<=3 then "
                    f"if {p_nret}==1 and {p_nargs2}==0 then {S(p_a2, f'{p_efn}({p_mcp},{p_t})')}"
                    f"elseif {p_nret}==1 and {p_nargs2}==1 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1})')}"
                    f"elseif {p_nret}==1 and {p_nargs2}==2 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1},{g2})')}"
                    f"elseif {p_nret}==1 and {p_nargs2}==3 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1},{g2},{g3})')}"
                    f"elseif {p_nret}==0 and {p_nargs2}==0 then {p_efn}({p_mcp},{p_t}) "
                    f"elseif {p_nret}==0 and {p_nargs2}==1 then {p_efn}({p_mcp},{p_t},{g1}) "
                    f"elseif {p_nret}==0 and {p_nargs2}==2 then {p_efn}({p_mcp},{p_t},{g1},{g2}) "
                    f"elseif {p_nret}==0 and {p_nargs2}==3 then {p_efn}({p_mcp},{p_t},{g1},{g2},{g3}) "
                    f"else "
                    f"local {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{g1},{g2},{g3})) "
                    f"if {p_nret}==255 then "
                    f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                    f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                    f"{p_vtop}={p_a2}+{p_res}.n "
                    f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                    f"end "
                    f"else "
                    f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                    f"if {p_nargs2}==255 then "
                    f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                    f"{p_ncallargs}={p_kk}-1 "
                    f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                    f"{p_callargs}.n={p_ncallargs} "
                    f"local {p_res} "
                    f"if {p_mcp}.{f_va} or {p_mcp}.{f_pr}>4 then {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{p_callargs})) "
                    f"else {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{p_callargs}[1],{p_callargs}[2],{p_callargs}[3],{p_callargs}[4])) end "
                    f"if {p_nret}==255 then "
                    f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                    f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                    f"{p_vtop}={p_a2}+{p_res}.n "
                    f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                    f"end "
                    f"elseif "
                    if use_fast else "if "
                )
                body = (
                    f"local {p_fnv}={G(p_a2)} local {p_nargs2}={p_b2} local {p_nret}={p_c2} "
                    f"{p_exec_canary}=0 "
                    + direct_call +
                    f"type({p_fnv})=='function' or type({p_fnv})=='table' or type({p_fnv})=='userdata' then "
                    f"if {p_nret}==1 and {p_nargs2}==0 then {S(p_a2, f'{p_fnv}()')}"
                    f"elseif {p_nret}==1 and {p_nargs2}==1 then {S(p_a2, f'{p_fnv}({g1})')}"
                    f"elseif {p_nret}==1 and {p_nargs2}==2 then {S(p_a2, f'{p_fnv}({g1},{g2})')}"
                    f"elseif {p_nret}==1 and {p_nargs2}==3 then {S(p_a2, f'{p_fnv}({g1},{g2},{g3})')}"
                    f"elseif {p_nret}==0 and {p_nargs2}==0 then {p_fnv}() "
                    f"elseif {p_nret}==0 and {p_nargs2}==1 then {p_fnv}({g1}) "
                    f"elseif {p_nret}==0 and {p_nargs2}==2 then {p_fnv}({g1},{g2}) "
                    f"elseif {p_nret}==0 and {p_nargs2}==3 then {p_fnv}({g1},{g2},{g3}) "
                    f"else "
                    f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                    f"if {p_nargs2}==255 then "
                    f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                    f"{p_ncallargs}={p_kk}-1 "
                    f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                    f"local {p_res}={pack_v}({p_fnv}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                    f"if {p_nret}==255 then "
                    f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                    f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                    f"{p_vtop}={p_a2}+{p_res}.n "
                    f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                    f"end "
                    f"else error('attempt to call a '..type({p_fnv})..' value',0) end "
                )
            elif op_name == "CALL_METHOD":
                a2p1, a2p2 = f"{p_a2}+1", f"{p_a2}+2"
                g1, g2 = G(a2p1), G(a2p2)
                body = (
                    f"local {p_objv}={G(p_a2)} local {p_mkey}={consts_v}[{p_b2}+1] "
                    f"local {p_rawc}={p_c2} local {p_multi}=false "
                    f"if {p_rawc}>=256 then {p_multi}=true {p_rawc}={p_rawc}-256 end "
                    f"local {p_nargs2}={p_rawc} "
                    f"local {p_mfn}={p_objv}[{p_mkey}] "
                    f"{p_exec_canary}=0 "
                    f"if type({p_mfn})=='function' then "
                    f"if not {p_multi} and {p_nargs2}==0 then {S(p_a2, f'{p_mfn}({p_objv})')}"
                    f"elseif not {p_multi} and {p_nargs2}==1 then {S(p_a2, f'{p_mfn}({p_objv},{g1})')}"
                    f"elseif not {p_multi} and {p_nargs2}==2 then {S(p_a2, f'{p_mfn}({p_objv},{g1},{g2})')}"
                    f"else "
                    f"local {p_callargs}={{{p_objv}}} local {p_ncallargs}=1 "
                    f"if {p_nargs2}==255 then "
                    f"local {p_jj}={p_a2}+1 local {p_kk}=2 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                    f"{p_ncallargs}={p_kk}-1 "
                    f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}+1]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}=1+{p_nargs2} end "
                    f"local {p_res}={pack_v}({p_mfn}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                    f"if {p_multi} then "
                    f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                    f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                    f"{p_vtop}={p_a2}+{p_res}.n "
                    f"elseif {p_res}.n>=1 then {S(p_a2, f'{p_res}[1]')}else {S(p_a2, 'nil')}end "
                    f"end "
                    f"else error('attempt to call a '..type({p_mfn})..' value',0) end "
                )
            elif op_name == "RETURN":
                body = (
                    f"local {p_rbb}={p_a2} local {p_nret}={p_b2} "
                    f"if {p_nret}==1 then local {p_res}={G(p_rbb)} {rel_vr}return {p_res} "
                    f"elseif {p_nret}==0 then {rel_vr}return "
                    f"elseif {p_nret}==255 then "
                    f"local {p_res}={{}} local {p_jj}=0 "
                    f"while {p_rbb}+{p_jj}<{p_vtop} do {p_res}[{p_jj}+1]={G(f'{p_rbb}+{p_jj}')} {p_jj}={p_jj}+1 end "
                    f"{rel_vr}return {unpack_v}({p_res}) "
                    f"else local {p_res}={{}} for {p_jj}=0,{p_nret}-1 do {p_res}[{p_jj}+1]={G(f'{p_rbb}+{p_jj}')} end "
                    f"{rel_vr}return {unpack_v}({p_res}) end "
                )
            elif op_name == "TAIL_CALL_1":
                a2p1, a2p2, a2p3 = f"{p_a2}+1", f"{p_a2}+2", f"{p_a2}+3"
                g1, g2, g3 = G(a2p1), G(a2p2), G(a2p3)
                body = (
                    f"local {p_fnv}={G(p_a2)} local {p_nargs2}={p_b2} "
                    + (
                        f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                        f"if {p_mcp} then "
                        f"local {p_t}={p_vmub}[{p_fnv}] "
                        f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                        f"if not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 and {p_nargs2}<=3 then "
                        f"if {p_nargs2}==0 then return {p_efn}({p_mcp},{p_t}) "
                        f"elseif {p_nargs2}==1 then return {p_efn}({p_mcp},{p_t},{g1}) "
                        f"elseif {p_nargs2}==2 then return {p_efn}({p_mcp},{p_t},{g1},{g2}) "
                        f"else return {p_efn}({p_mcp},{p_t},{g1},{g2},{g3}) end "
                        f"end "
                        f"end "
                        if use_fast else ""
                    ) +
                    f"if {p_nargs2}==0 then return ({p_fnv}()) "
                    f"elseif {p_nargs2}==1 then return ({p_fnv}({g1})) "
                    f"elseif {p_nargs2}==2 then return ({p_fnv}({g1},{g2})) "
                    f"elseif {p_nargs2}==3 then return ({p_fnv}({g1},{g2},{g3})) "
                    f"else "
                    f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                    f"if {p_nargs2}==255 then "
                    f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                    f"{p_ncallargs}={p_kk}-1 "
                    f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                    f"return ({p_fnv}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                    f"end "
                )
            elif op_name == "RETURN_NONE":
                body = f"{rel_vr}return "
            elif op_name == "VARARG":
                body = (
                    f"local {p_nret}={p_b2} "
                    f"if {p_nret}==255 then for {p_jj}=1,{p_van} do {S(f'{p_a2}+{p_jj}-1', f'{p_va}[{p_jj}]')}end "
                    f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_van} and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                    f"{p_vtop}={p_a2}+{p_van} "
                    f"elseif {p_nret}==1 then {S(p_a2, f'{p_va}[1]')}end "
                )
            elif op_name == "CLOSURE":
                if use_fast:
                    body = (
                        f"local {p_cp}={protos_v}[{p_b2}+1] "
                        f"local {p_childubox}={{}} "
                        f"for {p_ii}=1,#{p_cp}.{f_up} do "
                        f"local {p_ud}={p_cp}.{f_up}[{p_ii}] "
                        f"if {p_ud}.kind==0 then "
                        f"if not {p_rb} then {p_rb}={{}} end local {p_x}={p_rb}[{p_ud}.idx] "
                        f"if {p_x}==nil then {p_x}={{v={p_vr}[{p_ud}.idx]}} {p_rb}[{p_ud}.idx]={p_x} end "
                        f"{p_childubox}[{p_ii}-1]={p_x} "
                        f"else {p_childubox}[{p_ii}-1]={ubox_v}[{p_ud}.idx] end "
                        f"end "
                        f"local {p_efn}=if {p_cp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                        f"local {p_fnt} if {p_cp}.{f_va} or {p_cp}.{f_pr}>4 then {p_fnt}=function(...) return {p_efn}({p_cp},{p_childubox},{{n=select('#',...),...}}) end else {p_fnt}=function({p_a1},{p_a2p},{p_a3},{p_a4}) return {p_efn}({p_cp},{p_childubox},{p_a1},{p_a2p},{p_a3},{p_a4}) end end {p_vmcp}[{p_fnt}]={p_cp} {p_vmub}[{p_fnt}]={p_childubox} {S(p_a2, p_fnt)}"
                    )
                else:
                    body = (
                        f"local {p_cp}={protos_v}[{p_b2}+1] "
                        f"local {p_childubox}={{}} "
                        f"for {p_ii}=1,#{p_cp}.{f_up} do "
                        f"local {p_ud}={p_cp}.{f_up}[{p_ii}] "
                        f"if {p_ud}.kind==0 then {p_childubox}[{p_ii}-1]={p_boxreg}({p_ud}.idx) "
                        f"else {p_childubox}[{p_ii}-1]={ubox_v}[{p_ud}.idx] end "
                        f"end "
                        f"{S(p_a2, f'function(...) return {exec_v}({p_cp},{p_childubox},...) end')}"
                    )
            elif op_name == "FOR_PREP":
                body = (
                    f"local {p_iv}={G(p_a2)} local {p_lim}={G(f'{p_a2}+1')} local {p_st}={G(f'{p_a2}+2')} "
                    f"if not(({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim})) then {p_pc}={p_b2}+1 "
                    f"else {S(f'{p_a2}+3', p_iv)}end "
                )
            elif op_name == "FOR_LOOP":
                body = (
                    f"local {p_iv}={G(f'{p_a2}+3')}+{G(f'{p_a2}+2')} "
                    f"local {p_lim}={G(f'{p_a2}+1')} local {p_st}={G(f'{p_a2}+2')} "
                    f"if ({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim}) then {S(f'{p_a2}+3', p_iv)}{p_pc}={p_b2}+1 end "
                )
            elif op_name == "FOR_LOOP_1":
                body = (
                    f"local {p_iv}={G(f'{p_a2}+3')}+1 "
                    f"if {p_iv}<={G(f'{p_a2}+1')} then {S(f'{p_a2}+3', p_iv)}{p_pc}={p_b2}+1 end "
                )
            elif op_name == "TFOR_CALL":
                body = (
                    f"local {p_itf}={G(p_a2)} local {p_stt}={G(f'{p_a2}+1')} local {p_ctl}={G(f'{p_a2}+2')} "
                    f"{p_exec_canary}=0 "
                    f"if type({p_itf})~='function' then local {p_x}=getmetatable({p_itf}) if type({p_x})=='table' and type({p_x}.__iter)=='function' then {p_itf},{p_stt},{p_ctl}={p_x}.__iter({p_itf}) elseif type({p_itf})=='table' then {p_itf},{p_stt},{p_ctl}=next,{p_itf},nil end {S(p_a2, p_itf)}{S(f'{p_a2}+1', p_stt)}{S(f'{p_a2}+2', p_ctl)}end "
                    f"if {p_c2}==1 then local {p_r1}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}"
                    f"elseif {p_c2}==2 then local {p_r1},{p_r2}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+4', p_r2)}{S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}"
                    f"else local {p_res}={pack_v}({p_itf}({p_stt},{p_ctl})) "
                    f"for {p_jj}=1,{p_c2} do {S(f'{p_a2}+2+{p_jj}', f'{p_res}[{p_jj}]')}end "
                    f"{S(f'{p_a2}+2', f'{p_res}[1]')}end "
                )
            elif op_name == "TFOR_LOOP":
                body = f"if {G(p_a2)}==nil then {p_pc}={p_b2}+1 end "
            elif op_name == "TFOR_CALL_LOOP":
                body = (
                    f"local {p_itf}={G(p_a2)} local {p_stt}={G(f'{p_a2}+1')} local {p_ctl}={G(f'{p_a2}+2')} "
                    f"{p_exec_canary}=0 "
                    f"if type({p_itf})~='function' then local {p_x}=getmetatable({p_itf}) if type({p_x})=='table' and type({p_x}.__iter)=='function' then {p_itf},{p_stt},{p_ctl}={p_x}.__iter({p_itf}) elseif type({p_itf})=='table' then {p_itf},{p_stt},{p_ctl}=next,{p_itf},nil end {S(p_a2, p_itf)}{S(f'{p_a2}+1', p_stt)}{S(f'{p_a2}+2', p_ctl)}end "
                    f"if {p_c2}==1 then local {p_r1}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}if {p_r1}==nil then {p_pc}={p_b2}+1 end "
                    f"elseif {p_c2}==2 then local {p_r1},{p_r2}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+4', p_r2)}{S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}if {p_r1}==nil then {p_pc}={p_b2}+1 end "
                    f"else local {p_res}={pack_v}({p_itf}({p_stt},{p_ctl})) "
                    f"for {p_jj}=1,{p_c2} do {S(f'{p_a2}+2+{p_jj}', f'{p_res}[{p_jj}]')}end "
                    f"{S(f'{p_a2}+2', f'{p_res}[1]')}if {p_res}[1]==nil then {p_pc}={p_b2}+1 end end "
                )
            elif op_name == "CLOSE_UPVAL":
                if nocap:
                    body = ""
                elif use_fast:
                    body = f"if {p_rb} then local {p_x}={p_rb}[{p_a2}] if {p_x}~=nil then {p_vr}[{p_a2}]={p_x}.v {p_rb}[{p_a2}]=nil end end "
                else:
                    body = f"local {p_x}={p_rb}[{p_a2}] if {p_x}~=nil then {p_vr}[{p_a2}]={p_x}.v {p_rb}[{p_a2}]=nil end "
            else:
                body = f"{trap_fn_v}() "
            if not fast_vm and op_name not in ("RETURN", "RETURN_NONE") and rng.random() < 0.35:
                body = f"if {p_pc}>=1 then {body}end "
            return body

        def build_decoy_handler():
            kind = rng.randint(0, 4)
            if kind == 0:
                return f"local {p_x}={G(p_b2)} {S(p_a2, p_x)}"
            elif kind == 1:
                return f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, p_x)}"
            elif kind == 2:
                return f"if not {G(p_a2)} then {p_pc}={p_b2}+1 end "
            elif kind == 3:
                return S(p_a2, f"({G(p_b2)} or 0)+({G(p_c2)} or 0)")
            return f"local {p_t}={G(p_b2)} if type({p_t})=='table' then {S(p_a2, f'{p_t}[{p_c2}]')}end "

        return build_op_handler, build_decoy_handler, buf_init, fmt_tbl_decl, f64_body, f32_body, dexpr, uv_v, euv_v, ldi_cases

    trap_fn_v = gen_name_fn()
    bh_cap, bdh_cap, buf_init, fmt_tbl_decl, f64_body, f32_body, dexpr, uv_v, euv_v, ldi_cases = make_handlers(G, S, nocap=False)
    if use_fast:
        G_nc = lambda r: f"{p_vr}[{r}]"
        S_nc = lambda r, val: f"{p_vr}[{r}]={val} "
        bh_nc, _, _, _, _, _, _, _, _, _ = make_handlers(G_nc, S_nc, nocap=True)
        dispatch_items = [(canon_id[n], bh_cap(n)) for n in canon_names]
        dispatch_items_nc = [(canon_id[n], bh_nc(n)) for n in canon_names]
        dispatch_items.sort(key=lambda item: item[0])
        dispatch_items_nc.sort(key=lambda item: item[0])
    else:
        dispatch_items = []
        for _op_name, _op_vals in om.items():
            _vals = _op_vals if isinstance(_op_vals, list) else [_op_vals]
            for _ov in _vals:
                dispatch_items.append((_ov, bh_cap(_op_name)))
        for _dv in decoy_op_nums:
            dispatch_items.append((_dv, bdh_cap()))
        dispatch_items.sort(key=lambda item: item[0])
        dispatch_items_nc = []

    def build_bst(items):
        n = len(items)
        if n == 0:
            return f"{trap_fn_v}() "
        if n <= 3:
            parts = []
            for idx_item, (o_val, b_code) in enumerate(items):
                kw = "if" if idx_item == 0 else "elseif"
                parts.append(f"{kw} {p_op2}=={o_val} then {b_code}")
            parts.append(f"else {trap_fn_v}() end ")
            return "".join(parts)
        mid = n // 2
        pivot = items[mid][0]
        return f"if {p_op2}<{pivot} then {build_bst(items[:mid])}else {build_bst(items[mid:])}end "

    dispatch_tree = build_bst(dispatch_items)
    if use_fast and 0 < hot_split < len(dispatch_items_nc):
        pivot_hot = dispatch_items_nc[hot_split][0]
        dispatch_nocap = (
            f"if {p_op2}<{pivot_hot} then {build_bst(dispatch_items_nc[:hot_split])}"
            f"else {build_bst(dispatch_items_nc[hot_split:])}end "
        )
    else:
        dispatch_nocap = build_bst(dispatch_items_nc) if use_fast else ""

    lua = (
        f"{prologue}"
        f"{buf_init}"
        f"{fmt_tbl_decl}"
        f"{norm_tbl_decl}"
        f"local function {trap_fn_v}() print({_hidden_str_lit('Melodie caught an illegal opcode modification :3', rng)}) error('',0) end "
        f"local {data_v}={dexpr} "
        f"local function {u16_v}({p_d},{p_i}) return {p_d}[{p_i}]+({p_d}[{p_i}+1]*256) end "
        f"local function {u16s_v}({p_d},{p_i}) local {p_v}={p_d}[{p_i}]+({p_d}[{p_i}+1]*256) if {p_v}>=32768 then {p_v}={p_v}-65536 end return {p_v} end "
        f"local function {uv_v}({p_d},{p_i}) "
        f"local {p_res}=0 local {p_st}=0 "
        f"while true do "
        f"local {p_x}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"{p_res}={p_res}+{lshift_e(band_e(p_x, 127), p_st)} "
        f"if {band_e(p_x, 128)}==0 then break end "
        f"{p_st}={p_st}+7 "
        f"end "
        f"return {p_res},{p_i} end "
        f"local {p_strpool} "
        f"local {p_bodystart} "
        f"do "
        f"local {p_poolseed}={data_v}[1] "
        f"local {p_poollen},{p_poolst}={uv_v}({data_v},2) "
        f"local {p_poolraw}={{}} "
        f"local {p_pst}={p_poolseed} local {p_ppv}={p_poolseed} "
        f"for {p_j}=0,{p_poollen}-1 do "
        f"local {p_ns}=({p_pst}*1103515245+12345)%256 "
        f"local {p_mk}={bxor_e(p_ns, f'({p_ppv}*31)%256')}%256 "
        f"{p_poolraw}[{p_j}+1]={bxor_e(f'{data_v}[{p_poolst}+{p_j}]', p_mk)}%256 "
        f"{p_pst}={p_ns} {p_ppv}={p_mk} "
        f"end "
        f"local {p_poolidx}=1 "
        f"local {p_poolcount} {p_poolcount},{p_poolidx}={uv_v}({p_poolraw},{p_poolidx}) "
        f"{p_strpool}={{}} "
        f"for {p_j}=1,{p_poolcount} do "
        f"local {p_poolslen},{p_ni}={uv_v}({p_poolraw},{p_poolidx}) "
        f"{p_poolidx}={p_ni} "
        f"local {p_poolstr}={{}} "
        f"for {p_k}=0,{p_poolslen}-1 do {p_poolstr}[{p_k}+1]=string.char({p_poolraw}[{p_poolidx}+{p_k}]) end "
        f"{p_poolidx}={p_poolidx}+{p_poolslen} "
        f"{p_strpool}[{p_j}]=table.concat({p_poolstr}) "
        f"end "
        f"{p_bodystart}={p_poolst}+{p_poollen} "
        f"end "
        f"local function {euv_v}({p_d},{p_i}) "
        f"local {p_eseed}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_estate}={p_eseed} local {p_eprev}={p_eseed} "
        f"local {p_eres}=0 local {p_esh}=0 "
        f"while true do "
        f"local {p_eraw}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_enewstate}=({p_estate}*1103515245+12345)%256 "
        f"local {p_emask}={bxor_e(p_enewstate, f'({p_eprev}*31)%256')}%256 "
        f"local {p_eb}={bxor_e(p_eraw, p_emask)}%256 "
        f"{p_estate}={p_enewstate} {p_eprev}={p_emask} "
        f"{p_eres}={p_eres}+{lshift_e(band_e(p_eb, 127), p_esh)} "
        f"if {band_e(p_eb, 128)}==0 then break end "
        f"{p_esh}={p_esh}+7 "
        f"end "
        f"return {p_eres},{p_i} end "
        f"local function {ldc_v}({p_d},{p_i}) "
        f"local {p_t}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"if {p_t}==0 then return nil,{p_i} "
        f"elseif {p_t}==1 then return {p_d}[{p_i}]==1,{p_i}+1 "
        f"elseif {p_t}==2 then "
        f"{f64_body}"
        f"end "
        f"if {p_t}==5 then "
        f"local {p_smv}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"if {p_smv}>=128 then {p_smv}={p_smv}-256 end "
        f"return {p_smv},{p_i} "
        f"end "
        f"if {p_t}==8 then "
        f"local {p_zz},{p_i}={uv_v}({p_d},{p_i}) "
        f"if {p_zz}%2==0 then return {idiv_e(p_zz, '2')},{p_i} else return -({idiv_e(f'({p_zz}+1)', '2')}),{p_i} end "
        f"end "
        f"if {p_t}==7 then "
        f"local {p_strref},{p_i}={uv_v}({p_d},{p_i}) "
        f"return {p_strpool}[{p_strref}+1],{p_i} "
        f"end "
        f"if {p_t}==6 then "
        f"{f32_body}"
        f"end "
        f"local {p_ln},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_s}={{}} for {p_j}=0,{p_ln}-1 do {p_s}[{p_j}+1]=string.char({p_d}[{p_i}+{p_j}]) end "
        f"return table.concat({p_s}),{p_i}+{p_ln} end "
        f"local function {dec_v}({p_d},{p_i},{p_ln},{p_rst},{p_rpv}) "
        f"local {p_out}={{}} "
        f"for {p_j}=0,{p_ln}-1 do "
        f"local {p_raw}={p_d}[{p_i}+{p_j}] "
        f"local {p_newstate}=({p_rst}*1103515245+12345)%256 "
        f"local {p_mask}={bxor_e(p_newstate, f'({p_rpv}*31)%256')}%256 "
        f"local {p_rv}={bxor_e(p_raw, p_mask)}%256 "
        f"{p_out}[{p_j}+1]={p_rv} "
        f"{p_rst}={p_newstate} {p_rpv}={p_rv} "
        f"end "
        f"return {p_out},{p_rst},{p_rpv} end "
        f"local function {chk_v}({p_op},{p_a},{p_b},{p_cc}) "
        f"local {p_a}={p_a} or 0 local {p_b}={p_b} or 0 local {p_cc}={p_cc} or 0 "
        f"local {p_n}=(({p_op}*{chk_c_op})+({p_a}*{chk_c_a})+({p_b}*{chk_c_b})+({p_cc}*{chk_c_cc})+{chk_c_add})%{chk_mod} "
        + (
            f"return {bxor_e(p_n, f'({key_expr}[({band_e(p_op, 7)})+1])%2147483648')} "
            if key_expr
            else f"return {p_n} "
        )
        + f"end "
        f"local function {ldi_v}({p_d},{p_i},{p_op}) "
        f"local {p_a},{p_b},{p_cc}=nil,nil,nil "
        f"local {p_o}={p_op} "
        f"{ldi_cases()} "
        f"return {p_a},{p_b},{p_cc},{p_i} end "
        f"local function {ldp_v}({p_d},{p_i}) "
        f"local {p_isvararg}={p_d}[{p_i}]==1 local {p_params}={p_d}[{p_i}+1] {p_i}={p_i}+2 "
        f"local {p_nupvals} {p_nupvals},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_updescs}={{}} "
        f"for {p_loopu}=1,{p_nupvals} do "
        f"local {p_kind}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_idx} {p_idx},{p_i}={uv_v}({p_d},{p_i}) "
        f"{p_updescs}[#{p_updescs}+1]={{kind={p_kind},idx={p_idx}}} "
        f"end "
        f"local {p_nprotos} {p_nprotos},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_protos}={{}} "
        f"for {p_loopp}=1,{p_nprotos} do "
        f"local {p_sz} {p_sz},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_p},{p_ni}={ldp_v}({p_d},{p_i}) {p_i}={p_ni} "
        f"{p_protos}[#{p_protos}+1]={p_p} "
        f"end "
        f"local {p_nconsts} {p_nconsts},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_pseed}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_cblen} {p_cblen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_cbb}={{}} "
        f"local {p_rstate}={p_pseed} local {p_rprev}={p_pseed} "
        f"for {p_ci}=1,{p_cblen} do "
        f"local {p_newstate}=({p_rstate}*1103515245+12345)%256 "
        f"local {p_mask}={bxor_e(p_newstate, f'({p_rprev}*31)%256')}%256 "
        f"local {p_rawc}={bxor_e(f'{p_d}[{p_i}+{p_ci}-1]', p_mask)}%256 "
        f"{p_cbb}[{p_ci}]={p_rawc} "
        f"{p_rstate}={p_newstate} {p_rprev}={p_mask} "
        f"end "
        f"{p_i}={p_i}+{p_cblen} "
        f"local {p_cbi}=1 "
        f"local {c_raw_v}={{}} "
        f"for {p_ci}=1,{p_nconsts} do local {p_cv},{p_ni}={ldc_v}({p_cbb},{p_cbi}) {c_raw_v}[{p_ci}]={p_cv} {p_cbi}={p_ni} end "
        f"local {p_consts}=" + (f"table.freeze({c_raw_v}) " if use_fast else f"setmetatable({{}},{{__index={c_raw_v},__newindex=function() error({_hidden_str_lit('Melodie: constant pool is protected and read-only', rng)},0) end,__tostring=function() return {_hidden_str_lit('Melodie: encrypted constant container', rng)} end,__metatable=false}}) ") +
        f"local {p_nins} {p_nins},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_trapidx} {p_trapidx},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_pseed2}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_fdictmarker}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_marker}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_dmarker}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_opslen} {p_opslen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_opsbytes},{p_rst},{p_rpv}={dec_v}({p_d},{p_i},{p_opslen},{p_pseed2},{p_pseed2}) "
        f"{p_i}={p_i}+{p_opslen} "
        f"local {p_dictlen} {p_dictlen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_dictbytes},{p_rst},{p_rpv}={dec_v}({p_d},{p_i},{p_dictlen},{p_rst},{p_rpv}) "
        f"{p_i}={p_i}+{p_dictlen} "
        f"local {p_fielddictlen} {p_fielddictlen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_fielddictbytes},{p_rst},{p_rpv}={dec_v}({p_d},{p_i},{p_fielddictlen},{p_rst},{p_rpv}) "
        f"{p_i}={p_i}+{p_fielddictlen} "
        f"local {p_fieldslen} {p_fieldslen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_fieldsbytes},{p_rst},{p_rpv}={dec_v}({p_d},{p_i},{p_fieldslen},{p_rst},{p_rpv}) "
        f"{p_i}={p_i}+{p_fieldslen} "
        f"local {p_fpos}=1 "
        f"local {p_fdn} {p_fdn},{p_fdfi}={uv_v}({p_fielddictbytes},1) "
        f"local {p_fielddict}={{}} "
        f"for {p_fdk}=1,{p_fdn} do "
        f"local {p_fdop}={p_fielddictbytes}[{p_fdfi}] {p_fdfi}={p_fdfi}+1 "
        f"local {p_fdflen}={p_fielddictbytes}[{p_fdfi}] {p_fdfi}={p_fdfi}+1 "
        f"local {p_fdfields}={{}} "
        f"for {p_j}=1,{p_fdflen} do "
        f"local {p_v} {p_v},{p_fdfi}={uv_v}({p_fielddictbytes},{p_fdfi}) "
        f"{p_fdfields}[{p_j}]={p_v} "
        f"end "
        f"{p_fielddict}[{p_fdk}]={{{p_fdop},{p_fdfields}[1],{p_fdfields}[2],{p_fdfields}[3]}} "
        f"end "
        f"local {p_dn} {p_dn},{p_dfi}={uv_v}({p_dictbytes},1) "
        f"local {p_dictionary}={{}} "
        f"for {p_dk}=1,{p_dn} do "
        f"local {p_dplen} {p_dplen},{p_dfi}={uv_v}({p_dictbytes},{p_dfi}) "
        f"local {p_dpat}={{}} "
        f"for {p_j}=1,{p_dplen} do {p_dpat}[{p_j}]={p_dictbytes}[{p_dfi}] {p_dfi}={p_dfi}+1 end "
        f"{p_dictionary}[{p_dk}]={p_dpat} "
        f"end "
        f"local {p_flatstream}={{}} "
        f"{p_fi}=1 "
        f"while {p_fi}<=#{p_opsbytes} do "
        f"local {p_v}={p_opsbytes}[{p_fi}] "
        f"if {p_v}=={p_dmarker} then "
        f"local {p_didx}={p_opsbytes}[{p_fi}+1] "
        f"local {p_dpat}={p_dictionary}[{p_didx}+1] "
        f"for {p_j}=1,#{p_dpat} do {p_flatstream}[#{p_flatstream}+1]={p_dpat}[{p_j}] end "
        f"{p_fi}={p_fi}+3 "
        f"else "
        f"{p_flatstream}[#{p_flatstream}+1]={p_v} "
        f"{p_fi}={p_fi}+1 "
        f"end "
        f"end "
        f"local {p_ops}={{}} "
        f"{p_rlei}=1 "
        f"while {p_rlei}<=#{p_flatstream} do "
        f"local {p_v}={p_flatstream}[{p_rlei}] "
        f"if {p_v}=={p_marker} then "
        f"local {p_rop}={p_flatstream}[{p_rlei}+1] "
        f"local {p_rcount}={p_flatstream}[{p_rlei}+2] "
        f"for {p_rk}=1,{p_rcount} do {p_ops}[#{p_ops}+1]={p_rop} end "
        f"{p_rlei}={p_rlei}+3 "
        f"else "
        f"{p_ops}[#{p_ops}+1]={p_v} "
        f"{p_rlei}={p_rlei}+1 "
        f"end "
        f"end "
        f"local {p_logops}={{}} "
        f"{p_lk}=1 "
        f"while #{p_logops}<{p_nins} and {p_lk}<=#{p_ops} do "
        f"local {p_v}={p_ops}[{p_lk}] "
        f"if {p_v}=={p_fdictmarker} then "
        f"local {p_fdidx}={p_ops}[{p_lk}+1] "
        f"local {p_fdent}={p_fielddict}[{p_fdidx}+1] "
        f"{p_logops}[#{p_logops}+1]={{fromdict=true,op={p_fdent}[1],a={p_fdent}[2],b={p_fdent}[3],c={p_fdent}[4]}} "
        f"{p_lk}={p_lk}+2 "
        f"else "
        f"{p_logops}[#{p_logops}+1]={{fromdict=false,op={p_v}}} "
        f"{p_lk}={p_lk}+1 "
        f"end "
        f"end "
        f"local {p_iop}={{}} local {p_ia}={{}} local {p_ib}={{}} local {p_ic}={{}} local {p_ichk}={{}} "
        f"for {p_ii}=1,{p_nins} do "
        f"local {p_lo}={p_logops}[{p_ii}] "
        f"if {p_lo}.fromdict then "
        + (
            f"local {p_nop}={p_norm}[{p_lo}.op] or 0 "
            f"{p_iop}[{p_ii}]={p_nop} {p_ia}[{p_ii}]={p_lo}.a {p_ib}[{p_ii}]={p_lo}.b {p_ic}[{p_ii}]={p_lo}.c "
            f"{p_ichk}[{p_ii}]={chk_v}({p_nop},{p_lo}.a,{p_lo}.b,{p_lo}.c) "
            if use_fast else
            f"{p_iop}[{p_ii}]={p_lo}.op {p_ia}[{p_ii}]={p_lo}.a {p_ib}[{p_ii}]={p_lo}.b {p_ic}[{p_ii}]={p_lo}.c "
            f"{p_ichk}[{p_ii}]={chk_v}({p_lo}.op,{p_lo}.a,{p_lo}.b,{p_lo}.c) "
        ) +
        f"else "
        f"local {p_a_tmp},{p_b_tmp},{p_c_tmp},{p_ni}={ldi_v}({p_fieldsbytes},{p_fpos},{p_lo}.op) "
        + (
            f"local {p_nop}={p_norm}[{p_lo}.op] or 0 "
            f"{p_iop}[{p_ii}]={p_nop} {p_ia}[{p_ii}]={p_a_tmp} {p_ib}[{p_ii}]={p_b_tmp} {p_ic}[{p_ii}]={p_c_tmp} "
            f"{p_ichk}[{p_ii}]={chk_v}({p_nop},{p_a_tmp},{p_b_tmp},{p_c_tmp}) "
            if use_fast else
            f"{p_iop}[{p_ii}]={p_lo}.op {p_ia}[{p_ii}]={p_a_tmp} {p_ib}[{p_ii}]={p_b_tmp} {p_ic}[{p_ii}]={p_c_tmp} "
            f"{p_ichk}[{p_ii}]={chk_v}({p_lo}.op,{p_a_tmp},{p_b_tmp},{p_c_tmp}) "
        ) +
        f"{p_fpos}={p_ni} "
        f"end "
        f"end "
        f"local {p_hascaps}=false "
        f"for _,{p_cp} in {p_protos} do "
        f"for _,{p_ud} in {p_cp}.{f_up} do if {p_ud}.kind==0 then {p_hascaps}=true break end end "
        f"if {p_hascaps} then break end "
        f"end "
        f"return {{{f_va}={p_isvararg},{f_pr}={p_params},{f_up}={p_updescs},{f_pt}={p_protos},{f_ct}={p_consts},{f_iop}={p_iop},{f_ia}={p_ia},{f_ib}={p_ib},{f_ic}={p_ic},{f_ichk}={p_ichk},{f_trap}={p_trapidx},{f_hascaps}={p_hascaps}}},{p_i} end "
        f"local {env_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
        + (f"local {p_vmcp}=setmetatable({{}},{{__mode='k'}}) local {p_vmub}=setmetatable({{}},{{__mode='k'}}) " if use_fast else "") +
        f"local {p_ti}=os and type(os.clock)=='function' and os.clock or (type(tick)=='function' and tick) or nil "
        f"local function {idchk_v}({p_idfn}) "
        f"return false end "

        + (
            (
                f"local {exec_v} "
                f"local function {exec_nc_v}({p_proto},{ubox_v},{p_a1},{p_a2p},{p_a3},{p_a4}) "
                f"local {p_vr}={{}} "
                f"local {p_vtop}=0 local {p_va} local {p_van}=0 "
                f"local {p_np}={p_proto}.{f_pr} "
                f"if {p_proto}.{f_va} then "
                f"local {args_v}={p_a1} "
                f"local {nargs_v}={args_v}.n "
                f"{p_va}={{}} "
                f"for {i_v}={p_np}+1,{nargs_v} do {p_va}[{i_v}-{p_np}]={args_v}[{i_v}] end "
                f"{p_van}={nargs_v}-{p_np} if {p_van}<0 then {p_van}=0 end "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"else "
                f"if {p_np}==1 then {p_vr}[1]={p_a1} "
                f"elseif {p_np}==2 then {p_vr}[1],{p_vr}[2]={p_a1},{p_a2p} "
                f"elseif {p_np}==3 then {p_vr}[1],{p_vr}[2],{p_vr}[3]={p_a1},{p_a2p},{p_a3} "
                f"elseif {p_np}==4 then {p_vr}[1],{p_vr}[2],{p_vr}[3],{p_vr}[4]={p_a1},{p_a2p},{p_a3},{p_a4} "
                f"elseif {p_np}>4 then "
                f"local {args_v}={p_a1} "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"end "
                f"end "
                f"local {consts_v}={p_proto}.{f_ct} "
                f"local {p_iop}={p_proto}.{f_iop} "
                f"local {p_ia}={p_proto}.{f_ia} "
                f"local {p_ib}={p_proto}.{f_ib} "
                f"local {p_ic}={p_proto}.{f_ic} "
                f"local {p_nins2}=#{p_iop} "
                f"local {protos_v}={p_proto}.{f_pt} "
                f"local {p_pc}=1 "
                f"while {p_pc}<={p_nins2} do "
                f"local {p_op2}={p_iop}[{p_pc}] local {p_a2}={p_ia}[{p_pc}] local {p_b2}={p_ib}[{p_pc}] local {p_c2}={p_ic}[{p_pc}] "
                f"{p_pc}={p_pc}+1 "
                f"{dispatch_nocap}"
                f"end "
                f"end "
                f"{exec_v}=function({p_proto},{ubox_v},{p_a1},{p_a2p},{p_a3},{p_a4}) "
                f"local {p_vr}={{}} "
                f"local {p_rb} "
                f"local {p_vtop}=0 "
                f"local {p_va} "
                f"local {p_van}=0 "
                f"local {p_np}={p_proto}.{f_pr} "
                f"if {p_proto}.{f_va} then "
                f"local {args_v}={p_a1} "
                f"local {nargs_v}={args_v}.n "
                f"{p_va}={{}} "
                f"for {i_v}={p_np}+1,{nargs_v} do {p_va}[{i_v}-{p_np}]={args_v}[{i_v}] end "
                f"{p_van}={nargs_v}-{p_np} if {p_van}<0 then {p_van}=0 end "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"else "
                f"if {p_np}==1 then {p_vr}[1]={p_a1} "
                f"elseif {p_np}==2 then {p_vr}[1],{p_vr}[2]={p_a1},{p_a2p} "
                f"elseif {p_np}==3 then {p_vr}[1],{p_vr}[2],{p_vr}[3]={p_a1},{p_a2p},{p_a3} "
                f"elseif {p_np}==4 then {p_vr}[1],{p_vr}[2],{p_vr}[3],{p_vr}[4]={p_a1},{p_a2p},{p_a3},{p_a4} "
                f"elseif {p_np}>4 then "
                f"local {args_v}={p_a1} "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"end "
                f"end "
            ) if use_fast else (
                f"local function {exec_v}({p_proto},{ubox_v},...) "
                f"local {p_vr}={{}} "
                f"local {p_rb}={{}} "
                f"local {p_vtop}=0 "
                f"local {p_va} "
                f"local {p_van}=0 "
                f"local {p_np}={p_proto}.{f_pr} "
                f"if {p_proto}.{f_va} then "
                f"local {args_v}={{...}} "
                f"local {nargs_v}=select('#',...) "
                f"{p_va}={{}} "
                f"for {i_v}={p_np}+1,{nargs_v} do {p_va}[{i_v}-{p_np}]={args_v}[{i_v}] end "
                f"{p_van}={nargs_v}-{p_np} if {p_van}<0 then {p_van}=0 end "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"else "
                f"if {p_np}==1 then {p_vr}[1]=... "
                f"elseif {p_np}==2 then {p_vr}[1],{p_vr}[2]=... "
                f"elseif {p_np}==3 then {p_vr}[1],{p_vr}[2],{p_vr}[3]=... "
                f"elseif {p_np}==4 then {p_vr}[1],{p_vr}[2],{p_vr}[3],{p_vr}[4]=... "
                f"elseif {p_np}>4 then "
                f"local {args_v}={{...}} "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"end "
                f"end "
            )
        ) +
        f"local {consts_v}={p_proto}.{f_ct} "
        f"local {p_iop}={p_proto}.{f_iop} "
        f"local {p_ia}={p_proto}.{f_ia} "
        f"local {p_ib}={p_proto}.{f_ib} "
        f"local {p_ic}={p_proto}.{f_ic} "
        f"local {p_ichk}={p_proto}.{f_ichk} "
        f"local {p_nins2}=#{p_iop} "
        f"local {protos_v}={p_proto}.{f_pt} "
        + ("" if use_fast else
           f"local function {p_getreg}({p_regparam}) local {p_x}={p_rb}[{p_regparam}] if {p_x}~=nil then return {p_x}.v end return {p_vr}[{p_regparam}] end "
           f"local function {p_setreg}({p_regparam},{p_val}) local {p_x}={p_rb}[{p_regparam}] if {p_x}~=nil then {p_x}.v={p_val} else {p_vr}[{p_regparam}]={p_val} end end "
           f"local function {p_boxreg}({p_regparam}) "
           f"local {p_x}={p_rb}[{p_regparam}] "
           f"if {p_x}==nil then {p_x}={{v={p_vr}[{p_regparam}]}} {p_rb}[{p_regparam}]={p_x} end "
           f"return {p_x} end "
        ) +
        f"local {p_pc}=1 "
        + (f"local {p_canary_ok} " if fast_vm else f"local {p_canary_ok}={p_ti} and {p_ti}() or 0 ")
        + f"local {p_exec_canary}=0 "
        + (
            (
                f"while {p_pc}<={p_nins2} do "
                f"local {p_op2}={p_iop}[{p_pc}] local {p_a2}={p_ia}[{p_pc}] local {p_b2}={p_ib}[{p_pc}] local {p_c2}={p_ic}[{p_pc}] "
                f"{p_exec_canary}={p_exec_canary}+1 "
                f"if {p_exec_canary}>={canary_window} then "
                + (
                    f"if {detect_var} then "
                    f"local {p_tj1}={rng.randint(1000,9999)} "
                    f"local {p_tj2}={p_tj1}+{rng.randint(1000,9999)} "
                    f"local {p_tj3}=true "
                    f"while {p_tj3} do {p_tj2}={p_tj2}+1 end "
                    f"end "
                    if detect_var else ""
                ) +
                f"local {p_chk}={p_ichk}[{p_pc}] "
                f"if {p_chk}~=nil and {p_chk}~={chk_v}({p_op2},{p_a2},{p_b2},{p_c2}) then "
                f"if {p_proto}.{f_trap}~=nil then "
                f"{p_op2}={OV('JUMP')} {p_a2}={p_proto}.{f_trap} {p_b2}=nil {p_c2}=nil "
                f"else "
                f"{p_op2}={OV('RETURN_NONE')} {p_a2}=0 {p_b2}=nil {p_c2}=nil "
                f"end "
                f"end "
                f"local {p_cnow}={p_ti} and {p_ti}() or 0 "
                f"if {p_canary_ok} and {p_ti} and ({p_cnow}-{p_canary_ok})>{canary_budget} then "
                f"if {p_proto}.{f_trap}~=nil then "
                f"{p_op2}={OV('JUMP')} {p_a2}={p_proto}.{f_trap} {p_b2}=nil {p_c2}=nil "
                f"else "
                f"{p_op2}={OV('RETURN_NONE')} {p_a2}=0 {p_b2}=nil {p_c2}=nil "
                f"end "
                f"end "
                f"{p_canary_ok}={p_cnow} "
                f"{p_exec_canary}=0 "
                f"end "
                f"{p_pc}={p_pc}+1 "
                f"{dispatch_tree}"
                f"end "
            ) if use_fast else (
                f"while {p_pc}<={p_nins2} do "
                + (
                    f"if {detect_var} then "
                    f"local {p_tj1}={rng.randint(1000,9999)} "
                    f"local {p_tj2}={p_tj1}+{rng.randint(1000,9999)} "
                    f"local {p_tj3}=true "
                    f"while {p_tj3} do {p_tj2}={p_tj2}+1 end "
                    f"end "
                    if detect_var else ""
                ) +
                f"local {p_op2}={p_iop}[{p_pc}] local {p_a2}={p_ia}[{p_pc}] local {p_b2}={p_ib}[{p_pc}] local {p_c2}={p_ic}[{p_pc}] "
                f"local {p_chk}={p_ichk}[{p_pc}] "
                f"if {p_chk}~=nil and {p_chk}~={chk_v}({p_op2},{p_a2},{p_b2},{p_c2}) then "
                f"if {p_proto}.{f_trap}~=nil then "
                f"{p_op2}={OV('JUMP')} {p_a2}={p_proto}.{f_trap} {p_b2}=nil {p_c2}=nil "
                f"else "
                f"{p_op2}={OV('RETURN_NONE')} {p_a2}=0 {p_b2}=nil {p_c2}=nil "
                f"end "
                f"end "
                f"{p_exec_canary}={p_exec_canary}+1 "
                f"if {O('CALL')} or {O('CALL_METHOD')} or {O('TFOR_CALL')} then "
                f"{p_canary_ok}={p_ti} and {p_ti}() or {p_canary_ok} "
                f"{p_exec_canary}=0 "
                f"elseif {p_exec_canary}>={canary_window} then "
                f"local {p_cnow}={p_ti} and {p_ti}() or 0 "
                f"if {p_canary_ok} and {p_ti} and ({p_cnow}-{p_canary_ok})>{canary_budget} then "
                f"if {p_proto}.{f_trap}~=nil then "
                f"{p_op2}={OV('JUMP')} {p_a2}={p_proto}.{f_trap} {p_b2}=nil {p_c2}=nil "
                f"else "
                f"{p_op2}={OV('RETURN_NONE')} {p_a2}=0 {p_b2}=nil {p_c2}=nil "
                f"end "
                f"end "
                f"{p_canary_ok}={p_cnow} "
                f"{p_exec_canary}=0 "
                f"end "
                f"{p_pc}={p_pc}+1 "
                f"{dispatch_tree}"
                f"end "
            )
        ) +
        f"{rel_vr}"
        f"end "

        f"local {fn_v} "
        f"do local {i_v},{j_v}={ldp_v}({data_v},{p_bodystart}) {data_v}=nil "
        + (f"local {p_efn}=if {i_v}.{f_hascaps} then {exec_v} else {exec_nc_v} if {i_v}.{f_va} or {i_v}.{f_pr}>4 then {fn_v}=function(...) return {p_efn}({i_v},{{}},{{n=select('#',...),...}}) end else {fn_v}=function({p_a1},{p_a2p},{p_a3},{p_a4}) return {p_efn}({i_v},{{}},{p_a1},{p_a2p},{p_a3},{p_a4}) end end end " if use_fast else f"{fn_v}=function(...) return {exec_v}({i_v},{{}},...) end end ") +
        f"return {fn_v}(...) "
    )
    return lua
def bytecode_to_lua_mltn_only(bytecode, rng, gen_name_fn, opmap=None, data_expr=None, detect_var=None, target="luau"):
    N = gen_name_fn
    prims = _get_vm_dialect_prims(target, N)
    prologue = prims["prologue"]
    unpack_v = prims["unpack"]
    pack_v = prims["pack"]
    band_e = prims["band"]
    bor_e = prims["bor"]
    bxor_e = prims["bxor"]
    bnot_e = prims["bnot"]
    lshift_e = prims["lshift"]
    rshift_e = prims["rshift"]
    idiv_e = prims["idiv"]
    data_v    = N(); u16_v     = N(); u16s_v    = N(); ldc_v     = N()
    ldi_v     = N(); ldp_v     = N(); consts_v  = N()
    protos_v  = N(); env_v     = N(); mk_v      = N(); fn_v      = N()
    args_v    = N(); i_v       = N(); j_v       = N(); nargs_v   = N()
    exec_v    = N()
    ok_v      = N(); err_v     = N()
    ubox_v    = N(); upidx_v   = N()

    p_d = N(); p_i = N(); p_v = N(); p_t = N(); p_j = N(); p_s = N(); p_k = N()
    p_bytes = N(); p_sign = N(); p_exp = N(); p_mant = N(); p_n = N(); p_ln = N()
    p_f32b = N(); p_f32sign = N(); p_f32exp = N(); p_f32mant = N(); p_f32n = N()
    p_raw = N(); p_newstate = N(); p_mask = N(); p_op = N(); p_a = N(); p_b = N(); p_cc = N(); p_o = N()
    p_rstate = N(); p_rprev = N()
    p_isvararg = N(); p_params = N(); p_nupvals = N(); p_updescs = N(); p_kind = N(); p_idx = N()
    p_loopu = N(); p_loopp = N()
    p_nprotos = N(); p_protos = N(); p_sz = N(); p_p = N(); p_ni = N()
    p_nconsts = N(); p_consts = N(); p_ci = N(); p_cv = N()
    p_nins = N(); p_pseed = N(); p_ins = N(); p_ii = N(); p_iv = N(); p_ns = N(); p_np = N()
    p_ubox = N(); p_vr = N(); p_rb = N(); p_args = N(); p_nargs = N(); p_va = N(); p_van = N()
    p_x = N(); p_val = N(); p_r = N()
    p_pc = N(); p_rd = N(); p_op2 = N(); p_a2 = N(); p_b2 = N(); p_c2 = N()
    p_fnv = N(); p_nargs2 = N(); p_nret = N(); p_callargs = N(); p_ncallargs = N(); p_jj = N(); p_kk = N(); p_res = N()
    idchk_v = N(); p_idfn = N(); p_idok1 = N(); p_idsrc = N(); p_idok2 = N(); p_idups = N(); p_idok3 = N(); p_idisl = N(); p_idok4 = N(); p_idisf = N()
    detect_taint = f"{detect_var}=true " if detect_var else ""
    p_objv = N(); p_mkey = N(); p_rawc = N(); p_multi = N(); p_mfn = N()
    p_cp = N(); p_childubox = N(); p_ud = N(); p_itf = N(); p_stt = N(); p_ctl = N(); p_r1 = N(); p_r2 = N()
    p_rbb = N(); p_getreg = N(); p_setreg = N(); p_boxreg = N(); p_proto = N()
    p_vtop = N()
    p_lim = N(); p_st = N()
    p_regparam = N()
    p_tj1 = N(); p_tj2 = N(); p_tj3 = N()
    p_cblen = N(); p_cbb = N(); p_cbi = N(); p_pseed2 = N(); p_rstate2 = N(); p_rprev2 = N()
    p_smv = N()
    p_strref = N(); p_strpool = N(); p_poolseed = N(); p_poollen = N(); p_poolraw = N()
    p_poolcount = N(); p_poolidx = N(); p_poolslen = N(); p_poolstr = N(); p_poolst = N(); p_poolpv = N()
    p_bodystart = N(); p_pst = N(); p_ppv = N(); p_ns = N(); p_mk = N()
    dec_v = N()
    p_marker = N(); p_dmarker = N(); p_opslen = N(); p_dictlen = N()
    p_opsbytes = N(); p_dictbytes = N(); p_rst = N(); p_rpv = N()
    p_dictionary = N(); p_dn = N(); p_dplen = N(); p_dflat = N(); p_dfi = N(); p_dpat = N()
    p_flatstream = N(); p_fi = N(); p_ops = N(); p_didx = N(); p_dcount = N(); p_dk = N()
    p_rlei = N(); p_rop = N(); p_rcount = N(); p_rk = N()
    p_out = N()
    p_fi = N()
    p_rv = N()
    p_fdictmarker = N(); p_fielddictlen = N(); p_fielddictbytes = N(); p_fielddict = N()
    p_fdn = N(); p_fdfi = N(); p_fdop = N(); p_fdflen = N(); p_fdfields = N(); p_fdk = N()
    p_fieldslen = N(); p_fieldsbytes = N(); p_fpos = N()
    p_logops = N(); p_lk = N(); p_lo = N(); p_fdidx = N(); p_fdent = N()
    c_raw_v = N()

    raw_om = opmap if opmap is not None else _DEFAULT_OPMAP
    macro_defs = raw_om.get('__macros__', {})
    om = {k: v for k, v in raw_om.items() if k != '__macros__'}
    def O(name):
        return " or ".join(f"{p_op2}=={v}" for v in om[name])
    def OV(name):
        return om[name][0]

    uv_v = N()
    euv_v = N()
    p_eseed = N(); p_estate = N(); p_eprev = N(); p_eres = N(); p_esh = N()
    p_eraw = N(); p_enewstate = N(); p_emask = N(); p_eb = N()
    p_zz = N(); p_zsh = N(); p_zb = N()

    AB2  = f"{p_a},{p_i}={uv_v}({p_d},{p_i}) {p_b},{p_i}={uv_v}({p_d},{p_i}) "
    AB2C = f"{p_a},{p_i}={uv_v}({p_d},{p_i}) {p_b},{p_i}={uv_v}({p_d},{p_i}) {p_cc},{p_i}={uv_v}({p_d},{p_i}) "
    A2   = f"{p_a},{p_i}={uv_v}({p_d},{p_i}) "

    def ldi_cases():
        groups_ab2 = [
            ('LOAD_CONST','LOAD_VAR','SET_VAR','LOAD_GLOBAL','SET_GLOBAL','CLOSURE'),
            ('LOAD_UPVAL','SET_UPVAL'),
            ('RETURN','VARARG'),
            ('JUMP_FALSE','JUMP_TRUE','JUMP_FALSE_NK','JUMP_TRUE_NK'),
            ('UNM','LEN','NOT','BNOT'),
            ('FOR_PREP','FOR_LOOP','FOR_LOOP_1','TFOR_LOOP'),
            ('DUP','MOVE'),
        ]
        groups_ab2c = [
            ('GET_TABLE','SET_TABLE','SET_LIST'),
            ('SET_LIST_MULTI',),
            ('GET_FIELD','SET_FIELD'),
            ('ADD','SUB','MUL','DIV','MOD','POW','CONCAT','IDIV','AND','OR',
             'BAND','BOR','BXOR','SHL','SHR'),
            ('EQ','NE','LT','LE','GT','GE'),
            ('ADD_K','SUB_K','MUL_K','DIV_K','MOD_K','EQ_K','NE_K','LT_K','LE_K','GT_K','GE_K','JFALSE_EQ_K','JFALSE_NE_K','JFALSE_LT_K','JFALSE_LE_K','JFALSE_GT_K','JFALSE_GE_K'),
            ('CALL','CALL_METHOD','TAIL_CALL_1','CALL_1_R','CALL_2_R','CALL_3_R'),
            ('TFOR_CALL','TFOR_CALL_LOOP'),
            ('MUL_ADD','ADD_MOD_K','MUL_MOD_K','MUL_ADD_K','ADD_K_MUL','MUL_K_ADD','MOD_K_RET','MOD_U','ADD_MOD_U','MUL_MOD_U','JFALSE_GT_U','JFALSE_LT_U','JFALSE_EQ_U','OR_K'),
        ]
        groups_a2 = [('NEW_TABLE',), ('RETURN_NONE',), ('POP',), ('JUMP',), ('JUMP_REG',), ('CLOSE_UPVAL',)]
        if macro_defs:
            groups_a2.append(tuple(macro_defs.keys()))

        lines = []
        first = True
        for grp in groups_ab2:
            cond = " or ".join(f"{p_o}=={v}" for n in grp for v in om[n])
            kw = "if" if first else "elseif"
            lines.append(f"{kw} {cond} then {AB2}")
            first = False
        for grp in groups_ab2c:
            cond = " or ".join(f"{p_o}=={v}" for n in grp for v in om[n])
            lines.append(f"elseif {cond} then {AB2C}")
        for grp in groups_a2:
            cond = " or ".join(f"{p_o}=={v}" for n in grp for v in om[n])
            lines.append(f"elseif {cond} then {A2}")
        lines.append("end")
        return " ".join(lines)

    dexpr = data_expr if data_expr is not None else "{}"

    use_buf = target in ("luau", "roblox")
    buf_scratch_v = gen_name_fn() if use_buf else ""
    band_v = N() if use_buf else ""
    rshift_v = N() if use_buf else ""
    buf_init = (f"local {buf_scratch_v}=buffer.create(8) local {band_v}=bit32.band local {rshift_v}=bit32.rshift ") if use_buf else ""
    f64_body = (
        f"for {p_j}=0,7 do buffer.writeu8({buf_scratch_v},{p_j},{p_d}[{p_i}+{p_j}]) end "
        f"return buffer.readf64({buf_scratch_v},0),{p_i}+8 "
        if use_buf else
        f"local {p_bytes}={{}} for {p_j}=0,7 do {p_bytes}[{p_j}+1]={p_d}[{p_i}+{p_j}] end {p_i}={p_i}+8 "
        f"local {p_sign}={p_bytes}[8]>=128 and 1 or 0 "
        f"local {p_exp}=(({p_bytes}[8]%128)*16)+math.floor({p_bytes}[7]/16) "
        f"local {p_mant}={p_bytes}[7]%16 "
        f"for {p_j}=6,1,-1 do {p_mant}={p_mant}*256+{p_bytes}[{p_j}] end "
        f"if {p_exp}==2047 then "
        f"if {p_mant}==0 then return ({p_sign}==1 and -math.huge or math.huge),{p_i} "
        f"else return (0/0),{p_i} end end "
        f"local {p_n} "
        f"if {p_exp}==0 then {p_n}={p_mant}*(2^(-1074)) "
        f"else {p_n}=(1+{p_mant}*(2^(-52)))*(2^({p_exp}-1023)) end "
        f"return ({p_sign}==1 and -{p_n} or {p_n}),{p_i} "
    )
    f32_body = (
        f"for {p_j}=0,3 do buffer.writeu8({buf_scratch_v},{p_j},{p_d}[{p_i}+{p_j}]) end "
        f"return buffer.readf32({buf_scratch_v},0),{p_i}+4 "
        if use_buf else
        f"local {p_f32b}={{}} for {p_j}=0,3 do {p_f32b}[{p_j}+1]={p_d}[{p_i}+{p_j}] end {p_i}={p_i}+4 "
        f"local {p_f32sign}={p_f32b}[4]>=128 and 1 or 0 "
        f"local {p_f32exp}=(({p_f32b}[4]%128)*2)+math.floor({p_f32b}[3]/128) "
        f"local {p_f32mant}=(({p_f32b}[3]%128)*65536)+({p_f32b}[2]*256)+{p_f32b}[1] "
        f"if {p_f32exp}==255 then "
        f"if {p_f32mant}==0 then return ({p_f32sign}==1 and -math.huge or math.huge),{p_i} "
        f"else return (0/0),{p_i} end end "
        f"local {p_f32n} "
        f"if {p_f32exp}==0 then {p_f32n}={p_f32mant}*(2^(-149)) "
        f"else {p_f32n}=(1+{p_f32mant}*(2^(-23)))*(2^({p_f32exp}-127)) end "
        f"return ({p_f32sign}==1 and -{p_f32n} or {p_f32n}),{p_i} "
    )
    def build_op_handler(op_name):
        if op_name in macro_defs:
            return _build_macro_body(macro_defs[op_name], G, S, consts_v, ubox_v, env_v, band_v, rshift_v, use_buf, N, rel_vr=rel_vr, call_ctx={'use_fast': use_fast, 'vmcp': p_vmcp, 'vmub': p_vmub, 'f_va': f_va, 'f_pr': f_pr, 'f_hascaps': f_hascaps, 'exec_v': exec_v, 'exec_nc_v': exec_nc_v})
        if op_name in (
            "ADD", "SUB", "MUL", "DIV", "MOD", "POW", "CONCAT", "IDIV",
            "BAND", "BOR", "BXOR", "BNOT", "SHL", "SHR",
            "UNM", "LEN", "NOT", "AND", "OR",
            "EQ", "NE", "LT", "LE", "GT", "GE",
        ):
            body = make_op_body(op_name)
        elif op_name == "ADD_K":
            body = S(p_a2, f"{G(p_b2)}+{consts_v}[{p_c2}+1]")
        elif op_name == "SUB_K":
            body = S(p_a2, f"{G(p_b2)}-{consts_v}[{p_c2}+1]")
        elif op_name == "MUL_K":
            body = S(p_a2, f"{G(p_b2)}*{consts_v}[{p_c2}+1]")
        elif op_name == "DIV_K":
            body = S(p_a2, f"{G(p_b2)}/{consts_v}[{p_c2}+1]")
        elif op_name == "MOD_K":
            body = S(p_a2, f"{G(p_b2)}%{consts_v}[{p_c2}+1]")
        elif op_name == "OR_K":
            body = S(p_a2, f"({G(p_b2)} or {consts_v}[{p_c2}+1])")
        elif op_name == "MOD_K_RET":
            body = f"{rel_vr}return {G(p_a2)}%{consts_v}[{p_b2}+1] "
        elif op_name == "MOD_U":
            body = S(p_a2, f"{G(p_b2)}%{ubox_v}[{p_c2}].v")
        elif op_name == "ADD_MOD_U":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}+{r2e})%{ubox_v}[{p_c2}].v")
        elif op_name == "MUL_MOD_U":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}*{r2e})%{ubox_v}[{p_c2}].v")
        elif op_name == "JFALSE_GT_U":
            body = f"if not ({G(p_a2)}>{ubox_v}[{p_c2}].v) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_LT_U":
            body = f"if not ({G(p_a2)}<{ubox_v}[{p_c2}].v) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_EQ_U":
            body = f"if {G(p_a2)}~={ubox_v}[{p_c2}].v then {p_pc}={p_b2}+1 end "
        elif op_name == "CALL_1_R":
            dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
            fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
            a1e = G(p_b2)
            body = (
                f"local {p_fnv}={fn_e} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e})')}"
                    f"else "
                    if use_fast else ""
                ) +
                f"{S(dst_e, f'{p_fnv}({a1e})')}"
                + ("end " if use_fast else "")
            )
        elif op_name == "CALL_2_R":
            dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
            fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
            a1e, a2e = G(p_b2), G(p_c2)
            body = (
                f"local {p_fnv}={fn_e} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e},{a2e})')}"
                    f"else "
                    if use_fast else ""
                ) +
                f"{S(dst_e, f'{p_fnv}({a1e},{a2e})')}"
                + ("end " if use_fast else "")
            )
        elif op_name == "CALL_3_R":
            dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
            fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
            a1e = G(f"{band_v}({p_b2},255)" if use_buf else f"({p_b2}%256)")
            a2e = G(f"{rshift_v}({p_b2},8)" if use_buf else f"math.floor({p_b2}/256)")
            a3e = G(p_c2)
            body = (
                f"local {p_fnv}={fn_e} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e},{a2e},{a3e})')}"
                    f"else "
                    if use_fast else ""
                ) +
                f"{S(dst_e, f'{p_fnv}({a1e},{a2e},{a3e})')}"
                + ("end " if use_fast else "")
            )
        elif op_name == "MUL_ADD":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"{r1e}*{r2e}+{G(p_c2)}")
        elif op_name == "ADD_MOD_K":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}+{r2e})%{consts_v}[{p_c2}+1]")
        elif op_name == "MUL_MOD_K":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}*{r2e})%{consts_v}[{p_c2}+1]")
        elif op_name == "MUL_ADD_K":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"{r1e}*{r2e}+{consts_v}[{p_c2}+1]")
        elif op_name == "ADD_K_MUL":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}+{consts_v}[{p_c2}+1])*{r2e}")
        elif op_name == "MUL_K_ADD":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"{r1e}*{consts_v}[{p_c2}+1]+{r2e}")
        elif op_name == "EQ_K":
            body = S(p_a2, f"({G(p_b2)}=={consts_v}[{p_c2}+1])")
        elif op_name == "NE_K":
            body = S(p_a2, f"({G(p_b2)}~={consts_v}[{p_c2}+1])")
        elif op_name == "LT_K":
            body = S(p_a2, f"({G(p_b2)}<{consts_v}[{p_c2}+1])")
        elif op_name == "LE_K":
            body = S(p_a2, f"({G(p_b2)}<={consts_v}[{p_c2}+1])")
        elif op_name == "GT_K":
            body = S(p_a2, f"({G(p_b2)}>{consts_v}[{p_c2}+1])")
        elif op_name == "GE_K":
            body = S(p_a2, f"({G(p_b2)}>={consts_v}[{p_c2}+1])")
        elif op_name == "JFALSE_EQ_K":
            body = f"if {G(p_a2)}~={consts_v}[{p_c2}+1] then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_NE_K":
            body = f"if {G(p_a2)}=={consts_v}[{p_c2}+1] then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_LT_K":
            body = f"if not ({G(p_a2)}<{consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_LE_K":
            body = f"if not ({G(p_a2)}<={consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_GT_K":
            body = f"if not ({G(p_a2)}>{consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_GE_K":
            body = f"if not ({G(p_a2)}>={consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "LOAD_CONST":
            body = (
                S(p_a2, f"{consts_v}[{p_b2}+1]")
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, p_x)}"
            )
        elif op_name in ("LOAD_VAR", "MOVE"):
            body = (
                S(p_a2, G(p_b2))
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_b2)} {S(p_a2, p_x)}"
            )
        elif op_name == "SET_VAR":
            body = (
                S(p_b2, G(p_a2))
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_a2)} {S(p_b2, p_x)}"
            )
        elif op_name == "LOAD_GLOBAL":
            body = (
                S(p_a2, f"{env_v}[{consts_v}[{p_b2}+1]]")
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, f'{env_v}[{p_x}]')}"
            )
        elif op_name == "SET_GLOBAL":
            body = (
                f"{env_v}[{consts_v}[{p_a2}+1]]={G(p_b2)} "
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={consts_v}[{p_a2}+1] {env_v}[{p_x}]={G(p_b2)} "
            )
        elif op_name == "LOAD_UPVAL":
            body = (
                f"local {p_x}={ubox_v}[{p_b2}] "
                f"if {p_x} then {S(p_a2, f'{p_x}.v')}else {S(p_a2, 'nil')}end "
            )
        elif op_name == "SET_UPVAL":
            body = (
                f"local {p_x}={ubox_v}[{p_a2}] "
                f"if {p_x} then {p_x}.v={G(p_b2)} end "
            )
        elif op_name == "GET_TABLE":
            body = (
                S(p_a2, f"{G(p_b2)}[{G(p_c2)}]")
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_b2)} local {p_x}={G(p_c2)} {S(p_a2, f'{p_t}[{p_x}]')}"
            )
        elif op_name == "SET_TABLE":
            body = (
                f"{G(p_a2)}[{G(p_b2)}]={G(p_c2)} "
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_a2)} local {p_x}={G(p_b2)} {p_t}[{p_x}]={G(p_c2)} "
            )
        elif op_name == "NEW_TABLE":
            body = S(p_a2, "{}")
        elif op_name == "SET_LIST":
            body = f"{G(p_a2)}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
        elif op_name == "SET_LIST_MULTI":
            body = (
                f"local {p_jj}={p_b2} local {p_kk}={consts_v}[{p_c2}+1] "
                f"local {p_t}={G(p_a2)} "
                f"while {p_jj}<{p_vtop} do {p_t}[{p_kk}]={G(p_jj)} {p_kk}={p_kk}+1 {p_jj}={p_jj}+1 end "
            )
        elif op_name == "GET_FIELD":
            body = (
                S(p_a2, f"{G(p_b2)}[{consts_v}[{p_c2}+1]]")
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_b2)} {S(p_a2, f'{p_t}[{consts_v}[{p_c2}+1]]')}"
            )
        elif op_name == "SET_FIELD":
            body = (
                f"{G(p_a2)}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_a2)} {p_t}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
            )
        elif op_name == "JUMP":
            body = f"{p_pc}={p_a2}+1 " if rng.randint(0, 1) == 0 else f"{p_pc}=1+{p_a2} "
        elif op_name == "JUMP_REG":
            body = f"{p_pc}=({G(p_a2)} or {p_nins2})+1 "
        elif op_name in ("JUMP_FALSE", "JUMP_FALSE_NK"):
            body = (
                f"if not {G(p_a2)} then {p_pc}={p_b2}+1 end "
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_a2)} if not {p_x} then {p_pc}={p_b2}+1 end "
            )
        elif op_name in ("JUMP_TRUE", "JUMP_TRUE_NK"):
            body = (
                f"if {G(p_a2)} then {p_pc}={p_b2}+1 end "
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_a2)} if {p_x} then {p_pc}={p_b2}+1 end "
            )
        elif op_name == "CALL":
            a2p1, a2p2, a2p3 = f"{p_a2}+1", f"{p_a2}+2", f"{p_a2}+3"
            g1, g2, g3 = G(a2p1), G(a2p2), G(a2p3)
            direct_call = (
                f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                f"if {p_mcp} then "
                f"local {p_t}={p_vmub}[{p_fnv}] "
                f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                f"if not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 and {p_nargs2}<=3 then "
                f"if {p_nret}==1 and {p_nargs2}==0 then {S(p_a2, f'{p_efn}({p_mcp},{p_t})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==1 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==2 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1},{g2})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==3 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1},{g2},{g3})')}"
                f"elseif {p_nret}==0 and {p_nargs2}==0 then {p_efn}({p_mcp},{p_t}) "
                f"elseif {p_nret}==0 and {p_nargs2}==1 then {p_efn}({p_mcp},{p_t},{g1}) "
                f"elseif {p_nret}==0 and {p_nargs2}==2 then {p_efn}({p_mcp},{p_t},{g1},{g2}) "
                f"elseif {p_nret}==0 and {p_nargs2}==3 then {p_efn}({p_mcp},{p_t},{g1},{g2},{g3}) "
                f"else "
                f"local {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{g1},{g2},{g3})) "
                f"if {p_nret}==255 then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                f"end "
                f"else "
                f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                f"{p_callargs}.n={p_ncallargs} "
                f"local {p_res} "
                f"if {p_mcp}.{f_va} or {p_mcp}.{f_pr}>4 then {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{p_callargs})) "
                f"else {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{p_callargs}[1],{p_callargs}[2],{p_callargs}[3],{p_callargs}[4])) end "
                f"if {p_nret}==255 then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                f"end "
                f"elseif "
                if use_fast else "if "
            )
            body = (
                f"local {p_fnv}={G(p_a2)} local {p_nargs2}={p_b2} local {p_nret}={p_c2} "
                f"{p_exec_canary}=0 "
                + direct_call +
                f"type({p_fnv})=='function' or type({p_fnv})=='table' or type({p_fnv})=='userdata' then "
                f"if {p_nret}==1 and {p_nargs2}==0 then {S(p_a2, f'{p_fnv}()')}"
                f"elseif {p_nret}==1 and {p_nargs2}==1 then {S(p_a2, f'{p_fnv}({g1})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==2 then {S(p_a2, f'{p_fnv}({g1},{g2})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==3 then {S(p_a2, f'{p_fnv}({g1},{g2},{g3})')}"
                f"elseif {p_nret}==0 and {p_nargs2}==0 then {p_fnv}() "
                f"elseif {p_nret}==0 and {p_nargs2}==1 then {p_fnv}({g1}) "
                f"elseif {p_nret}==0 and {p_nargs2}==2 then {p_fnv}({g1},{g2}) "
                f"elseif {p_nret}==0 and {p_nargs2}==3 then {p_fnv}({g1},{g2},{g3}) "
                f"else "
                f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                f"local {p_res}={pack_v}({p_fnv}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                f"if {p_nret}==255 then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                f"end "
                f"else error('attempt to call a '..type({p_fnv})..' value',0) end "
            )
        elif op_name == "CALL_METHOD":
            a2p1, a2p2 = f"{p_a2}+1", f"{p_a2}+2"
            g1, g2 = G(a2p1), G(a2p2)
            body = (
                f"local {p_objv}={G(p_a2)} local {p_mkey}={consts_v}[{p_b2}+1] "
                f"local {p_rawc}={p_c2} local {p_multi}=false "
                f"if {p_rawc}>=256 then {p_multi}=true {p_rawc}={p_rawc}-256 end "
                f"local {p_nargs2}={p_rawc} "
                f"local {p_mfn}={p_objv}[{p_mkey}] "
                f"{p_exec_canary}=0 "
                f"if type({p_mfn})=='function' then "
                f"if not {p_multi} and {p_nargs2}==0 then {S(p_a2, f'{p_mfn}({p_objv})')}"
                f"elseif not {p_multi} and {p_nargs2}==1 then {S(p_a2, f'{p_mfn}({p_objv},{g1})')}"
                f"elseif not {p_multi} and {p_nargs2}==2 then {S(p_a2, f'{p_mfn}({p_objv},{g1},{g2})')}"
                f"else "
                f"local {p_callargs}={{{p_objv}}} local {p_ncallargs}=1 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=2 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}+1]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}=1+{p_nargs2} end "
                f"local {p_res}={pack_v}({p_mfn}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                f"if {p_multi} then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_res}.n>=1 then {S(p_a2, f'{p_res}[1]')}else {S(p_a2, 'nil')}end "
                f"end "
                f"else error('attempt to call a '..type({p_mfn})..' value',0) end "
            )
        elif op_name == "RETURN":
            body = (
                f"local {p_rbb}={p_a2} local {p_nret}={p_b2} "
                f"if {p_nret}==1 then local {p_res}={G(p_rbb)} {rel_vr}return {p_res} "
                f"elseif {p_nret}==0 then {rel_vr}return "
                f"elseif {p_nret}==255 then "
                f"local {p_res}={{}} local {p_jj}=0 "
                f"while {p_rbb}+{p_jj}<{p_vtop} do {p_res}[{p_jj}+1]={G(f'{p_rbb}+{p_jj}')} {p_jj}={p_jj}+1 end "
                f"{rel_vr}return {unpack_v}({p_res}) "
                f"else local {p_res}={{}} for {p_jj}=0,{p_nret}-1 do {p_res}[{p_jj}+1]={G(f'{p_rbb}+{p_jj}')} end "
                f"{rel_vr}return {unpack_v}({p_res}) end "
            )
        elif op_name == "TAIL_CALL_1":
            a2p1, a2p2, a2p3 = f"{p_a2}+1", f"{p_a2}+2", f"{p_a2}+3"
            g1, g2, g3 = G(a2p1), G(a2p2), G(a2p3)
            body = (
                f"local {p_fnv}={G(p_a2)} local {p_nargs2}={p_b2} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} then "
                    f"local {p_t}={p_vmub}[{p_fnv}] "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"if not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 and {p_nargs2}<=3 then "
                    f"if {p_nargs2}==0 then return {p_efn}({p_mcp},{p_t}) "
                    f"elseif {p_nargs2}==1 then return {p_efn}({p_mcp},{p_t},{g1}) "
                    f"elseif {p_nargs2}==2 then return {p_efn}({p_mcp},{p_t},{g1},{g2}) "
                    f"else return {p_efn}({p_mcp},{p_t},{g1},{g2},{g3}) end "
                    f"end "
                    f"end "
                    if use_fast else ""
                ) +
                f"if {p_nargs2}==0 then return ({p_fnv}()) "
                f"elseif {p_nargs2}==1 then return ({p_fnv}({g1})) "
                f"elseif {p_nargs2}==2 then return ({p_fnv}({g1},{g2})) "
                f"elseif {p_nargs2}==3 then return ({p_fnv}({g1},{g2},{g3})) "
                f"else "
                f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                f"return ({p_fnv}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                f"end "
            )
        elif op_name == "RETURN_NONE":
            body = f"{rel_vr}return "
        elif op_name == "VARARG":
            body = (
                f"local {p_nret}={p_b2} "
                f"if {p_nret}==255 then for {p_jj}=1,{p_van} do {S(f'{p_a2}+{p_jj}-1', f'{p_va}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_van} and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_van} "
                f"elseif {p_nret}==1 then {S(p_a2, f'{p_va}[1]')}end "
            )
        elif op_name == "CLOSURE":
            if use_fast:
                body = (
                    f"local {p_cp}={protos_v}[{p_b2}+1] "
                    f"local {p_childubox}={{}} "
                    f"for {p_ii}=1,#{p_cp}.{f_up} do "
                    f"local {p_ud}={p_cp}.{f_up}[{p_ii}] "
                    f"if {p_ud}.kind==0 then "
                    f"if not {p_rb} then {p_rb}={{}} end local {p_x}={p_rb}[{p_ud}.idx] "
                    f"if {p_x}==nil then {p_x}={{v={p_vr}[{p_ud}.idx]}} {p_rb}[{p_ud}.idx]={p_x} end "
                    f"{p_childubox}[{p_ii}-1]={p_x} "
                    f"else {p_childubox}[{p_ii}-1]={ubox_v}[{p_ud}.idx] end "
                    f"end "
                    f"local {p_efn}=if {p_cp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"local {p_fnt} if {p_cp}.{f_va} or {p_cp}.{f_pr}>4 then {p_fnt}=function(...) return {p_efn}({p_cp},{p_childubox},{{n=select('#',...),...}}) end else {p_fnt}=function({p_a1},{p_a2p},{p_a3},{p_a4}) return {p_efn}({p_cp},{p_childubox},{p_a1},{p_a2p},{p_a3},{p_a4}) end end {p_vmcp}[{p_fnt}]={p_cp} {p_vmub}[{p_fnt}]={p_childubox} {S(p_a2, p_fnt)}"
                )
            else:
                body = (
                    f"local {p_cp}={protos_v}[{p_b2}+1] "
                    f"local {p_childubox}={{}} "
                    f"for {p_ii}=1,#{p_cp}.{f_up} do "
                    f"local {p_ud}={p_cp}.{f_up}[{p_ii}] "
                    f"if {p_ud}.kind==0 then {p_childubox}[{p_ii}-1]={p_boxreg}({p_ud}.idx) "
                    f"else {p_childubox}[{p_ii}-1]={ubox_v}[{p_ud}.idx] end "
                    f"end "
                    f"{S(p_a2, f'function(...) return {exec_v}({p_cp},{p_childubox},...) end')}"
                )
        elif op_name == "FOR_PREP":
            body = (
                f"local {p_iv}={G(p_a2)} local {p_lim}={G(f'{p_a2}+1')} local {p_st}={G(f'{p_a2}+2')} "
                f"if not(({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim})) then {p_pc}={p_b2}+1 "
                f"else {S(f'{p_a2}+3', p_iv)}end "
            )
        elif op_name == "FOR_LOOP":
            body = (
                f"local {p_iv}={G(f'{p_a2}+3')}+{G(f'{p_a2}+2')} "
                f"local {p_lim}={G(f'{p_a2}+1')} local {p_st}={G(f'{p_a2}+2')} "
                f"if ({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim}) then {S(f'{p_a2}+3', p_iv)}{p_pc}={p_b2}+1 end "
            )
        elif op_name == "FOR_LOOP_1":
            body = (
                f"local {p_iv}={G(f'{p_a2}+3')}+1 "
                f"if {p_iv}<={G(f'{p_a2}+1')} then {S(f'{p_a2}+3', p_iv)}{p_pc}={p_b2}+1 end "
            )
        elif op_name == "TFOR_CALL":
            body = (
                f"local {p_itf}={G(p_a2)} local {p_stt}={G(f'{p_a2}+1')} local {p_ctl}={G(f'{p_a2}+2')} "
                f"{p_exec_canary}=0 "
                f"if type({p_itf})~='function' then local {p_x}=getmetatable({p_itf}) if type({p_x})=='table' and type({p_x}.__iter)=='function' then {p_itf},{p_stt},{p_ctl}={p_x}.__iter({p_itf}) elseif type({p_itf})=='table' then {p_itf},{p_stt},{p_ctl}=next,{p_itf},nil end {S(p_a2, p_itf)}{S(f'{p_a2}+1', p_stt)}{S(f'{p_a2}+2', p_ctl)}end "
                f"if {p_c2}==1 then local {p_r1}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}"
                f"elseif {p_c2}==2 then local {p_r1},{p_r2}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+4', p_r2)}{S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}"
                f"else local {p_res}={pack_v}({p_itf}({p_stt},{p_ctl})) "
                f"for {p_jj}=1,{p_c2} do {S(f'{p_a2}+2+{p_jj}', f'{p_res}[{p_jj}]')}end "
                f"{S(f'{p_a2}+2', f'{p_res}[1]')}end "
            )
        elif op_name == "TFOR_LOOP":
            body = f"if {G(p_a2)}==nil then {p_pc}={p_b2}+1 end "
        elif op_name == "TFOR_CALL_LOOP":
            body = (
                f"local {p_itf}={G(p_a2)} local {p_stt}={G(f'{p_a2}+1')} local {p_ctl}={G(f'{p_a2}+2')} "
                f"{p_exec_canary}=0 "
                f"if type({p_itf})~='function' then local {p_x}=getmetatable({p_itf}) if type({p_x})=='table' and type({p_x}.__iter)=='function' then {p_itf},{p_stt},{p_ctl}={p_x}.__iter({p_itf}) elseif type({p_itf})=='table' then {p_itf},{p_stt},{p_ctl}=next,{p_itf},nil end {S(p_a2, p_itf)}{S(f'{p_a2}+1', p_stt)}{S(f'{p_a2}+2', p_ctl)}end "
                f"if {p_c2}==1 then local {p_r1}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}if {p_r1}==nil then {p_pc}={p_b2}+1 end "
                f"elseif {p_c2}==2 then local {p_r1},{p_r2}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+4', p_r2)}{S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}if {p_r1}==nil then {p_pc}={p_b2}+1 end "
                f"else local {p_res}={pack_v}({p_itf}({p_stt},{p_ctl})) "
                f"for {p_jj}=1,{p_c2} do {S(f'{p_a2}+2+{p_jj}', f'{p_res}[{p_jj}]')}end "
                f"{S(f'{p_a2}+2', f'{p_res}[1]')}if {p_res}[1]==nil then {p_pc}={p_b2}+1 end end "
            )
        elif op_name == "CLOSE_UPVAL":
            if use_fast:
                body = f"if {p_rb} then local {p_x}={p_rb}[{p_a2}] if {p_x}~=nil then {p_vr}[{p_a2}]={p_x}.v {p_rb}[{p_a2}]=nil end end "
            else:
                body = f"local {p_x}={p_rb}[{p_a2}] if {p_x}~=nil then {p_vr}[{p_a2}]={p_x}.v {p_rb}[{p_a2}]=nil end "
        else:
            body = f"{trap_fn_v}() "
        if not fast_vm and op_name not in ("RETURN", "RETURN_NONE") and rng.random() < 0.35:
            body = f"if {p_pc}>=1 then {body}end "
        return body

    def build_decoy_handler():
        kind = rng.randint(0, 4)
        if kind == 0:
            return f"local {p_x}={G(p_b2)} {S(p_a2, p_x)}"
        elif kind == 1:
            return f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, p_x)}"
        elif kind == 2:
            return f"if not {G(p_a2)} then {p_pc}={p_b2}+1 end "
        elif kind == 3:
            return S(p_a2, f"({G(p_b2)} or 0)+({G(p_c2)} or 0)")
        return f"local {p_t}={G(p_b2)} if type({p_t})=='table' then {S(p_a2, f'{p_t}[{p_c2}]')}end "

    trap_fn_v = gen_name_fn()
    dispatch_items = []
    for _op_name, _op_vals in om.items():
        _vals = _op_vals if isinstance(_op_vals, list) else [_op_vals]
        for _ov in _vals:
            dispatch_items.append((_ov, build_op_handler(_op_name)))
    for _dv in decoy_op_nums:
        dispatch_items.append((_dv, build_decoy_handler()))
    dispatch_items.sort(key=lambda item: item[0])

    def build_bst(items):
        n = len(items)
        if n == 0:
            return f"{trap_fn_v}() "
        if n <= 3:
            parts = []
            for idx_item, (o_val, b_code) in enumerate(items):
                kw = "if" if idx_item == 0 else "elseif"
                parts.append(f"{kw} {p_op2}=={o_val} then {b_code}")
            parts.append(f"else {trap_fn_v}() end ")
            return "".join(parts)
        mid = n // 2
        pivot = items[mid][0]
        return f"if {p_op2}<{pivot} then {build_bst(items[:mid])}else {build_bst(items[mid:])}end "

    dispatch_tree = build_bst(dispatch_items)

    lua = (
        f"{prologue}"
        f"{buf_init}"
        f"{fmt_tbl_decl}"
        f"local function {trap_fn_v}() print({_hidden_str_lit('Melodie caught an illegal opcode modification :3', rng)}) error('',0) end "
        f"local {data_v}={dexpr} "
        f"local function {u16_v}({p_d},{p_i}) return {p_d}[{p_i}]+({p_d}[{p_i}+1]*256) end "
        f"local function {u16s_v}({p_d},{p_i}) local {p_v}={p_d}[{p_i}]+({p_d}[{p_i}+1]*256) if {p_v}>=32768 then {p_v}={p_v}-65536 end return {p_v} end "
        f"local function {uv_v}({p_d},{p_i}) "
        f"local {p_res}=0 local {p_st}=0 "
        f"while true do "
        f"local {p_x}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"{p_res}={p_res}+{lshift_e(band_e(p_x, 127), p_st)} "
        f"if {band_e(p_x, 128)}==0 then break end "
        f"{p_st}={p_st}+7 "
        f"end "
        f"return {p_res},{p_i} end "
        f"local {p_strpool} "
        f"local {p_bodystart} "
        f"do "
        f"local {p_poolseed}={data_v}[1] "
        f"local {p_poollen},{p_poolst}={uv_v}({data_v},2) "
        f"local {p_poolraw}={{}} "
        f"local {p_pst}={p_poolseed} local {p_ppv}={p_poolseed} "
        f"for {p_j}=0,{p_poollen}-1 do "
        f"local {p_ns}=({p_pst}*1103515245+12345)%256 "
        f"local {p_mk}={bxor_e(p_ns, f'({p_ppv}*31)%256')}%256 "
        f"{p_poolraw}[{p_j}+1]={bxor_e(f'{data_v}[{p_poolst}+{p_j}]', p_mk)}%256 "
        f"{p_pst}={p_ns} {p_ppv}={p_mk} "
        f"end "
        f"local {p_poolidx}=1 "
        f"local {p_poolcount} {p_poolcount},{p_poolidx}={uv_v}({p_poolraw},{p_poolidx}) "
        f"{p_strpool}={{}} "
        f"for {p_j}=1,{p_poolcount} do "
        f"local {p_poolslen},{p_ni}={uv_v}({p_poolraw},{p_poolidx}) "
        f"{p_poolidx}={p_ni} "
        f"local {p_poolstr}={{}} "
        f"for {p_k}=0,{p_poolslen}-1 do {p_poolstr}[{p_k}+1]=string.char({p_poolraw}[{p_poolidx}+{p_k}]) end "
        f"{p_poolidx}={p_poolidx}+{p_poolslen} "
        f"{p_strpool}[{p_j}]=table.concat({p_poolstr}) "
        f"end "
        f"{p_bodystart}={p_poolst}+{p_poollen} "
        f"end "
        f"local function {euv_v}({p_d},{p_i}) "
        f"local {p_eseed}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_estate}={p_eseed} local {p_eprev}={p_eseed} "
        f"local {p_eres}=0 local {p_esh}=0 "
        f"while true do "
        f"local {p_eraw}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_enewstate}=({p_estate}*1103515245+12345)%256 "
        f"local {p_emask}={bxor_e(p_enewstate, f'({p_eprev}*31)%256')}%256 "
        f"local {p_eb}={bxor_e(p_eraw, p_emask)}%256 "
        f"{p_estate}={p_enewstate} {p_eprev}={p_emask} "
        f"{p_eres}={p_eres}+{lshift_e(band_e(p_eb, 127), p_esh)} "
        f"if {band_e(p_eb, 128)}==0 then break end "
        f"{p_esh}={p_esh}+7 "
        f"end "
        f"return {p_eres},{p_i} end "
        f"local function {ldc_v}({p_d},{p_i}) "
        f"local {p_t}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"if {p_t}==0 then return nil,{p_i} "
        f"elseif {p_t}==1 then return {p_d}[{p_i}]==1,{p_i}+1 "
        f"elseif {p_t}==2 then "
        f"{f64_body}"
        f"end "
        f"if {p_t}==5 then "
        f"local {p_smv}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"if {p_smv}>=128 then {p_smv}={p_smv}-256 end "
        f"return {p_smv},{p_i} "
        f"end "
        f"if {p_t}==8 then "
        f"local {p_zz},{p_i}={uv_v}({p_d},{p_i}) "
        f"if {p_zz}%2==0 then return {idiv_e(p_zz, '2')},{p_i} else return -({idiv_e(f'({p_zz}+1)', '2')}),{p_i} end "
        f"end "
        f"if {p_t}==7 then "
        f"local {p_strref},{p_i}={uv_v}({p_d},{p_i}) "
        f"return {p_strpool}[{p_strref}+1],{p_i} "
        f"end "
        f"if {p_t}==6 then "
        f"{f32_body}"
        f"end "
        f"local {p_ln},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_s}={{}} for {p_j}=0,{p_ln}-1 do {p_s}[{p_j}+1]=string.char({p_d}[{p_i}+{p_j}]) end "
        f"return table.concat({p_s}),{p_i}+{p_ln} end "
        f"local function {dec_v}({p_d},{p_i},{p_ln},{p_rst},{p_rpv}) "
        f"local {p_out}={{}} "
        f"for {p_j}=0,{p_ln}-1 do "
        f"local {p_raw}={p_d}[{p_i}+{p_j}] "
        f"local {p_newstate}=({p_rst}*1103515245+12345)%256 "
        f"local {p_mask}={bxor_e(p_newstate, f'({p_rpv}*31)%256')}%256 "
        f"local {p_rv}={bxor_e(p_raw, p_mask)}%256 "
        f"{p_out}[{p_j}+1]={p_rv} "
        f"{p_rst}={p_newstate} {p_rpv}={p_rv} "
        f"end "
        f"return {p_out},{p_rst},{p_rpv} end "
        f"local function {ldi_v}({p_d},{p_i},{p_op}) "
        f"local {p_a},{p_b},{p_cc}=nil,nil,nil "
        f"local {p_o}={p_op} "
        f"{ldi_cases()} "
        f"return {{{p_op},{p_a},{p_b},{p_cc}}},{p_i} end "
        f"local function {ldp_v}({p_d},{p_i}) "
        f"local {p_isvararg}={p_d}[{p_i}]==1 local {p_params}={p_d}[{p_i}+1] {p_i}={p_i}+2 "
        f"local {p_nupvals} {p_nupvals},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_updescs}={{}} "
        f"for {p_loopu}=1,{p_nupvals} do "
        f"local {p_kind}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_idx} {p_idx},{p_i}={uv_v}({p_d},{p_i}) "
        f"{p_updescs}[#{p_updescs}+1]={{kind={p_kind},idx={p_idx}}} "
        f"end "
        f"local {p_nprotos} {p_nprotos},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_protos}={{}} "
        f"for {p_loopp}=1,{p_nprotos} do "
        f"local {p_sz} {p_sz},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_p},{p_ni}={ldp_v}({p_d},{p_i}) {p_i}={p_ni} "
        f"{p_protos}[#{p_protos}+1]={p_p} "
        f"end "
        f"local {p_nconsts} {p_nconsts},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_pseed}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_cblen} {p_cblen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_cbb}={{}} "
        f"local {p_rstate}={p_pseed} local {p_rprev}={p_pseed} "
        f"for {p_ci}=1,{p_cblen} do "
        f"local {p_newstate}=({p_rstate}*1103515245+12345)%256 "
        f"local {p_mask}={bxor_e(p_newstate, f'({p_rprev}*31)%256')}%256 "
        f"local {p_rawc}={bxor_e(f'{p_d}[{p_i}+{p_ci}-1]', p_mask)}%256 "
        f"{p_cbb}[{p_ci}]={p_rawc} "
        f"{p_rstate}={p_newstate} {p_rprev}={p_mask} "
        f"end "
        f"{p_i}={p_i}+{p_cblen} "
        f"local {p_cbi}=1 "
        f"local {c_raw_v}={{}} "
        f"for {p_ci}=1,{p_nconsts} do local {p_cv},{p_ni}={ldc_v}({p_cbb},{p_cbi}) {c_raw_v}[{p_ci}]={p_cv} {p_cbi}={p_ni} end "
        f"local {p_consts}=setmetatable({{}},{{__index={c_raw_v},__newindex=function() error({_hidden_str_lit('Melodie: constant pool is protected and read-only', rng)},0) end,__tostring=function() return {_hidden_str_lit('Melodie: encrypted constant container', rng)} end,__metatable=false}}) "
        f"local {p_nins} {p_nins},{p_i}={euv_v}({p_d},{p_i}) "
        f"local {p_pseed2}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_marker}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_dmarker}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_opslen} {p_opslen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_opsbytes},{p_rst},{p_rpv}={dec_v}({p_d},{p_i},{p_opslen},{p_pseed2},{p_pseed2}) "
        f"{p_i}={p_i}+{p_opslen} "
        f"local {p_dictlen} {p_dictlen},{p_i}={uv_v}({p_d},{p_i}) "
        f"local {p_dictbytes},{p_rst},{p_rpv}={dec_v}({p_d},{p_i},{p_dictlen},{p_rst},{p_rpv}) "
        f"{p_i}={p_i}+{p_dictlen} "
        f"local {p_dn} {p_dn},{p_dfi}={uv_v}({p_dictbytes},1) "
        f"local {p_dictionary}={{}} "
        f"for {p_dk}=1,{p_dn} do "
        f"local {p_dplen} {p_dplen},{p_dfi}={uv_v}({p_dictbytes},{p_dfi}) "
        f"local {p_dpat}={{}} "
        f"for {p_j}=1,{p_dplen} do {p_dpat}[{p_j}]={p_dictbytes}[{p_dfi}] {p_dfi}={p_dfi}+1 end "
        f"{p_dictionary}[{p_dk}]={p_dpat} "
        f"end "
        f"local {p_flatstream}={{}} "
        f"{p_fi}=1 "
        f"while {p_fi}<=#{p_opsbytes} do "
        f"local {p_v}={p_opsbytes}[{p_fi}] "
        f"if {p_v}=={p_dmarker} then "
        f"local {p_didx}={p_opsbytes}[{p_fi}+1] "
        f"local {p_dpat}={p_dictionary}[{p_didx}+1] "
        f"for {p_j}=1,#{p_dpat} do {p_flatstream}[#{p_flatstream}+1]={p_dpat}[{p_j}] end "
        f"{p_fi}={p_fi}+3 "
        f"else "
        f"{p_flatstream}[#{p_flatstream}+1]={p_v} "
        f"{p_fi}={p_fi}+1 "
        f"end "
        f"end "
        f"local {p_ops}={{}} "
        f"{p_rlei}=1 "
        f"while #{p_ops}<{p_nins} and {p_rlei}<=#{p_flatstream} do "
        f"local {p_v}={p_flatstream}[{p_rlei}] "
        f"if {p_v}=={p_marker} then "
        f"local {p_rop}={p_flatstream}[{p_rlei}+1] "
        f"local {p_rcount}={p_flatstream}[{p_rlei}+2] "
        f"for {p_rk}=1,{p_rcount} do if #{p_ops}>={p_nins} then break end {p_ops}[#{p_ops}+1]={p_rop} end "
        f"{p_rlei}={p_rlei}+3 "
        f"else "
        f"{p_ops}[#{p_ops}+1]={p_v} "
        f"{p_rlei}={p_rlei}+1 "
        f"end "
        f"end "
        f"local {p_ins}={{}} "
        f"for {p_ii}=1,{p_nins} do "
        f"local {p_iv},{p_ni}={ldi_v}({p_d},{p_i},{p_ops}[{p_ii}]) "
        f"{p_ins}[{p_ii}]={p_iv} {p_i}={p_ni} "
        f"end "
        f"return {{is_vararg={p_isvararg},params={p_params},updescs={p_updescs},protos={p_protos},consts={p_consts},ins={p_ins}}},{p_i} end "
        f"local {env_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
        + (f"local {p_vmcp}=setmetatable({{}},{{__mode='k'}}) local {p_vmub}=setmetatable({{}},{{__mode='k'}}) local {p_fpool}={{}} " if use_fast else "") +
        f"local function {idchk_v}({p_idfn}) "
        f"return false end "

        f"local function {exec_v}({p_proto},{ubox_v},...) "
        f"local {p_vr}={{}} "
        f"local {p_rb}={{}} "
        f"local {p_vtop}=0 "
        f"local {args_v}={{...}} "
        f"local {nargs_v}=select('#',...) "
        f"local {p_va}={{}} "
        f"local {p_van}=0 "
        f"if {p_proto}.{f_va} then "
        f"for {i_v}={p_proto}.{f_pr}+1,{nargs_v} do {p_va}[{i_v}-{p_proto}.{f_pr}]={args_v}[{i_v}] end "
        f"{p_van}={nargs_v}-{p_proto}.{f_pr} if {p_van}<0 then {p_van}=0 end "
        f"end "
        f"for {i_v}=1,{p_proto}.{f_pr} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
        f"local {consts_v}={p_proto}.{f_ct} "
        f"local {p_ins}={p_proto}.{f_in} "
        f"local {protos_v}={p_proto}.{f_pt} "
        f"local function {p_getreg}({p_regparam}) local {p_x}={p_rb}[{p_regparam}] if {p_x}~=nil then return {p_x}.v end return {p_vr}[{p_regparam}] end "
        f"local function {p_setreg}({p_regparam},{p_val}) local {p_x}={p_rb}[{p_regparam}] if {p_x}~=nil then {p_x}.v={p_val} else {p_vr}[{p_regparam}]={p_val} end end "
        f"local function {p_boxreg}({p_regparam}) "
        f"local {p_x}={p_rb}[{p_regparam}] "
        f"if {p_x}==nil then {p_x}={{v={p_vr}[{p_regparam}]}} {p_rb}[{p_regparam}]={p_x} end "
        f"return {p_x} end "
        f"local {p_pc}=1 "
        f"while {p_pc}<=#{p_ins} do "
        + (
            f"if {detect_var} then "
            f"local {p_tj1}={rng.randint(1000,9999)} "
            f"local {p_tj2}={p_tj1}+{rng.randint(1000,9999)} "
            f"local {p_tj3}=true "
            f"while {p_tj3} do {p_tj2}={p_tj2}+1 end "
            f"end "
            if detect_var else ""
        ) +
        f"local {p_rd}={p_ins}[{p_pc}] "
        f"local {p_op2}={p_rd}[1] local {p_a2}={p_rd}[2] local {p_b2}={p_rd}[3] local {p_c2}={p_rd}[4] "
        f"{p_pc}={p_pc}+1 "
        f"if {O('LOAD_CONST')} then {p_setreg}({p_a2},{consts_v}[{p_b2}+1]) "
        f"elseif {O('LOAD_VAR')} then {p_setreg}({p_a2},{p_getreg}({p_b2})) "
        f"elseif {O('SET_VAR')} then {p_setreg}({p_b2},{p_getreg}({p_a2})) "
        f"elseif {O('LOAD_GLOBAL')} then {p_setreg}({p_a2},{env_v}[{consts_v}[{p_b2}+1]]) "
        f"elseif {O('SET_GLOBAL')} then {env_v}[{consts_v}[{p_a2}+1]]={p_getreg}({p_b2}) "
        f"elseif {O('LOAD_UPVAL')} then "
        f"local {p_x}={ubox_v}[{p_b2}] "
        f"if {p_x} then {p_setreg}({p_a2},{p_x}.v) else {p_setreg}({p_a2},nil) end "
        f"elseif {O('SET_UPVAL')} then "
        f"local {p_x}={ubox_v}[{p_a2}] "
        f"if {p_x} then {p_x}.v={p_getreg}({p_b2}) end "
        f"elseif {O('GET_TABLE')} then {p_setreg}({p_a2},{p_getreg}({p_b2})[{p_getreg}({p_c2})]) "
        f"elseif {O('SET_TABLE')} then {p_getreg}({p_a2})[{p_getreg}({p_b2})]={p_getreg}({p_c2}) "
        f"elseif {O('NEW_TABLE')} then {p_setreg}({p_a2},{{}}) "
        f"elseif {O('SET_LIST')} then {p_getreg}({p_a2})[{consts_v}[{p_b2}+1]]={p_getreg}({p_c2}) "
        f"elseif {O('SET_LIST_MULTI')} then "
        f"local {p_jj}={p_b2} local {p_kk}={consts_v}[{p_c2}+1] "
        f"local {p_t}={p_getreg}({p_a2}) "
        f"while {p_jj}<{p_vtop} do {p_t}[{p_kk}]={p_getreg}({p_jj}) {p_kk}={p_kk}+1 {p_jj}={p_jj}+1 end "
        f"elseif {O('GET_FIELD')} then {p_setreg}({p_a2},{p_getreg}({p_b2})[{consts_v}[{p_c2}+1]]) "
        f"elseif {O('SET_FIELD')} then {p_getreg}({p_a2})[{consts_v}[{p_b2}+1]]={p_getreg}({p_c2}) "
        f"elseif {O('ADD')} then {p_setreg}({p_a2},{p_getreg}({p_b2})+{p_getreg}({p_c2})) "
        f"elseif {O('SUB')} then {p_setreg}({p_a2},{p_getreg}({p_b2})-{p_getreg}({p_c2})) "
        f"elseif {O('MUL')} then {p_setreg}({p_a2},{p_getreg}({p_b2})*{p_getreg}({p_c2})) "
        f"elseif {O('DIV')} then {p_setreg}({p_a2},{p_getreg}({p_b2})/{p_getreg}({p_c2})) "
        f"elseif {O('MOD')} then {p_setreg}({p_a2},{p_getreg}({p_b2})%{p_getreg}({p_c2})) "
        f"elseif {O('POW')} then {p_setreg}({p_a2},{p_getreg}({p_b2})^{p_getreg}({p_c2})) "
        f"elseif {O('CONCAT')} then {p_setreg}({p_a2},{p_getreg}({p_b2})..{p_getreg}({p_c2})) "
        f"elseif {O('IDIV')} then {p_setreg}({p_a2},{idiv_e(f'{p_getreg}({p_b2})', f'{p_getreg}({p_c2})')}) "
        f"elseif {O('BAND')} then {p_setreg}({p_a2},{band_e(f'{p_getreg}({p_b2})', f'{p_getreg}({p_c2})')}) "
        f"elseif {O('BOR')} then {p_setreg}({p_a2},{bor_e(f'{p_getreg}({p_b2})', f'{p_getreg}({p_c2})')}) "
        f"elseif {O('BXOR')} then {p_setreg}({p_a2},{bxor_e(f'{p_getreg}({p_b2})', f'{p_getreg}({p_c2})')}) "
        f"elseif {O('BNOT')} then {p_setreg}({p_a2},{bnot_e(f'{p_getreg}({p_b2})')}) "
        f"elseif {O('SHL')} then {p_setreg}({p_a2},{lshift_e(f'{p_getreg}({p_b2})', f'{p_getreg}({p_c2})')}) "
        f"elseif {O('SHR')} then {p_setreg}({p_a2},{rshift_e(f'{p_getreg}({p_b2})', f'{p_getreg}({p_c2})')}) "
        f"elseif {O('UNM')} then {p_setreg}({p_a2},-{p_getreg}({p_b2})) "
        f"elseif {O('LEN')} then {p_setreg}({p_a2},#{p_getreg}({p_b2})) "
        f"elseif {O('NOT')} then {p_setreg}({p_a2},not {p_getreg}({p_b2})) "
        f"elseif {O('AND')} then "
        f"if not {p_getreg}({p_b2}) then {p_setreg}({p_a2},{p_getreg}({p_b2})) else {p_setreg}({p_a2},{p_getreg}({p_c2})) end "
        f"elseif {O('OR')} then "
        f"if {p_getreg}({p_b2}) then {p_setreg}({p_a2},{p_getreg}({p_b2})) else {p_setreg}({p_a2},{p_getreg}({p_c2})) end "
        f"elseif {O('EQ')} then {p_setreg}({p_a2},({p_getreg}({p_b2})=={p_getreg}({p_c2}))) "
        f"elseif {O('NE')} then {p_setreg}({p_a2},({p_getreg}({p_b2})~={p_getreg}({p_c2}))) "
        f"elseif {O('LT')} then {p_setreg}({p_a2},({p_getreg}({p_b2})<{p_getreg}({p_c2}))) "
        f"elseif {O('LE')} then {p_setreg}({p_a2},({p_getreg}({p_b2})<={p_getreg}({p_c2}))) "
        f"elseif {O('GT')} then {p_setreg}({p_a2},({p_getreg}({p_b2})>{p_getreg}({p_c2}))) "
        f"elseif {O('GE')} then {p_setreg}({p_a2},({p_getreg}({p_b2})>={p_getreg}({p_c2}))) "
        f"elseif {O('JUMP')} then {p_pc}={p_a2}+1 "
        f"elseif {O('JUMP_REG')} then {p_pc}=({p_getreg}({p_a2}) or #{p_ins})+1 "
        f"elseif {O('JUMP_FALSE')} then if not {p_getreg}({p_a2}) then {p_pc}={p_b2}+1 end "
        f"elseif {O('JUMP_TRUE')} then if {p_getreg}({p_a2}) then {p_pc}={p_b2}+1 end "
        f"elseif {O('JUMP_FALSE_NK')} then if not {p_getreg}({p_a2}) then {p_pc}={p_b2}+1 end "
        f"elseif {O('JUMP_TRUE_NK')} then if {p_getreg}({p_a2}) then {p_pc}={p_b2}+1 end "
        f"elseif {O('CALL')} then "
        f"local {p_fnv}={p_getreg}({p_a2}) local {p_nargs2}={p_b2} local {p_nret}={p_c2} "
        f"local {p_callargs}={{}} local {p_ncallargs}=0 "
        f"if {p_nargs2}==255 then "
        f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={p_getreg}({p_jj}) {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
        f"{p_ncallargs}={p_kk}-1 "
        f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={p_getreg}({p_a2}+{p_jj}) end {p_ncallargs}={p_nargs2} end "
        f"if type({p_fnv})=='function' or type({p_fnv})=='table' or type({p_fnv})=='userdata' then "
        f"if {idchk_v}({p_fnv}) then {detect_taint}for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end return end "
        f"local {p_res}={pack_v}({p_fnv}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
        f"if {p_nret}==255 then "
        f"for {p_jj}=1,{p_res}.n do {p_setreg}({p_a2}+{p_jj}-1,{p_res}[{p_jj}]) end "
        f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {p_setreg}({p_jj},nil) end end "
        f"{p_vtop}={p_a2}+{p_res}.n "
        f"elseif {p_nret}>0 then {p_setreg}({p_a2},{p_res}[1]) end "
        f"else error('attempt to call a '..type({p_fnv})..' value',0) end "
        f"elseif {O('CALL_METHOD')} then "
        f"local {p_objv}={p_getreg}({p_a2}) local {p_mkey}={consts_v}[{p_b2}+1] "
        f"local {p_rawc}={p_c2} local {p_multi}=false "
        f"if {p_rawc}>=256 then {p_multi}=true {p_rawc}={p_rawc}-256 end "
        f"local {p_nargs2}={p_rawc} "
        f"local {p_mfn}={p_objv}[{p_mkey}] "
        f"local {p_callargs}={{{p_objv}}} local {p_ncallargs}=1 "
        f"if {p_nargs2}==255 then "
        f"local {p_jj}={p_a2}+1 local {p_kk}=2 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={p_getreg}({p_jj}) {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
        f"{p_ncallargs}={p_kk}-1 "
        f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}+1]={p_getreg}({p_a2}+{p_jj}) end {p_ncallargs}=1+{p_nargs2} end "
        f"if type({p_mfn})=='function' then "
        f"if {idchk_v}({p_mfn}) then {detect_taint}for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end return end "
        f"local {p_res}={pack_v}({p_mfn}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
        f"if {p_multi} then "
        f"for {p_jj}=1,{p_res}.n do {p_setreg}({p_a2}+{p_jj}-1,{p_res}[{p_jj}]) end "
        f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {p_setreg}({p_jj},nil) end end "
        f"{p_vtop}={p_a2}+{p_res}.n "
        f"elseif {p_res}.n>=1 then {p_setreg}({p_a2},{p_res}[1]) else {p_setreg}({p_a2},nil) end "
        f"else error('attempt to call a '..type({p_mfn})..' value',0) end "
        f"elseif {O('RETURN')} then "
        f"local {p_rbb}={p_a2} local {p_nret}={p_b2} "
        f"if {p_nret}==1 then local {p_res}={p_getreg}({p_rbb}) for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end return {p_res} "
        f"elseif {p_nret}==0 then for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end return "
        f"elseif {p_nret}==255 then "
        f"local {p_res}={{}} local {p_jj}=0 "
        f"while {p_rbb}+{p_jj}<{p_vtop} do {p_res}[{p_jj}+1]={p_getreg}({p_rbb}+{p_jj}) {p_jj}={p_jj}+1 end "
        f"for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end "
        f"return {unpack_v}({p_res}) "
        f"else local {p_res}={{}} for {p_jj}=0,{p_nret}-1 do {p_res}[{p_jj}+1]={p_getreg}({p_rbb}+{p_jj}) end "
        f"for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end "
        f"return {unpack_v}({p_res}) end "
        f"elseif {O('RETURN_NONE')} then for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end return "
        f"elseif {O('VARARG')} then "
        f"local {p_nret}={p_b2} "
        f"if {p_nret}==255 then for {p_jj}=1,{p_van} do {p_setreg}({p_a2}+{p_jj}-1,{p_va}[{p_jj}]) end "
        f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_van} and {p_jj}<65536 then {p_setreg}({p_jj},nil) end end "
        f"{p_vtop}={p_a2}+{p_van} "
        f"elseif {p_nret}==1 then {p_setreg}({p_a2},{p_va}[1]) end "
        f"elseif {O('CLOSURE')} then "
        f"local {p_cp}={protos_v}[{p_b2}+1] "
        f"local {p_childubox}={{}} "
        f"for {p_ii}=1,#{p_cp}.{f_up} do "
        f"local {p_ud}={p_cp}.{f_up}[{p_ii}] "
        f"if {p_ud}.kind==0 then {p_childubox}[{p_ii}-1]={p_boxreg}({p_ud}.idx) "
        f"else {p_childubox}[{p_ii}-1]={ubox_v}[{p_ud}.idx] end "
        f"end "
        f"{p_setreg}({p_a2},function(...) return {exec_v}({p_cp},{p_childubox},...) end) "
        f"elseif {O('FOR_PREP')} then "
        f"local {p_iv}={p_getreg}({p_a2}) local {p_lim}={p_getreg}({p_a2}+1) local {p_st}={p_getreg}({p_a2}+2) "
        f"if not(({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim})) then {p_pc}={p_b2}+1 "
        f"else {p_setreg}({p_a2}+3,{p_iv}) end "
        f"elseif {O('FOR_LOOP')} then "
        f"local {p_iv}={p_getreg}({p_a2}+3)+{p_getreg}({p_a2}+2) "
        f"local {p_lim}={p_getreg}({p_a2}+1) local {p_st}={p_getreg}({p_a2}+2) "
        f"if ({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim}) then {p_setreg}({p_a2}+3,{p_iv}) {p_pc}={p_b2}+1 end "
        f"elseif {O('TFOR_CALL')} then "
        f"local {p_itf}={p_getreg}({p_a2}) local {p_stt}={p_getreg}({p_a2}+1) local {p_ctl}={p_getreg}({p_a2}+2) "
        f"if type({p_itf})~='function' then local {p_x}=getmetatable({p_itf}) if type({p_x})=='table' and type({p_x}.__iter)=='function' then {p_itf},{p_stt},{p_ctl}={p_x}.__iter({p_itf}) elseif type({p_itf})=='table' then {p_itf},{p_stt},{p_ctl}=next,{p_itf},nil end {p_setreg}({p_a2},{p_itf}) {p_setreg}({p_a2}+1,{p_stt}) {p_setreg}({p_a2}+2,{p_ctl}) end "
        f"if {p_c2}==1 then local {p_r1}={p_itf}({p_stt},{p_ctl}) {p_setreg}({p_a2}+3,{p_r1}) {p_setreg}({p_a2}+2,{p_r1}) "
        f"elseif {p_c2}==2 then local {p_r1},{p_r2}={p_itf}({p_stt},{p_ctl}) {p_setreg}({p_a2}+4,{p_r2}) {p_setreg}({p_a2}+3,{p_r1}) {p_setreg}({p_a2}+2,{p_r1}) "
        f"else local {p_res}={pack_v}({p_itf}({p_stt},{p_ctl})) "
        f"for {p_jj}=1,{p_c2} do {p_setreg}({p_a2}+2+{p_jj},{p_res}[{p_jj}]) end "
        f"{p_setreg}({p_a2}+2,{p_res}[1]) end "
        f"elseif {O('TFOR_LOOP')} then "
        f"if {p_getreg}({p_a2})==nil then {p_pc}={p_b2}+1 end "
        f"elseif {O('CLOSE_UPVAL')} then "
        f"local {p_x}={p_rb}[{p_a2}] if {p_x}~=nil then {p_vr}[{p_a2}]={p_x}.v {p_rb}[{p_a2}]=nil end "
        f"elseif {O('MOVE')} then {p_setreg}({p_a2},{p_getreg}({p_b2})) "
        f"else "
        f"print({_hidden_str_lit('Melodie caught an illegal opcode modification :3', rng)}) "
        f"error('',0) "
        f"end "
        f"end "
        f"for {p_jj}=0,#{p_vr} do {p_vr}[{p_jj}]=nil end "
        f"end "

        f"local {fn_v} "
        f"do local {i_v},{j_v}={ldp_v}({data_v},{p_bodystart}) {data_v}=nil "
        + (f"local {p_efn}=if {i_v}.{f_hascaps} then {exec_v} else {exec_nc_v} if {i_v}.{f_va} or {i_v}.{f_pr}>4 then {fn_v}=function(...) return {p_efn}({i_v},{{}},{{n=select('#',...),...}}) end else {fn_v}=function({p_a1},{p_a2p},{p_a3},{p_a4}) return {p_efn}({i_v},{{}},{p_a1},{p_a2p},{p_a3},{p_a4}) end end end " if use_fast else f"{fn_v}=function(...) return {exec_v}({i_v},{{}},...) end end ") +
        f"return {fn_v}(...) "
    )
    return lua
def bytecode_to_lua_legacy(bytecode, rng, gen_name_fn, opmap=None, data_expr=None, detect_var=None, key_expr=None, target="luau", fast_vm=False):
    N = gen_name_fn
    prims = _get_vm_dialect_prims(target, N)
    prologue = prims["prologue"]
    unpack_v = prims["unpack"]
    pack_v = prims["pack"]
    band_e = prims["band"]
    bor_e = prims["bor"]
    bxor_e = prims["bxor"]
    bnot_e = prims["bnot"]
    lshift_e = prims["lshift"]
    rshift_e = prims["rshift"]
    idiv_e = prims["idiv"]
    data_v    = N(); u16_v     = N(); u16s_v    = N(); ldc_v     = N()
    ldi_v     = N(); ldp_v     = N(); consts_v  = N()
    protos_v  = N(); env_v     = N(); mk_v      = N(); fn_v      = N()
    args_v    = N(); i_v       = N(); j_v       = N(); nargs_v   = N()
    exec_v    = N()
    ok_v      = N(); err_v     = N()
    ubox_v    = N(); upidx_v   = N()

    p_d = N(); p_i = N(); p_v = N(); p_t = N(); p_j = N(); p_s = N(); p_k = N()
    p_bytes = N(); p_sign = N(); p_exp = N(); p_mant = N(); p_n = N(); p_ln = N()
    p_f32b = N(); p_f32sign = N(); p_f32exp = N(); p_f32mant = N(); p_f32n = N()
    p_raw = N(); p_newstate = N(); p_mask = N(); p_op = N(); p_a = N(); p_b = N(); p_cc = N(); p_o = N()
    p_rstate = N(); p_rprev = N()
    p_isvararg = N(); p_params = N(); p_nupvals = N(); p_updescs = N(); p_kind = N(); p_idx = N()
    p_loopu = N(); p_loopp = N()
    p_nprotos = N(); p_protos = N(); p_sz = N(); p_p = N(); p_ni = N()
    p_nconsts = N(); p_consts = N(); p_ci = N(); p_cv = N()
    p_nins = N(); p_pseed = N(); p_ins = N(); p_ii = N(); p_iv = N(); p_ns = N(); p_np = N()
    p_ubox = N(); p_vr = N(); p_rb = N(); p_args = N(); p_nargs = N(); p_va = N(); p_van = N()
    p_x = N(); p_val = N(); p_r = N()
    p_pc = N(); p_rd = N(); p_op2 = N(); p_a2 = N(); p_b2 = N(); p_c2 = N()
    p_fnv = N(); p_nargs2 = N(); p_nret = N(); p_callargs = N(); p_ncallargs = N(); p_jj = N(); p_kk = N(); p_res = N()
    idchk_v = N(); p_idfn = N(); p_idok1 = N(); p_idsrc = N(); p_idok2 = N(); p_idups = N(); p_idok3 = N(); p_idisl = N(); p_idok4 = N(); p_idisf = N()
    detect_taint = f"{detect_var}=true " if detect_var else ""
    p_objv = N(); p_mkey = N(); p_rawc = N(); p_multi = N(); p_mfn = N()
    p_cp = N(); p_childubox = N(); p_ud = N(); p_itf = N(); p_stt = N(); p_ctl = N(); p_r1 = N(); p_r2 = N()
    p_rbb = N(); p_getreg = N(); p_setreg = N(); p_boxreg = N(); p_proto = N()
    p_vtop = N()
    p_lim = N(); p_st = N()
    p_regparam = N()
    p_tj1 = N(); p_tj2 = N(); p_tj3 = N()
    p_cblen = N(); p_cbb = N(); p_cbi = N(); p_pseed2 = N(); p_rstate2 = N(); p_rprev2 = N()
    p_smv = N()
    p_zz = N(); p_zsh = N(); p_zb = N()
    c_raw_v = N()
    use_fast = fast_vm and target in ("luau", "roblox")
    p_hasrb = N(); p_sv = N()
    p_iop = N(); p_ia = N(); p_ib = N(); p_ic = N(); p_nins2 = N()
    p_a_tmp = N(); p_b_tmp = N(); p_c_tmp = N()
    p_vmcp = N(); p_vmub = N(); p_mcp = N(); p_fnt = N(); p_np = N()
    p_fpool = N(); p_fplen = N()
    p_norm = N(); f_hascaps = N(); p_hascaps = N(); p_nop = N()
    p_a1 = N(); p_a2p = N(); p_a3 = N(); p_a4 = N()
    exec_nc_v = N(); p_efn = N()
    rel_vr = ""
    p_exec_canary = N()

    def G(r):
        if use_fast:
            return f"(if {p_rb} and {p_rb}[{r}]~=nil then {p_rb}[{r}].v else {p_vr}[{r}])"
        return f"{p_getreg}({r})"

    def S(r, val):
        if use_fast:
            return f"local {p_sv}={val} if {p_rb} and {p_rb}[{r}]~=nil then {p_rb}[{r}].v={p_sv} else {p_vr}[{r}]={p_sv} end "
        return f"{p_setreg}({r},{val}) "
    p_strref = N(); p_strpool = N(); p_poolseed = N(); p_poollen = N(); p_poolraw = N()
    p_poolcount = N(); p_poolidx = N(); p_poolslen = N(); p_poolstr = N(); p_poolst = N(); p_poolpv = N()
    p_bodystart = N(); p_pst = N(); p_ppv = N(); p_ns = N(); p_mk = N()
    dec_v = N()
    p_marker = N(); p_dmarker = N(); p_opslen = N(); p_dictlen = N()
    p_opsbytes = N(); p_dictbytes = N(); p_rst = N(); p_rpv = N()
    p_dictionary = N(); p_dn = N(); p_dplen = N(); p_dflat = N(); p_dfi = N(); p_dpat = N()
    p_flatstream = N(); p_fi = N(); p_ops = N(); p_didx = N(); p_dcount = N(); p_dk = N()
    p_rlei = N(); p_rop = N(); p_rcount = N(); p_rk = N()
    p_out = N()
    p_fi = N()
    p_rv = N()
    p_fdictmarker = N(); p_fielddictlen = N(); p_fielddictbytes = N(); p_fielddict = N()
    p_fdn = N(); p_fdfi = N(); p_fdop = N(); p_fdflen = N(); p_fdfields = N(); p_fdk = N()
    p_fieldslen = N(); p_fieldsbytes = N(); p_fpos = N()
    p_logops = N(); p_lk = N(); p_lo = N(); p_fdidx = N(); p_fdent = N()

    raw_om = opmap if opmap is not None else _DEFAULT_OPMAP
    macro_defs = raw_om.get('__macros__', {})
    om = {k: v for k, v in raw_om.items() if k != '__macros__'}
    def O(name):
        return " or ".join(f"{p_op2}=={v}" for v in om[name])
    def OV(name):
        return om[name][0]

    uv_v = N()
    euv_v = N()
    p_eseed = N(); p_estate = N(); p_eprev = N(); p_eres = N(); p_esh = N()
    p_eraw = N(); p_enewstate = N(); p_emask = N(); p_eb = N()

    AB2  = f"{p_a}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 {p_b}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
    AB2C = f"{p_a}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 {p_b}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 {p_cc}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
    A2   = f"{p_a}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "

    def ldi_cases():
        groups_ab2 = [
            ('LOAD_CONST','LOAD_VAR','SET_VAR','LOAD_GLOBAL','SET_GLOBAL','CLOSURE'),
            ('LOAD_UPVAL','SET_UPVAL'),
            ('RETURN','VARARG'),
            ('JUMP_FALSE','JUMP_TRUE','JUMP_FALSE_NK','JUMP_TRUE_NK'),
            ('UNM','LEN','NOT','BNOT'),
            ('FOR_PREP','FOR_LOOP','FOR_LOOP_1','TFOR_LOOP'),
            ('DUP','MOVE'),
        ]
        groups_ab2c = [
            ('GET_TABLE','SET_TABLE','SET_LIST'),
            ('SET_LIST_MULTI',),
            ('GET_FIELD','SET_FIELD'),
            ('ADD','SUB','MUL','DIV','MOD','POW','CONCAT','IDIV','AND','OR',
             'BAND','BOR','BXOR','SHL','SHR'),
            ('EQ','NE','LT','LE','GT','GE'),
            ('ADD_K','SUB_K','MUL_K','DIV_K','MOD_K','EQ_K','NE_K','LT_K','LE_K','GT_K','GE_K','JFALSE_EQ_K','JFALSE_NE_K','JFALSE_LT_K','JFALSE_LE_K','JFALSE_GT_K','JFALSE_GE_K'),
            ('CALL','CALL_METHOD','TAIL_CALL_1','CALL_1_R','CALL_2_R','CALL_3_R'),
            ('TFOR_CALL','TFOR_CALL_LOOP'),
            ('MUL_ADD','ADD_MOD_K','MUL_MOD_K','MUL_ADD_K','ADD_K_MUL','MUL_K_ADD','MOD_K_RET','MOD_U','ADD_MOD_U','MUL_MOD_U','JFALSE_GT_U','JFALSE_LT_U','JFALSE_EQ_U','OR_K'),
        ]
        groups_a2 = [('NEW_TABLE',), ('RETURN_NONE',), ('POP',), ('JUMP',), ('JUMP_REG',), ('CLOSE_UPVAL',)]
        if macro_defs:
            groups_a2.append(tuple(macro_defs.keys()))

        lines = []
        first = True
        for grp in groups_ab2:
            cond = " or ".join(f"{p_o}=={v}" for n in grp for v in om[n])
            kw = "if" if first else "elseif"
            lines.append(f"{kw} {cond} then {AB2}")
            first = False
        for grp in groups_ab2c:
            cond = " or ".join(f"{p_o}=={v}" for n in grp for v in om[n])
            lines.append(f"elseif {cond} then {AB2C}")
        for grp in groups_a2:
            cond = " or ".join(f"{p_o}=={v}" for n in grp for v in om[n])
            lines.append(f"elseif {cond} then {A2}")
        lines.append("end")
        return " ".join(lines)

    dexpr = data_expr if data_expr is not None else "{}"

    use_buf = target in ("luau", "roblox")
    buf_scratch_v = gen_name_fn() if use_buf else ""
    band_v = N() if use_buf else ""
    rshift_v = N() if use_buf else ""
    buf_init = (f"local {buf_scratch_v}=buffer.create(8) local {band_v}=bit32.band local {rshift_v}=bit32.rshift ") if use_buf else ""
    f64_body = (
        f"for {p_j}=0,7 do buffer.writeu8({buf_scratch_v},{p_j},{p_d}[{p_i}+{p_j}]) end "
        f"return buffer.readf64({buf_scratch_v},0),{p_i}+8 "
        if use_buf else
        f"local {p_bytes}={{}} for {p_j}=0,7 do {p_bytes}[{p_j}+1]={p_d}[{p_i}+{p_j}] end {p_i}={p_i}+8 "
        f"local {p_sign}={p_bytes}[8]>=128 and 1 or 0 "
        f"local {p_exp}=(({p_bytes}[8]%128)*16)+math.floor({p_bytes}[7]/16) "
        f"local {p_mant}={p_bytes}[7]%16 "
        f"for {p_j}=6,1,-1 do {p_mant}={p_mant}*256+{p_bytes}[{p_j}] end "
        f"if {p_exp}==2047 then "
        f"if {p_mant}==0 then return ({p_sign}==1 and -math.huge or math.huge),{p_i} "
        f"else return (0/0),{p_i} end end "
        f"local {p_n} "
        f"if {p_exp}==0 then {p_n}={p_mant}*(2^(-1074)) "
        f"else {p_n}=(1+{p_mant}*(2^(-52)))*(2^({p_exp}-1023)) end "
        f"return ({p_sign}==1 and -{p_n} or {p_n}),{p_i} "
    )
    f32_body = (
        f"for {p_j}=0,3 do buffer.writeu8({buf_scratch_v},{p_j},{p_d}[{p_i}+{p_j}]) end "
        f"return buffer.readf32({buf_scratch_v},0),{p_i}+4 "
        if use_buf else
        f"local {p_f32b}={{}} for {p_j}=0,3 do {p_f32b}[{p_j}+1]={p_d}[{p_i}+{p_j}] end {p_i}={p_i}+4 "
        f"local {p_f32sign}={p_f32b}[4]>=128 and 1 or 0 "
        f"local {p_f32exp}=(({p_f32b}[4]%128)*2)+math.floor({p_f32b}[3]/128) "
        f"local {p_f32mant}=(({p_f32b}[3]%128)*65536)+({p_f32b}[2]*256)+{p_f32b}[1] "
        f"if {p_f32exp}==255 then "
        f"if {p_f32mant}==0 then return ({p_f32sign}==1 and -math.huge or math.huge),{p_i} "
        f"else return (0/0),{p_i} end end "
        f"local {p_f32n} "
        f"if {p_f32exp}==0 then {p_f32n}={p_f32mant}*(2^(-149)) "
        f"else {p_f32n}=(1+{p_f32mant}*(2^(-23)))*(2^({p_f32exp}-127)) end "
        f"return ({p_f32sign}==1 and -{p_f32n} or {p_f32n}),{p_i} "
    )
    def build_op_handler(op_name):
        if op_name in macro_defs:
            return _build_macro_body(macro_defs[op_name], G, S, consts_v, ubox_v, env_v, band_v, rshift_v, use_buf, N, rel_vr=rel_vr, call_ctx={'use_fast': use_fast, 'vmcp': p_vmcp, 'vmub': p_vmub, 'f_va': f_va, 'f_pr': f_pr, 'f_hascaps': f_hascaps, 'exec_v': exec_v, 'exec_nc_v': exec_nc_v})
        if op_name in (
            "ADD", "SUB", "MUL", "DIV", "MOD", "POW", "CONCAT", "IDIV",
            "BAND", "BOR", "BXOR", "BNOT", "SHL", "SHR",
            "UNM", "LEN", "NOT", "AND", "OR",
            "EQ", "NE", "LT", "LE", "GT", "GE",
        ):
            body = make_op_body(op_name)
        elif op_name == "ADD_K":
            body = S(p_a2, f"{G(p_b2)}+{consts_v}[{p_c2}+1]")
        elif op_name == "SUB_K":
            body = S(p_a2, f"{G(p_b2)}-{consts_v}[{p_c2}+1]")
        elif op_name == "MUL_K":
            body = S(p_a2, f"{G(p_b2)}*{consts_v}[{p_c2}+1]")
        elif op_name == "DIV_K":
            body = S(p_a2, f"{G(p_b2)}/{consts_v}[{p_c2}+1]")
        elif op_name == "MOD_K":
            body = S(p_a2, f"{G(p_b2)}%{consts_v}[{p_c2}+1]")
        elif op_name == "OR_K":
            body = S(p_a2, f"({G(p_b2)} or {consts_v}[{p_c2}+1])")
        elif op_name == "MOD_K_RET":
            body = f"{rel_vr}return {G(p_a2)}%{consts_v}[{p_b2}+1] "
        elif op_name == "MOD_U":
            body = S(p_a2, f"{G(p_b2)}%{ubox_v}[{p_c2}].v")
        elif op_name == "ADD_MOD_U":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}+{r2e})%{ubox_v}[{p_c2}].v")
        elif op_name == "MUL_MOD_U":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}*{r2e})%{ubox_v}[{p_c2}].v")
        elif op_name == "JFALSE_GT_U":
            body = f"if not ({G(p_a2)}>{ubox_v}[{p_c2}].v) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_LT_U":
            body = f"if not ({G(p_a2)}<{ubox_v}[{p_c2}].v) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_EQ_U":
            body = f"if {G(p_a2)}~={ubox_v}[{p_c2}].v then {p_pc}={p_b2}+1 end "
        elif op_name == "CALL_1_R":
            dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
            fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
            a1e = G(p_b2)
            body = (
                f"local {p_fnv}={fn_e} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e})')}"
                    f"else "
                    if use_fast else ""
                ) +
                f"{S(dst_e, f'{p_fnv}({a1e})')}"
                + ("end " if use_fast else "")
            )
        elif op_name == "CALL_2_R":
            dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
            fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
            a1e, a2e = G(p_b2), G(p_c2)
            body = (
                f"local {p_fnv}={fn_e} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e},{a2e})')}"
                    f"else "
                    if use_fast else ""
                ) +
                f"{S(dst_e, f'{p_fnv}({a1e},{a2e})')}"
                + ("end " if use_fast else "")
            )
        elif op_name == "CALL_3_R":
            dst_e = f"{band_v}({p_a2},255)" if use_buf else f"({p_a2}%256)"
            fn_e = G(f"{rshift_v}({p_a2},8)" if use_buf else f"math.floor({p_a2}/256)")
            a1e = G(f"{band_v}({p_b2},255)" if use_buf else f"({p_b2}%256)")
            a2e = G(f"{rshift_v}({p_b2},8)" if use_buf else f"math.floor({p_b2}/256)")
            a3e = G(p_c2)
            body = (
                f"local {p_fnv}={fn_e} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} and not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 then "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"{S(dst_e, f'{p_efn}({p_mcp},{p_vmub}[{p_fnv}],{a1e},{a2e},{a3e})')}"
                    f"else "
                    if use_fast else ""
                ) +
                f"{S(dst_e, f'{p_fnv}({a1e},{a2e},{a3e})')}"
                + ("end " if use_fast else "")
            )
        elif op_name == "MUL_ADD":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"{r1e}*{r2e}+{G(p_c2)}")
        elif op_name == "ADD_MOD_K":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}+{r2e})%{consts_v}[{p_c2}+1]")
        elif op_name == "MUL_MOD_K":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}*{r2e})%{consts_v}[{p_c2}+1]")
        elif op_name == "MUL_ADD_K":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"{r1e}*{r2e}+{consts_v}[{p_c2}+1]")
        elif op_name == "ADD_K_MUL":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"({r1e}+{consts_v}[{p_c2}+1])*{r2e}")
        elif op_name == "MUL_K_ADD":
            r1e = G(f"{band_v}({p_b2},255)") if use_buf else G(f"({p_b2}%256)")
            r2e = G(f"{rshift_v}({p_b2},8)") if use_buf else G(f"math.floor({p_b2}/256)")
            body = S(p_a2, f"{r1e}*{consts_v}[{p_c2}+1]+{r2e}")
        elif op_name == "EQ_K":
            body = S(p_a2, f"({G(p_b2)}=={consts_v}[{p_c2}+1])")
        elif op_name == "NE_K":
            body = S(p_a2, f"({G(p_b2)}~={consts_v}[{p_c2}+1])")
        elif op_name == "LT_K":
            body = S(p_a2, f"({G(p_b2)}<{consts_v}[{p_c2}+1])")
        elif op_name == "LE_K":
            body = S(p_a2, f"({G(p_b2)}<={consts_v}[{p_c2}+1])")
        elif op_name == "GT_K":
            body = S(p_a2, f"({G(p_b2)}>{consts_v}[{p_c2}+1])")
        elif op_name == "GE_K":
            body = S(p_a2, f"({G(p_b2)}>={consts_v}[{p_c2}+1])")
        elif op_name == "JFALSE_EQ_K":
            body = f"if {G(p_a2)}~={consts_v}[{p_c2}+1] then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_NE_K":
            body = f"if {G(p_a2)}=={consts_v}[{p_c2}+1] then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_LT_K":
            body = f"if not ({G(p_a2)}<{consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_LE_K":
            body = f"if not ({G(p_a2)}<={consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_GT_K":
            body = f"if not ({G(p_a2)}>{consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "JFALSE_GE_K":
            body = f"if not ({G(p_a2)}>={consts_v}[{p_c2}+1]) then {p_pc}={p_b2}+1 end "
        elif op_name == "LOAD_CONST":
            body = (
                S(p_a2, f"{consts_v}[{p_b2}+1]")
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, p_x)}"
            )
        elif op_name in ("LOAD_VAR", "MOVE"):
            body = (
                S(p_a2, G(p_b2))
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_b2)} {S(p_a2, p_x)}"
            )
        elif op_name == "SET_VAR":
            body = (
                S(p_b2, G(p_a2))
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_a2)} {S(p_b2, p_x)}"
            )
        elif op_name == "LOAD_GLOBAL":
            body = (
                S(p_a2, f"{env_v}[{consts_v}[{p_b2}+1]]")
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, f'{env_v}[{p_x}]')}"
            )
        elif op_name == "SET_GLOBAL":
            body = (
                f"{env_v}[{consts_v}[{p_a2}+1]]={G(p_b2)} "
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={consts_v}[{p_a2}+1] {env_v}[{p_x}]={G(p_b2)} "
            )
        elif op_name == "LOAD_UPVAL":
            body = (
                f"local {p_x}={ubox_v}[{p_b2}] "
                f"if {p_x} then {S(p_a2, f'{p_x}.v')}else {S(p_a2, 'nil')}end "
            )
        elif op_name == "SET_UPVAL":
            body = (
                f"local {p_x}={ubox_v}[{p_a2}] "
                f"if {p_x} then {p_x}.v={G(p_b2)} end "
            )
        elif op_name == "GET_TABLE":
            body = (
                S(p_a2, f"{G(p_b2)}[{G(p_c2)}]")
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_b2)} local {p_x}={G(p_c2)} {S(p_a2, f'{p_t}[{p_x}]')}"
            )
        elif op_name == "SET_TABLE":
            body = (
                f"{G(p_a2)}[{G(p_b2)}]={G(p_c2)} "
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_a2)} local {p_x}={G(p_b2)} {p_t}[{p_x}]={G(p_c2)} "
            )
        elif op_name == "NEW_TABLE":
            body = S(p_a2, "{}")
        elif op_name == "SET_LIST":
            body = f"{G(p_a2)}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
        elif op_name == "SET_LIST_MULTI":
            body = (
                f"local {p_jj}={p_b2} local {p_kk}={consts_v}[{p_c2}+1] "
                f"local {p_t}={G(p_a2)} "
                f"while {p_jj}<{p_vtop} do {p_t}[{p_kk}]={G(p_jj)} {p_kk}={p_kk}+1 {p_jj}={p_jj}+1 end "
            )
        elif op_name == "GET_FIELD":
            body = (
                S(p_a2, f"{G(p_b2)}[{consts_v}[{p_c2}+1]]")
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_b2)} {S(p_a2, f'{p_t}[{consts_v}[{p_c2}+1]]')}"
            )
        elif op_name == "SET_FIELD":
            body = (
                f"{G(p_a2)}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
                if rng.randint(0, 1) == 0 else
                f"local {p_t}={G(p_a2)} {p_t}[{consts_v}[{p_b2}+1]]={G(p_c2)} "
            )
        elif op_name == "JUMP":
            body = f"{p_pc}={p_a2}+1 " if rng.randint(0, 1) == 0 else f"{p_pc}=1+{p_a2} "
        elif op_name == "JUMP_REG":
            body = f"{p_pc}=({G(p_a2)} or {p_nins2})+1 "
        elif op_name in ("JUMP_FALSE", "JUMP_FALSE_NK"):
            body = (
                f"if not {G(p_a2)} then {p_pc}={p_b2}+1 end "
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_a2)} if not {p_x} then {p_pc}={p_b2}+1 end "
            )
        elif op_name in ("JUMP_TRUE", "JUMP_TRUE_NK"):
            body = (
                f"if {G(p_a2)} then {p_pc}={p_b2}+1 end "
                if rng.randint(0, 1) == 0 else
                f"local {p_x}={G(p_a2)} if {p_x} then {p_pc}={p_b2}+1 end "
            )
        elif op_name == "CALL":
            a2p1, a2p2, a2p3 = f"{p_a2}+1", f"{p_a2}+2", f"{p_a2}+3"
            g1, g2, g3 = G(a2p1), G(a2p2), G(a2p3)
            direct_call = (
                f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                f"if {p_mcp} then "
                f"local {p_t}={p_vmub}[{p_fnv}] "
                f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                f"if not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 and {p_nargs2}<=3 then "
                f"if {p_nret}==1 and {p_nargs2}==0 then {S(p_a2, f'{p_efn}({p_mcp},{p_t})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==1 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==2 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1},{g2})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==3 then {S(p_a2, f'{p_efn}({p_mcp},{p_t},{g1},{g2},{g3})')}"
                f"elseif {p_nret}==0 and {p_nargs2}==0 then {p_efn}({p_mcp},{p_t}) "
                f"elseif {p_nret}==0 and {p_nargs2}==1 then {p_efn}({p_mcp},{p_t},{g1}) "
                f"elseif {p_nret}==0 and {p_nargs2}==2 then {p_efn}({p_mcp},{p_t},{g1},{g2}) "
                f"elseif {p_nret}==0 and {p_nargs2}==3 then {p_efn}({p_mcp},{p_t},{g1},{g2},{g3}) "
                f"else "
                f"local {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{g1},{g2},{g3})) "
                f"if {p_nret}==255 then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                f"end "
                f"else "
                f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                f"{p_callargs}.n={p_ncallargs} "
                f"local {p_res} "
                f"if {p_mcp}.{f_va} or {p_mcp}.{f_pr}>4 then {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{p_callargs})) "
                f"else {p_res}={pack_v}({p_efn}({p_mcp},{p_t},{p_callargs}[1],{p_callargs}[2],{p_callargs}[3],{p_callargs}[4])) end "
                f"if {p_nret}==255 then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                f"end "
                f"elseif "
                if use_fast else "if "
            )
            body = (
                f"local {p_fnv}={G(p_a2)} local {p_nargs2}={p_b2} local {p_nret}={p_c2} "
                f"{p_exec_canary}=0 "
                + direct_call +
                f"type({p_fnv})=='function' or type({p_fnv})=='table' or type({p_fnv})=='userdata' then "
                f"if {p_nret}==1 and {p_nargs2}==0 then {S(p_a2, f'{p_fnv}()')}"
                f"elseif {p_nret}==1 and {p_nargs2}==1 then {S(p_a2, f'{p_fnv}({g1})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==2 then {S(p_a2, f'{p_fnv}({g1},{g2})')}"
                f"elseif {p_nret}==1 and {p_nargs2}==3 then {S(p_a2, f'{p_fnv}({g1},{g2},{g3})')}"
                f"elseif {p_nret}==0 and {p_nargs2}==0 then {p_fnv}() "
                f"elseif {p_nret}==0 and {p_nargs2}==1 then {p_fnv}({g1}) "
                f"elseif {p_nret}==0 and {p_nargs2}==2 then {p_fnv}({g1},{g2}) "
                f"elseif {p_nret}==0 and {p_nargs2}==3 then {p_fnv}({g1},{g2},{g3}) "
                f"else "
                f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                f"local {p_res}={pack_v}({p_fnv}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                f"if {p_nret}==255 then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_nret}>0 then {S(p_a2, f'{p_res}[1]')}end "
                f"end "
                f"else error('attempt to call a '..type({p_fnv})..' value',0) end "
            )
        elif op_name == "CALL_METHOD":
            a2p1, a2p2 = f"{p_a2}+1", f"{p_a2}+2"
            g1, g2 = G(a2p1), G(a2p2)
            body = (
                f"local {p_objv}={G(p_a2)} local {p_mkey}={consts_v}[{p_b2}+1] "
                f"local {p_rawc}={p_c2} local {p_multi}=false "
                f"if {p_rawc}>=256 then {p_multi}=true {p_rawc}={p_rawc}-256 end "
                f"local {p_nargs2}={p_rawc} "
                f"local {p_mfn}={p_objv}[{p_mkey}] "
                f"{p_exec_canary}=0 "
                f"if type({p_mfn})=='function' then "
                f"if not {p_multi} and {p_nargs2}==0 then {S(p_a2, f'{p_mfn}({p_objv})')}"
                f"elseif not {p_multi} and {p_nargs2}==1 then {S(p_a2, f'{p_mfn}({p_objv},{g1})')}"
                f"elseif not {p_multi} and {p_nargs2}==2 then {S(p_a2, f'{p_mfn}({p_objv},{g1},{g2})')}"
                f"else "
                f"local {p_callargs}={{{p_objv}}} local {p_ncallargs}=1 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=2 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}+1]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}=1+{p_nargs2} end "
                f"local {p_res}={pack_v}({p_mfn}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                f"if {p_multi} then "
                f"for {p_jj}=1,{p_res}.n do {S(f'{p_a2}+{p_jj}-1', f'{p_res}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_res}.n and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_res}.n "
                f"elseif {p_res}.n>=1 then {S(p_a2, f'{p_res}[1]')}else {S(p_a2, 'nil')}end "
                f"end "
                f"else error('attempt to call a '..type({p_mfn})..' value',0) end "
            )
        elif op_name == "RETURN":
            body = (
                f"local {p_rbb}={p_a2} local {p_nret}={p_b2} "
                f"if {p_nret}==1 then local {p_res}={G(p_rbb)} {rel_vr}return {p_res} "
                f"elseif {p_nret}==0 then {rel_vr}return "
                f"elseif {p_nret}==255 then "
                f"local {p_res}={{}} local {p_jj}=0 "
                f"while {p_rbb}+{p_jj}<{p_vtop} do {p_res}[{p_jj}+1]={G(f'{p_rbb}+{p_jj}')} {p_jj}={p_jj}+1 end "
                f"{rel_vr}return {unpack_v}({p_res}) "
                f"else local {p_res}={{}} for {p_jj}=0,{p_nret}-1 do {p_res}[{p_jj}+1]={G(f'{p_rbb}+{p_jj}')} end "
                f"{rel_vr}return {unpack_v}({p_res}) end "
            )
        elif op_name == "TAIL_CALL_1":
            a2p1, a2p2, a2p3 = f"{p_a2}+1", f"{p_a2}+2", f"{p_a2}+3"
            g1, g2, g3 = G(a2p1), G(a2p2), G(a2p3)
            body = (
                f"local {p_fnv}={G(p_a2)} local {p_nargs2}={p_b2} "
                + (
                    f"local {p_mcp}={p_vmcp}[{p_fnv}] "
                    f"if {p_mcp} then "
                    f"local {p_t}={p_vmub}[{p_fnv}] "
                    f"local {p_efn}=if {p_mcp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"if not {p_mcp}.{f_va} and {p_mcp}.{f_pr}<=4 and {p_nargs2}<=3 then "
                    f"if {p_nargs2}==0 then return {p_efn}({p_mcp},{p_t}) "
                    f"elseif {p_nargs2}==1 then return {p_efn}({p_mcp},{p_t},{g1}) "
                    f"elseif {p_nargs2}==2 then return {p_efn}({p_mcp},{p_t},{g1},{g2}) "
                    f"else return {p_efn}({p_mcp},{p_t},{g1},{g2},{g3}) end "
                    f"end "
                    f"end "
                    if use_fast else ""
                ) +
                f"if {p_nargs2}==0 then return ({p_fnv}()) "
                f"elseif {p_nargs2}==1 then return ({p_fnv}({g1})) "
                f"elseif {p_nargs2}==2 then return ({p_fnv}({g1},{g2})) "
                f"elseif {p_nargs2}==3 then return ({p_fnv}({g1},{g2},{g3})) "
                f"else "
                f"local {p_callargs}={{}} local {p_ncallargs}=0 "
                f"if {p_nargs2}==255 then "
                f"local {p_jj}={p_a2}+1 local {p_kk}=1 while {p_jj}<{p_vtop} do {p_callargs}[{p_kk}]={G(p_jj)} {p_jj}={p_jj}+1 {p_kk}={p_kk}+1 end "
                f"{p_ncallargs}={p_kk}-1 "
                f"else for {p_jj}=1,{p_nargs2} do {p_callargs}[{p_jj}]={G(f'{p_a2}+{p_jj}')} end {p_ncallargs}={p_nargs2} end "
                f"return ({p_fnv}({unpack_v}({p_callargs},1,{p_ncallargs}))) "
                f"end "
            )
        elif op_name == "RETURN_NONE":
            body = f"{rel_vr}return "
        elif op_name == "VARARG":
            body = (
                f"local {p_nret}={p_b2} "
                f"if {p_nret}==255 then for {p_jj}=1,{p_van} do {S(f'{p_a2}+{p_jj}-1', f'{p_va}[{p_jj}]')}end "
                f"for {p_jj} in pairs({p_vr}) do if {p_jj}>={p_a2}+{p_van} and {p_jj}<65536 then {S(p_jj, 'nil')}end end "
                f"{p_vtop}={p_a2}+{p_van} "
                f"elseif {p_nret}==1 then {S(p_a2, f'{p_va}[1]')}end "
            )
        elif op_name == "CLOSURE":
            if use_fast:
                body = (
                    f"local {p_cp}={protos_v}[{p_b2}+1] "
                    f"local {p_childubox}={{}} "
                    f"for {p_ii}=1,#{p_cp}.{f_up} do "
                    f"local {p_ud}={p_cp}.{f_up}[{p_ii}] "
                    f"if {p_ud}.kind==0 then "
                    f"if not {p_rb} then {p_rb}={{}} end local {p_x}={p_rb}[{p_ud}.idx] "
                    f"if {p_x}==nil then {p_x}={{v={p_vr}[{p_ud}.idx]}} {p_rb}[{p_ud}.idx]={p_x} end "
                    f"{p_childubox}[{p_ii}-1]={p_x} "
                    f"else {p_childubox}[{p_ii}-1]={ubox_v}[{p_ud}.idx] end "
                    f"end "
                    f"local {p_efn}=if {p_cp}.{f_hascaps} then {exec_v} else {exec_nc_v} "
                    f"local {p_fnt} if {p_cp}.{f_va} or {p_cp}.{f_pr}>4 then {p_fnt}=function(...) return {p_efn}({p_cp},{p_childubox},{{n=select('#',...),...}}) end else {p_fnt}=function({p_a1},{p_a2p},{p_a3},{p_a4}) return {p_efn}({p_cp},{p_childubox},{p_a1},{p_a2p},{p_a3},{p_a4}) end end {p_vmcp}[{p_fnt}]={p_cp} {p_vmub}[{p_fnt}]={p_childubox} {S(p_a2, p_fnt)}"
                )
            else:
                body = (
                    f"local {p_cp}={protos_v}[{p_b2}+1] "
                    f"local {p_childubox}={{}} "
                    f"for {p_ii}=1,#{p_cp}.{f_up} do "
                    f"local {p_ud}={p_cp}.{f_up}[{p_ii}] "
                    f"if {p_ud}.kind==0 then {p_childubox}[{p_ii}-1]={p_boxreg}({p_ud}.idx) "
                    f"else {p_childubox}[{p_ii}-1]={ubox_v}[{p_ud}.idx] end "
                    f"end "
                    f"{S(p_a2, f'function(...) return {exec_v}({p_cp},{p_childubox},...) end')}"
                )
        elif op_name == "FOR_PREP":
            body = (
                f"local {p_iv}={G(p_a2)} local {p_lim}={G(f'{p_a2}+1')} local {p_st}={G(f'{p_a2}+2')} "
                f"if not(({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim})) then {p_pc}={p_b2}+1 "
                f"else {S(f'{p_a2}+3', p_iv)}end "
            )
        elif op_name == "FOR_LOOP":
            body = (
                f"local {p_iv}={G(f'{p_a2}+3')}+{G(f'{p_a2}+2')} "
                f"local {p_lim}={G(f'{p_a2}+1')} local {p_st}={G(f'{p_a2}+2')} "
                f"if ({p_st}>0 and {p_iv}<={p_lim}) or ({p_st}<0 and {p_iv}>={p_lim}) then {S(f'{p_a2}+3', p_iv)}{p_pc}={p_b2}+1 end "
            )
        elif op_name == "FOR_LOOP_1":
            body = (
                f"local {p_iv}={G(f'{p_a2}+3')}+1 "
                f"if {p_iv}<={G(f'{p_a2}+1')} then {S(f'{p_a2}+3', p_iv)}{p_pc}={p_b2}+1 end "
            )
        elif op_name == "TFOR_CALL":
            body = (
                f"local {p_itf}={G(p_a2)} local {p_stt}={G(f'{p_a2}+1')} local {p_ctl}={G(f'{p_a2}+2')} "
                f"{p_exec_canary}=0 "
                f"if type({p_itf})~='function' then local {p_x}=getmetatable({p_itf}) if type({p_x})=='table' and type({p_x}.__iter)=='function' then {p_itf},{p_stt},{p_ctl}={p_x}.__iter({p_itf}) elseif type({p_itf})=='table' then {p_itf},{p_stt},{p_ctl}=next,{p_itf},nil end {S(p_a2, p_itf)}{S(f'{p_a2}+1', p_stt)}{S(f'{p_a2}+2', p_ctl)}end "
                f"if {p_c2}==1 then local {p_r1}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}"
                f"elseif {p_c2}==2 then local {p_r1},{p_r2}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+4', p_r2)}{S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}"
                f"else local {p_res}={pack_v}({p_itf}({p_stt},{p_ctl})) "
                f"for {p_jj}=1,{p_c2} do {S(f'{p_a2}+2+{p_jj}', f'{p_res}[{p_jj}]')}end "
                f"{S(f'{p_a2}+2', f'{p_res}[1]')}end "
            )
        elif op_name == "TFOR_LOOP":
            body = f"if {G(p_a2)}==nil then {p_pc}={p_b2}+1 end "
        elif op_name == "TFOR_CALL_LOOP":
            body = (
                f"local {p_itf}={G(p_a2)} local {p_stt}={G(f'{p_a2}+1')} local {p_ctl}={G(f'{p_a2}+2')} "
                f"{p_exec_canary}=0 "
                f"if type({p_itf})~='function' then local {p_x}=getmetatable({p_itf}) if type({p_x})=='table' and type({p_x}.__iter)=='function' then {p_itf},{p_stt},{p_ctl}={p_x}.__iter({p_itf}) elseif type({p_itf})=='table' then {p_itf},{p_stt},{p_ctl}=next,{p_itf},nil end {S(p_a2, p_itf)}{S(f'{p_a2}+1', p_stt)}{S(f'{p_a2}+2', p_ctl)}end "
                f"if {p_c2}==1 then local {p_r1}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}if {p_r1}==nil then {p_pc}={p_b2}+1 end "
                f"elseif {p_c2}==2 then local {p_r1},{p_r2}={p_itf}({p_stt},{p_ctl}) {S(f'{p_a2}+4', p_r2)}{S(f'{p_a2}+3', p_r1)}{S(f'{p_a2}+2', p_r1)}if {p_r1}==nil then {p_pc}={p_b2}+1 end "
                f"else local {p_res}={pack_v}({p_itf}({p_stt},{p_ctl})) "
                f"for {p_jj}=1,{p_c2} do {S(f'{p_a2}+2+{p_jj}', f'{p_res}[{p_jj}]')}end "
                f"{S(f'{p_a2}+2', f'{p_res}[1]')}if {p_res}[1]==nil then {p_pc}={p_b2}+1 end end "
            )
        elif op_name == "CLOSE_UPVAL":
            if use_fast:
                body = f"if {p_rb} then local {p_x}={p_rb}[{p_a2}] if {p_x}~=nil then {p_vr}[{p_a2}]={p_x}.v {p_rb}[{p_a2}]=nil end end "
            else:
                body = f"local {p_x}={p_rb}[{p_a2}] if {p_x}~=nil then {p_vr}[{p_a2}]={p_x}.v {p_rb}[{p_a2}]=nil end "
        else:
            body = f"{trap_fn_v}() "
        if not fast_vm and op_name not in ("RETURN", "RETURN_NONE") and rng.random() < 0.35:
            body = f"if {p_pc}>=1 then {body}end "
        return body

    def build_decoy_handler():
        kind = rng.randint(0, 4)
        if kind == 0:
            return f"local {p_x}={G(p_b2)} {S(p_a2, p_x)}"
        elif kind == 1:
            return f"local {p_x}={consts_v}[{p_b2}+1] {S(p_a2, p_x)}"
        elif kind == 2:
            return f"if not {G(p_a2)} then {p_pc}={p_b2}+1 end "
        elif kind == 3:
            return S(p_a2, f"({G(p_b2)} or 0)+({G(p_c2)} or 0)")
        return f"local {p_t}={G(p_b2)} if type({p_t})=='table' then {S(p_a2, f'{p_t}[{p_c2}]')}end "

    trap_fn_v = gen_name_fn()
    dispatch_items = []
    for _op_name, _op_vals in om.items():
        _vals = _op_vals if isinstance(_op_vals, list) else [_op_vals]
        for _ov in _vals:
            dispatch_items.append((_ov, build_op_handler(_op_name)))
    for _dv in decoy_op_nums:
        dispatch_items.append((_dv, build_decoy_handler()))
    dispatch_items.sort(key=lambda item: item[0])

    def build_bst(items):
        n = len(items)
        if n == 0:
            return f"{trap_fn_v}() "
        if n <= 3:
            parts = []
            for idx_item, (o_val, b_code) in enumerate(items):
                kw = "if" if idx_item == 0 else "elseif"
                parts.append(f"{kw} {p_op2}=={o_val} then {b_code}")
            parts.append(f"else {trap_fn_v}() end ")
            return "".join(parts)
        mid = n // 2
        pivot = items[mid][0]
        return f"if {p_op2}<{pivot} then {build_bst(items[:mid])}else {build_bst(items[mid:])}end "

    dispatch_tree = build_bst(dispatch_items)

    lua = (
        f"{prologue}"
        f"{buf_init}"
        f"{fmt_tbl_decl}"
        f"local function {trap_fn_v}() print({_hidden_str_lit('Melodie caught an illegal opcode modification :3', rng)}) error('',0) end "
        f"local {data_v}={dexpr} "
        f"local function {u16_v}({p_d},{p_i}) return {p_d}[{p_i}]+({p_d}[{p_i}+1]*256) end "
        f"local function {u16s_v}({p_d},{p_i}) local {p_v}={p_d}[{p_i}]+({p_d}[{p_i}+1]*256) if {p_v}>=32768 then {p_v}={p_v}-65536 end return {p_v} end "
        f"local function {uv_v}({p_d},{p_i}) "
        f"local {p_res}=0 local {p_st}=0 "
        f"while true do "
        f"local {p_x}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"{p_res}={p_res}+{lshift_e(band_e(p_x, 127), p_st)} "
        f"if {band_e(p_x, 128)}==0 then break end "
        f"{p_st}={p_st}+7 "
        f"end "
        f"return {p_res},{p_i} end "
        f"local function {euv_v}({p_d},{p_i}) "
        f"local {p_eseed}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_estate}={p_eseed} local {p_eprev}={p_eseed} "
        f"local {p_eres}=0 local {p_esh}=0 "
        f"while true do "
        f"local {p_eraw}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_enewstate}=({p_estate}*1103515245+12345)%256 "
        f"local {p_emask}={bxor_e(p_enewstate, f'({p_eprev}*31)%256')}%256 "
        f"local {p_eb}={bxor_e(p_eraw, p_emask)}%256 "
        f"{p_estate}={p_enewstate} {p_eprev}={p_emask} "
        f"{p_eres}={p_eres}+{lshift_e(band_e(p_eb, 127), p_esh)} "
        f"if {band_e(p_eb, 128)}==0 then break end "
        f"{p_esh}={p_esh}+7 "
        f"end "
        f"return {p_eres},{p_i} end "
        f"local function {ldc_v}({p_d},{p_i}) "
        f"local {p_t}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"if {p_t}==0 then return nil,{p_i} "
        f"elseif {p_t}==1 then return {p_d}[{p_i}]==1,{p_i}+1 "
        f"elseif {p_t}==2 then "
        f"{f64_body}"
        f"end "
        f"if {p_t}==5 then "
        f"local {p_smv}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"if {p_smv}>=128 then {p_smv}={p_smv}-256 end "
        f"return {p_smv},{p_i} "
        f"end "
        f"if {p_t}==8 then "
        f"local {p_zz}=0 local {p_zsh}=0 "
        f"while true do "
        f"local {p_zb}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"{p_zz}={bor_e(p_zz, lshift_e(f'({p_zb}%128)', p_zsh))} "
        f"if {p_zb}<128 then break end "
        f"{p_zsh}={p_zsh}+7 "
        f"end "
        f"if {p_zz}%2==0 then return {idiv_e(p_zz, '2')},{p_i} else return -({idiv_e(f'({p_zz}+1)', '2')}),{p_i} end "
        f"end "
        f"local {p_ln}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
        f"local {p_s}='' for {p_j}=0,{p_ln}-1 do {p_s}={p_s}..string.char({p_d}[{p_i}+{p_j}]) end "
        f"return {p_s},{p_i}+{p_ln} end "
        f"local function {dec_v}({p_d},{p_i},{p_ln},{p_rst},{p_rpv}) "
        f"local {p_out}={{}} "
        f"for {p_j}=0,{p_ln}-1 do "
        f"local {p_raw}={p_d}[{p_i}+{p_j}] "
        f"local {p_newstate}=({p_rst}*1103515245+12345)%256 "
        f"local {p_mask}={bxor_e(p_newstate, f'({p_rpv}*31)%256')}%256 "
        f"local {p_rv}={bxor_e(p_raw, p_mask)}%256 "
        f"{p_out}[{p_j}+1]={p_rv} "
        f"{p_rst}={p_newstate} {p_rpv}={p_rv} "
        f"end "
        f"return {p_out},{p_rst},{p_rpv} end "
        f"local function {ldi_v}({p_d},{p_i},{p_op}) "
        f"local {p_a},{p_b},{p_cc}=nil,nil,nil "
        f"local {p_o}={p_op} "
        f"{ldi_cases()} "
        f"return {p_a},{p_b},{p_cc},{p_i} end "
        f"local function {ldp_v}({p_d},{p_i}) "
        f"local {p_isvararg}={p_d}[{p_i}]==1 local {p_params}={p_d}[{p_i}+1] {p_i}={p_i}+2 "
        f"local {p_nupvals}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
        f"local {p_updescs}={{}} "
        f"for {p_loopu}=1,{p_nupvals} do "
        f"local {p_kind}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_idx}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
        f"{p_updescs}[#{p_updescs}+1]={{kind={p_kind},idx={p_idx}}} "
        f"end "
        f"local {p_nprotos}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
        f"local {p_protos}={{}} "
        f"for {p_loopp}=1,{p_nprotos} do "
        f"local {p_sz}={p_d}[{p_i}]+({p_d}[{p_i}+1]*256)+({p_d}[{p_i}+2]*65536)+({p_d}[{p_i}+3]*16777216) {p_i}={p_i}+4 "
        f"local {p_p},{p_ni}={ldp_v}({p_d},{p_i}) {p_i}={p_ni} "
        f"{p_protos}[#{p_protos}+1]={p_p} "
        f"end "
        f"local {p_nconsts}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
        f"local {c_raw_v}={{}} "
        f"for {p_ci}=1,{p_nconsts} do local {p_cv},{p_ni}={ldc_v}({p_d},{p_i}) {c_raw_v}[{p_ci}]={p_cv} {p_i}={p_ni} end "
        f"local {p_consts}=setmetatable({{}},{{__index={c_raw_v},__newindex=function() error({_hidden_str_lit('Melodie: constant pool is protected and read-only', rng)},0) end,__tostring=function() return {_hidden_str_lit('Melodie: encrypted constant container', rng)} end,__metatable=false}}) "
        f"local {p_nins}={u16_v}({p_d},{p_i}) {p_i}={p_i}+2 "
        f"local {p_pseed}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_iop}={{}} local {p_ia}={{}} local {p_ib}={{}} local {p_ic}={{}} "
        f"local {p_rstate}={p_pseed} local {p_rprev}={p_pseed} "
        f"for {p_ii}=1,{p_nins} do "
        f"local {p_raw}={p_d}[{p_i}] {p_i}={p_i}+1 "
        f"local {p_newstate}=({p_rstate}*1103515245+12345)%256 "
        f"local {p_mask}={bxor_e(p_newstate, f'({p_rprev}*31)%256')}%256 "
        f"local {p_op}={bxor_e(p_raw, p_mask)}%256 "
        f"{p_rstate}={p_newstate} {p_rprev}={p_op} "
        f"local {p_a_tmp},{p_b_tmp},{p_c_tmp},{p_ni}={ldi_v}({p_d},{p_i},{p_op}) "
        f"{p_iop}[{p_ii}]={p_op} {p_ia}[{p_ii}]={p_a_tmp} {p_ib}[{p_ii}]={p_b_tmp} {p_ic}[{p_ii}]={p_c_tmp} {p_i}={p_ni} "
        f"end "
        f"local {p_hascaps}=false "
        f"for _,{p_cp} in {p_protos} do "
        f"for _,{p_ud} in {p_cp}.{f_up} do if {p_ud}.kind==0 then {p_hascaps}=true break end end "
        f"if {p_hascaps} then break end "
        f"end "
        f"return {{is_vararg={p_isvararg},params={p_params},updescs={p_updescs},protos={p_protos},consts={p_consts},iop={p_iop},ia={p_ia},ib={p_ib},ic={p_ic},{f_hascaps}={p_hascaps}}},{p_i} end "
        f"local {env_v}=(getfenv and getfenv(0)) or _ENV or _G or {{}} "
        + (f"local {p_vmcp}=setmetatable({{}},{{__mode='k'}}) local {p_vmub}=setmetatable({{}},{{__mode='k'}}) " if use_fast else "") +
        f"local function {idchk_v}({p_idfn}) "
        f"return false end "

        + (
            (
                f"local {exec_v} "
                f"local function {exec_nc_v}({p_proto},{ubox_v},{p_a1},{p_a2p},{p_a3},{p_a4}) "
                f"local {p_vr}={{}} "
                f"local {p_rb} "
                f"local {p_vtop}=0 "
                f"local {p_va} "
                f"local {p_van}=0 "
                f"local {p_np}={p_proto}.{f_pr} "
                f"if {p_proto}.{f_va} then "
                f"local {args_v}={p_a1} "
                f"local {nargs_v}={args_v}.n "
                f"{p_va}={{}} "
                f"for {i_v}={p_np}+1,{nargs_v} do {p_va}[{i_v}-{p_np}]={args_v}[{i_v}] end "
                f"{p_van}={nargs_v}-{p_np} if {p_van}<0 then {p_van}=0 end "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"else "
                f"if {p_np}==1 then {p_vr}[1]={p_a1} "
                f"elseif {p_np}==2 then {p_vr}[1],{p_vr}[2]={p_a1},{p_a2p} "
                f"elseif {p_np}==3 then {p_vr}[1],{p_vr}[2],{p_vr}[3]={p_a1},{p_a2p},{p_a3} "
                f"elseif {p_np}==4 then {p_vr}[1],{p_vr}[2],{p_vr}[3],{p_vr}[4]={p_a1},{p_a2p},{p_a3},{p_a4} "
                f"elseif {p_np}>4 then "
                f"local {args_v}={p_a1} "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"end "
                f"end "
                f"local {consts_v}={p_proto}.{f_ct} "
                f"local {p_iop}={p_proto}.iop "
                f"local {p_ia}={p_proto}.ia "
                f"local {p_ib}={p_proto}.ib "
                f"local {p_ic}={p_proto}.ic "
                f"local {p_nins2}=#{p_iop} "
                f"local {protos_v}={p_proto}.{f_pt} "
                f"local {p_exec_canary}=0 "
                f"local {p_pc}=1 "
                f"while {p_pc}<={p_nins2} do "
                f"local {p_op2}={p_iop}[{p_pc}] local {p_a2}={p_ia}[{p_pc}] local {p_b2}={p_ib}[{p_pc}] local {p_c2}={p_ic}[{p_pc}] "
                f"{p_pc}={p_pc}+1 "
                f"{dispatch_tree}"
                f"end "
                f"end "
                f"{exec_v}=function({p_proto},{ubox_v},{p_a1},{p_a2p},{p_a3},{p_a4}) "
                f"local {p_vr}={{}} "
                f"local {p_rb} "
                f"local {p_vtop}=0 "
                f"local {p_va} "
                f"local {p_van}=0 "
                f"local {p_np}={p_proto}.{f_pr} "
                f"if {p_proto}.{f_va} then "
                f"local {args_v}={p_a1} "
                f"local {nargs_v}={args_v}.n "
                f"{p_va}={{}} "
                f"for {i_v}={p_np}+1,{nargs_v} do {p_va}[{i_v}-{p_np}]={args_v}[{i_v}] end "
                f"{p_van}={nargs_v}-{p_np} if {p_van}<0 then {p_van}=0 end "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"else "
                f"if {p_np}==1 then {p_vr}[1]={p_a1} "
                f"elseif {p_np}==2 then {p_vr}[1],{p_vr}[2]={p_a1},{p_a2p} "
                f"elseif {p_np}==3 then {p_vr}[1],{p_vr}[2],{p_vr}[3]={p_a1},{p_a2p},{p_a3} "
                f"elseif {p_np}==4 then {p_vr}[1],{p_vr}[2],{p_vr}[3],{p_vr}[4]={p_a1},{p_a2p},{p_a3},{p_a4} "
                f"elseif {p_np}>4 then "
                f"local {args_v}={p_a1} "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"end "
                f"end "
            ) if use_fast else (
                f"local function {exec_v}({p_proto},{ubox_v},...) "
                f"local {p_vr}={{}} "
                f"local {p_rb}={{}} "
                f"local {p_vtop}=0 "
                f"local {p_va} "
                f"local {p_van}=0 "
                f"local {p_np}={p_proto}.{f_pr} "
                f"if {p_proto}.{f_va} then "
                f"local {args_v}={{...}} "
                f"local {nargs_v}=select('#',...) "
                f"{p_va}={{}} "
                f"for {i_v}={p_np}+1,{nargs_v} do {p_va}[{i_v}-{p_np}]={args_v}[{i_v}] end "
                f"{p_van}={nargs_v}-{p_np} if {p_van}<0 then {p_van}=0 end "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"else "
                f"if {p_np}==1 then {p_vr}[1]=... "
                f"elseif {p_np}==2 then {p_vr}[1],{p_vr}[2]=... "
                f"elseif {p_np}==3 then {p_vr}[1],{p_vr}[2],{p_vr}[3]=... "
                f"elseif {p_np}==4 then {p_vr}[1],{p_vr}[2],{p_vr}[3],{p_vr}[4]=... "
                f"elseif {p_np}>4 then "
                f"local {args_v}={{...}} "
                f"for {i_v}=1,{p_np} do {p_vr}[{i_v}]={args_v}[{i_v}] end "
                f"end "
                f"end "
            )
        ) +
        f"local {consts_v}={p_proto}.{f_ct} "
        f"local {p_iop}={p_proto}.iop "
        f"local {p_ia}={p_proto}.ia "
        f"local {p_ib}={p_proto}.ib "
        f"local {p_ic}={p_proto}.ic "
        f"local {p_nins2}=#{p_iop} "
        f"local {protos_v}={p_proto}.{f_pt} "
        + ("" if use_fast else
           f"local function {p_getreg}({p_regparam}) local {p_x}={p_rb}[{p_regparam}] if {p_x}~=nil then return {p_x}.v end return {p_vr}[{p_regparam}] end "
           f"local function {p_setreg}({p_regparam},{p_val}) local {p_x}={p_rb}[{p_regparam}] if {p_x}~=nil then {p_x}.v={p_val} else {p_vr}[{p_regparam}]={p_val} end end "
           f"local function {p_boxreg}({p_regparam}) "
           f"local {p_x}={p_rb}[{p_regparam}] "
           f"if {p_x}==nil then {p_x}={{v={p_vr}[{p_regparam}]}} {p_rb}[{p_regparam}]={p_x} end "
           f"return {p_x} end "
        ) +
        f"local {p_exec_canary}=0 "
        f"local {p_pc}=1 "
        f"while {p_pc}<={p_nins2} do "
        + (
            f"if {detect_var} then "
            f"local {p_tj1}={rng.randint(1000,9999)} "
            f"local {p_tj2}={p_tj1}+{rng.randint(1000,9999)} "
            f"local {p_tj3}=true "
            f"while {p_tj3} do {p_tj2}={p_tj2}+1 end "
            f"end "
            if detect_var else ""
        ) +
        f"local {p_op2}={p_iop}[{p_pc}] local {p_a2}={p_ia}[{p_pc}] local {p_b2}={p_ib}[{p_pc}] local {p_c2}={p_ic}[{p_pc}] "
        f"{p_pc}={p_pc}+1 "
        f"{dispatch_tree}"
        f"end "
        f"{rel_vr}"
        f"end "

        f"local {fn_v} "
        f"do local {i_v},{j_v}={ldp_v}({data_v},1) {data_v}=nil "
        + (f"local {p_efn}=if {i_v}.{f_hascaps} then {exec_v} else {exec_nc_v} if {i_v}.{f_va} or {i_v}.{f_pr}>4 then {fn_v}=function(...) return {p_efn}({i_v},{{}},{{n=select('#',...),...}}) end else {fn_v}=function({p_a1},{p_a2p},{p_a3},{p_a4}) return {p_efn}({i_v},{{}},{p_a1},{p_a2p},{p_a3},{p_a4}) end end end " if use_fast else f"{fn_v}=function(...) return {exec_v}({i_v},{{}},...) end end ") +
        f"return {fn_v}(...) "
    )
    return lua
