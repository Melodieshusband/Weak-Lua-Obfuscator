import secrets

CANONICAL_OPS = {
    'LOAD_CONST':   0x01,
    'LOAD_VAR':     0x02,
    'SET_VAR':      0x03,
    'LOAD_GLOBAL':  0x04,
    'SET_GLOBAL':   0x05,
    'LOAD_UPVAL':   0x06,
    'SET_UPVAL':    0x07,
    'GET_TABLE':    0x08,
    'SET_TABLE':    0x09,
    'NEW_TABLE':    0x0A,
    'SET_LIST':     0x0B,
    'SET_LIST_MULTI': 0x0E,
    'GET_FIELD':    0x0C,
    'SET_FIELD':    0x0D,
    'ADD':          0x10,
    'SUB':          0x11,
    'MUL':          0x12,
    'DIV':          0x13,
    'MOD':          0x14,
    'POW':          0x15,
    'CONCAT':       0x16,
    'UNM':          0x17,
    'LEN':          0x18,
    'NOT':          0x19,
    'AND':          0x1A,
    'OR':           0x1B,
    'IDIV':         0x1C,
    'BAND':         0x1D,
    'BOR':          0x1E,
    'BXOR':         0x1F,
    'BNOT':         0x26,
    'SHL':          0x27,
    'SHR':          0x28,
    'EQ':           0x20,
    'NE':           0x21,
    'LT':           0x22,
    'LE':           0x23,
    'GT':           0x24,
    'GE':           0x25,
    'JUMP':         0x30,
    'JUMP_FALSE':   0x31,
    'JUMP_TRUE':    0x32,
    'JUMP_FALSE_NK':0x33,
    'JUMP_TRUE_NK': 0x34,
    'JUMP_REG':     0x35,
    'CALL':         0x40,
    'CALL_METHOD':  0x41,
    'RETURN':       0x42,
    'RETURN_NONE':  0x43,
    'VARARG':       0x44,
    'TAIL_CALL_1':  0x45,
    'CLOSURE':      0x50,
    'CLOSE_UPVAL':  0x51,
    'FOR_PREP':     0x60,
    'FOR_LOOP':     0x61,
    'FOR_LOOP_1':   0x64,
    'TFOR_CALL':    0x62,
    'TFOR_LOOP':    0x63,
    'TFOR_CALL_LOOP': 0x65,
    'POP':          0x70,
    'DUP':          0x71,
    'MOVE':         0x72,
    'ADD_K':        0x80,
    'SUB_K':        0x81,
    'MUL_K':        0x82,
    'DIV_K':        0x83,
    'MOD_K':        0x84,
    'EQ_K':         0x85,
    'NE_K':         0x86,
    'LT_K':         0x87,
    'LE_K':         0x88,
    'GT_K':         0x89,
    'GE_K':         0x8A,
    'JFALSE_EQ_K':  0x8B,
    'JFALSE_NE_K':  0x8C,
    'JFALSE_LT_K':  0x8D,
    'JFALSE_LE_K':  0x8E,
    'JFALSE_GT_K':  0x8F,
    'JFALSE_GE_K':  0x90,
    'MUL_ADD':      0x91,
    'ADD_MOD_K':    0x92,
    'MUL_MOD_K':    0x93,
    'MUL_ADD_K':    0x94,
    'ADD_K_MUL':    0x95,
    'MUL_K_ADD':    0x96,
    'MOD_K_RET':    0x97,
    'CALL_1_R':     0x98,
    'CALL_2_R':     0x99,
    'CALL_3_R':     0x9A,
    'MOD_U':        0x9B,
    'ADD_MOD_U':    0x9C,
    'MUL_MOD_U':    0x9D,
    'JFALSE_GT_U':  0x9E,
    'JFALSE_LT_U':  0x9F,
    'JFALSE_EQ_U':  0xA0,
    'OR_K':         0xA1,
}

OPCODE_BYTE_RANGE = 240
ALIAS_VALUE_BUDGET = 210
MIN_ALIASES = 2
MAX_ALIASES = 4

def make_opmap(fast_vm=False):
    names = list(CANONICAL_OPS.keys())
    used = set()
    opmap = {}
    remaining_names = len(names)
    budget = 125 if fast_vm else ALIAS_VALUE_BUDGET
    min_a = 1 if fast_vm else MIN_ALIASES
    max_a = 2 if fast_vm else MAX_ALIASES
    for name in names:
        remaining_names -= 1
        remaining_budget = budget - len(used)
        max_for_this = max(1, min(max_a, remaining_budget - remaining_names))
        if max_for_this >= min_a:
            count = secrets.randbelow(max_for_this - min_a + 1) + min_a
        else:
            count = 1
        values = []
        while len(values) < count:
            v = secrets.randbelow(OPCODE_BYTE_RANGE) + 1
            if v not in used:
                used.add(v)
                values.append(v)
        opmap[name] = values
    return opmap

def pick_op(opmap, name):
    return secrets.choice(opmap[name])

def flatten_op_values(opmap):
    return [v for values in opmap.values() for v in values]

def build_rev_opmap(opmap):
    return {v: name for name, values in opmap.items() for v in values}
