from luau_ast import parse, LuauSyntaxError, N
from luau_unparse import unparse_expr, unparse_stmt, unparse_block

LOOP_TYPES = {'While', 'Repeat', 'NumericFor', 'GenericFor'}
BLOCK_HOLDER_TYPES = {
    'Chunk', 'FunctionExpr', 'FunctionStmt', 'LocalFunction',
    'If', 'While', 'Repeat', 'NumericFor', 'GenericFor', 'Do',
}


class FlattenContext:
    def __init__(self, rng, gen_name_fn, detect_var=None):
        self.rng = rng
        self.gen_name_fn = gen_name_fn
        self.detect_var = detect_var

    def gen(self):
        return self.gen_name_fn(self.rng)

    def sid(self, used):
        while True:
            v = self.rng.randint(100000, 999999)
            if v not in used:
                used.add(v)
                return v

    def get_trap_sid(self, used):
        if self.detect_var is None:
            return None
        if getattr(self, '_trap_sid', None) is None:
            self._trap_sid = self.sid(used)
        else:
            used.add(self._trap_sid)
        return self._trap_sid


def contains_goto_or_label(stmts):
    for s in stmts:
        t = s['type']
        if t in ('Goto', 'Label'):
            return True
        for child in iter_child_blocks(s):
            if contains_goto_or_label(child):
                return True
    return False


def iter_child_blocks(stmt):
    t = stmt['type']
    if t == 'If':
        blocks = [stmt['body']]
        for _, b in stmt['elseifs']:
            blocks.append(b)
        if stmt['orelse'] is not None:
            blocks.append(stmt['orelse'])
        return blocks
    if t in ('While', 'Repeat', 'NumericFor', 'GenericFor', 'Do'):
        return [stmt['body']]
    if t in ('LocalFunction', 'FunctionStmt'):
        return [stmt['body']]
    if t == 'Local':
        blocks = []
        for v in stmt.get('values', []):
            blocks.extend(iter_expr_blocks(v))
        return blocks
    if t == 'Assign':
        blocks = []
        for v in stmt.get('values', []):
            blocks.extend(iter_expr_blocks(v))
        return blocks
    if t == 'ExprStat':
        return iter_expr_blocks(stmt['expr'])
    if t == 'Return':
        blocks = []
        for v in stmt.get('values', []):
            blocks.extend(iter_expr_blocks(v))
        return blocks
    return []


def iter_expr_blocks(expr):
    t = expr['type']
    if t == 'FunctionExpr':
        return [expr['body']]
    if t == 'Call':
        blocks = iter_expr_blocks(expr['fn'])
        for a in expr['args']:
            blocks.extend(iter_expr_blocks(a))
        return blocks
    if t == 'MethodCall':
        blocks = iter_expr_blocks(expr['obj'])
        for a in expr['args']:
            blocks.extend(iter_expr_blocks(a))
        return blocks
    if t == 'Binop':
        return iter_expr_blocks(expr['left']) + iter_expr_blocks(expr['right'])
    if t == 'Unop':
        return iter_expr_blocks(expr['operand'])
    if t == 'Paren':
        return iter_expr_blocks(expr['expr'])
    if t == 'Index':
        blocks = iter_expr_blocks(expr['obj'])
        if not expr['dot']:
            blocks.extend(iter_expr_blocks(expr['key']))
        return blocks
    if t == 'Table':
        blocks = []
        for f in expr['fields']:
            if f['key'] is not None and f['kind'] == 'computed':
                blocks.extend(iter_expr_blocks(f['key']))
            blocks.extend(iter_expr_blocks(f['value']))
        return blocks
    return []


def walk_and_flatten_expr(expr, ctx):
    t = expr['type']
    if t == 'FunctionExpr':
        expr['body'] = flatten_block(expr['body'], ctx, in_loop=False)
        return
    if t == 'Call':
        walk_and_flatten_expr(expr['fn'], ctx)
        for a in expr['args']:
            walk_and_flatten_expr(a, ctx)
        return
    if t == 'MethodCall':
        walk_and_flatten_expr(expr['obj'], ctx)
        for a in expr['args']:
            walk_and_flatten_expr(a, ctx)
        return
    if t == 'Binop':
        walk_and_flatten_expr(expr['left'], ctx)
        walk_and_flatten_expr(expr['right'], ctx)
        return
    if t == 'Unop':
        walk_and_flatten_expr(expr['operand'], ctx)
        return
    if t == 'Paren':
        walk_and_flatten_expr(expr['expr'], ctx)
        return
    if t == 'Index':
        walk_and_flatten_expr(expr['obj'], ctx)
        if not expr['dot']:
            walk_and_flatten_expr(expr['key'], ctx)
        return
    if t == 'Table':
        for f in expr['fields']:
            if f['key'] is not None and f['kind'] == 'computed':
                walk_and_flatten_expr(f['key'], ctx)
            walk_and_flatten_expr(f['value'], ctx)
        return


def descend_into_children_first(stmts, ctx):
    for s in stmts:
        t = s['type']
        if t == 'If':
            s['body'] = flatten_block(s['body'], ctx, in_loop=False)
            new_elseifs = []
            for cond, b in s['elseifs']:
                walk_and_flatten_expr(cond, ctx)
                new_elseifs.append((cond, flatten_block(b, ctx, in_loop=False)))
            s['elseifs'] = new_elseifs
            if s['orelse'] is not None:
                s['orelse'] = flatten_block(s['orelse'], ctx, in_loop=False)
            walk_and_flatten_expr(s['cond'], ctx)
        elif t == 'While':
            walk_and_flatten_expr(s['cond'], ctx)
            s['body'] = flatten_block(s['body'], ctx, in_loop=True)
        elif t == 'Repeat':
            s['body'] = flatten_block(s['body'], ctx, in_loop=True)
            walk_and_flatten_expr(s['cond'], ctx)
        elif t == 'NumericFor':
            walk_and_flatten_expr(s['start'], ctx)
            walk_and_flatten_expr(s['limit'], ctx)
            if s['step'] is not None:
                walk_and_flatten_expr(s['step'], ctx)
            s['body'] = flatten_block(s['body'], ctx, in_loop=True)
        elif t == 'GenericFor':
            for it in s['iters']:
                walk_and_flatten_expr(it, ctx)
            s['body'] = flatten_block(s['body'], ctx, in_loop=True)
        elif t == 'Do':
            s['body'] = flatten_block(s['body'], ctx, in_loop=False)
        elif t in ('LocalFunction', 'FunctionStmt'):
            s['body'] = flatten_block(s['body'], ctx, in_loop=False)
        elif t == 'Local':
            for v in s.get('values', []):
                walk_and_flatten_expr(v, ctx)
        elif t == 'Assign':
            for v in s.get('values', []):
                walk_and_flatten_expr(v, ctx)
            for tgt in s.get('targets', []):
                walk_and_flatten_expr(tgt, ctx)
        elif t == 'ExprStat':
            walk_and_flatten_expr(s['expr'], ctx)
        elif t == 'Return':
            for v in s.get('values', []):
                walk_and_flatten_expr(v, ctx)
    return stmts


def stmt_contains_own_break_or_continue(stmt):
    t = stmt['type']
    if t in ('Break', 'Continue'):
        return True
    if t in LOOP_TYPES or t == 'Do' or t in ('LocalFunction', 'FunctionStmt'):
        return False
    if t == 'If':
        if stmt_list_contains_own_break_or_continue(stmt['body']):
            return True
        for _, b in stmt['elseifs']:
            if stmt_list_contains_own_break_or_continue(b):
                return True
        if stmt['orelse'] is not None:
            if stmt_list_contains_own_break_or_continue(stmt['orelse']):
                return True
        return False
    return False


def stmt_list_contains_own_break_or_continue(stmts):
    return any(stmt_contains_own_break_or_continue(s) for s in stmts)


def rewrite_break_continue(stmts, flag_var, break_sid, cont_sid):
    out = []
    for s in stmts:
        t = s['type']
        if t == 'Break':
            out.append(N('Assign', targets=[N('Name', name=flag_var)],
                          values=[N('Number', raw=str(break_sid))], op='='))
            out.append(N('Break'))
        elif t == 'Continue':
            out.append(N('Assign', targets=[N('Name', name=flag_var)],
                          values=[N('Number', raw=str(cont_sid))], op='='))
            out.append(N('Break'))
        elif t == 'If':
            s = dict(s)
            s['body'] = rewrite_break_continue(s['body'], flag_var, break_sid, cont_sid)
            s['elseifs'] = [(c, rewrite_break_continue(b, flag_var, break_sid, cont_sid))
                             for c, b in s['elseifs']]
            if s['orelse'] is not None:
                s['orelse'] = rewrite_break_continue(s['orelse'], flag_var, break_sid, cont_sid)
            out.append(N('If', cond=s['cond'], body=s['body'],
                          elseifs=s['elseifs'], orelse=s['orelse']))
        else:
            out.append(s)
    return out


def is_unsafe_stmt_for_flatten(stmt):
    t = stmt['type']
    if t in ('Goto', 'Label'):
        return True
    for child in iter_child_blocks(stmt):
        if contains_goto_or_label(child):
            return True
    return False


def has_mid_block_return(stmts):
    for i, s in enumerate(stmts):
        if s['type'] == 'Return' and i != len(stmts) - 1:
            return True
    return False


def collect_local_names(stmt):
    t = stmt['type']
    if t == 'Local':
        return list(stmt['names'])
    if t == 'LocalFunction':
        return [stmt['name']]
    return []


def stmt_to_non_declaring(stmt):
    t = stmt['type']
    if t == 'Local':
        if not stmt['values']:
            return None
        return N('Assign', targets=[N('Name', name=n) for n in stmt['names']],
                  values=stmt['values'], op='=')
    if t == 'LocalFunction':
        params = list(stmt['params'])
        fexpr = N('FunctionExpr', params=params, vararg=stmt['vararg'], body=stmt['body'])
        return N('Assign', targets=[N('Name', name=stmt['name'])],
                  values=[fexpr], op='=')
    return stmt


def build_trap_case_block(ctx, sm_name, trap_sid):
    rng = ctx.rng
    junk_a = ctx.gen()
    junk_b = ctx.gen()
    v1 = rng.randint(1, 999)
    v2 = rng.randint(1, 999)
    return [
        N('Local', names=[junk_a], attribs=[None],
          values=[N('Number', raw=str(v1))]),
        N('Local', names=[junk_b], attribs=[None],
          values=[N('Binop', op='+',
                     left=N('Name', name=junk_a),
                     right=N('Number', raw=str(v2)))]),
        N('Assign', targets=[sm_name], values=[N('Number', raw=str(trap_sid))], op='='),
    ]


MIN_JUNK = 4
MAX_JUNK_MULT = 2


def flatten_block(stmts, ctx, in_loop):
    if len(stmts) < 3:
        return descend_into_children_first(stmts, ctx)

    if contains_goto_or_label(stmts):
        return descend_into_children_first(stmts, ctx)

    if has_mid_block_return(stmts):
        return descend_into_children_first(stmts, ctx)

    has_own_bc = stmt_list_contains_own_break_or_continue(stmts)
    if has_own_bc and not in_loop:
        return descend_into_children_first(stmts, ctx)
    own_break_continue = has_own_bc and in_loop

    stmts = descend_into_children_first(stmts, ctx)

    n = len(stmts)
    if n < 3:
        return stmts

    used = set()
    rng = ctx.rng

    forward_names = []
    for s in stmts:
        forward_names.extend(collect_local_names(s))

    sm_var = ctx.gen()
    flag_var = ctx.gen() if own_break_continue else None

    state_ids = [ctx.sid(used) for _ in range(n)]
    exit_sid = ctx.sid(used)
    break_sid = ctx.sid(used) if own_break_continue else None
    cont_sid = ctx.sid(used) if own_break_continue else None

    case_blocks = []
    for s in stmts:
        nd = stmt_to_non_declaring(s)
        if nd is None:
            case_blocks.append([])
            continue
        if own_break_continue:
            case_blocks.append(rewrite_break_continue([nd], flag_var, break_sid, cont_sid))
        else:
            case_blocks.append([nd])

    sm_name = N('Name', name=sm_var)

    display_order = list(range(n))
    rng.shuffle(display_order)

    def next_state_after(idx):
        if idx + 1 < n:
            return state_ids[idx + 1]
        return exit_sid

    n_junk = max(MIN_JUNK, rng.randint(n, n * MAX_JUNK_MULT))
    junk_sids = [ctx.sid(used) for _ in range(n_junk)]
    junk_var = ctx.gen()

    trap_sid = ctx.get_trap_sid(used)

    all_target_sids = state_ids + [exit_sid]

    first_cond = None
    first_body = None
    elseifs = []
    for idx in display_order:
        sid = state_ids[idx]
        nxt = next_state_after(idx)
        blk = list(case_blocks[idx])
        ends_flow = bool(blk) and blk[-1]['type'] in ('Return', 'Break')
        if not ends_flow:
            if trap_sid is not None:
                blk.append(N('If',
                              cond=N('Name', name=ctx.detect_var),
                              body=[N('Assign', targets=[sm_name],
                                      values=[N('Number', raw=str(trap_sid))], op='=')],
                              elseifs=[],
                              orelse=[N('Assign', targets=[sm_name],
                                        values=[N('Number', raw=str(nxt))], op='=')]))
            else:
                blk.append(N('Assign', targets=[sm_name],
                              values=[N('Number', raw=str(nxt))], op='='))
        cond = N('Binop', op='==', left=sm_name, right=N('Number', raw=str(sid)))
        if first_cond is None:
            first_cond, first_body = cond, blk
        else:
            elseifs.append((cond, blk))

    for jsid in junk_sids:
        fake_next = rng.choice(all_target_sids)
        junk_val = rng.randint(0, 2**31 - 1)
        cond = N('Binop', op='==', left=sm_name, right=N('Number', raw=str(jsid)))
        blk = [
            N('Local', names=[f"{junk_var}{jsid}"], attribs=[None],
              values=[N('Number', raw=str(junk_val))]),
            N('Assign', targets=[sm_name], values=[N('Number', raw=str(fake_next))], op='='),
        ]
        elseifs.append((cond, blk))

    if trap_sid is not None:
        trap_cond = N('Binop', op='==', left=sm_name, right=N('Number', raw=str(trap_sid)))
        trap_blk = build_trap_case_block(ctx, sm_name, trap_sid)
        elseifs.append((trap_cond, trap_blk))

    if_node = N('If', cond=first_cond, body=first_body, elseifs=elseifs, orelse=None)

    result = []
    if forward_names:
        seen = []
        for nm in forward_names:
            if nm not in seen:
                seen.append(nm)
        result.append(N('Local', names=seen, attribs=[None] * len(seen), values=[]))

    if own_break_continue:
        result.append(N('Local', names=[flag_var], attribs=[None], values=[]))

    result.append(N('Local', names=[sm_var], attribs=[None],
                    values=[N('Number', raw=str(state_ids[0]))]))

    while_cond = N('Binop', op='~=', left=sm_name, right=N('Number', raw=str(exit_sid)))
    result.append(N('While', cond=while_cond, body=[if_node]))

    if own_break_continue:
        brk_cond = N('Binop', op='==', left=N('Name', name=flag_var),
                      right=N('Number', raw=str(break_sid)))
        result.append(N('If', cond=brk_cond, body=[N('Break')], elseifs=[], orelse=None))

    return result


def flatten_source(source, rng, gen_name_fn, detect_var=None, target='luau'):
    if target == 'luajit':
        from luajit_ast import parse as target_parse, LuauSyntaxError as TargetSyntaxError
        from luajit_unparse import unparse_block as target_unparse_block
        parse_fn = target_parse
        unparse_fn = target_unparse_block
    elif target == 'glua':
        from luajit_ast import parse as target_parse, LuauSyntaxError as TargetSyntaxError
        from luajit_unparse import unparse_block as target_unparse_block
        parse_fn = lambda s: target_parse(s, glua=True)
        unparse_fn = target_unparse_block
    elif target in ('lua51', 'lua52', 'lua53', 'lua54', 'lua55'):
        from lua5x_ast import parse as target_parse, Lua5xSyntaxError as TargetSyntaxError
        from lua5x_unparse import unparse_block as target_unparse_block
        v_str = target[3:4] + '.' + target[4:] if len(target) == 5 else '5.1'
        parse_fn = lambda s: target_parse(s, version=v_str)
        unparse_fn = lambda b: target_unparse_block(b, version=v_str)
    elif target == 'fivem':
        from lua5x_ast import parse as target_parse, Lua5xSyntaxError as TargetSyntaxError
        from lua5x_unparse import unparse_block as target_unparse_block
        parse_fn = lambda s: target_parse(s, version='5.4', fivem=True)
        unparse_fn = lambda b: target_unparse_block(b, version='5.4')
    else:
        target_parse = parse
        TargetSyntaxError = LuauSyntaxError
        parse_fn = target_parse
        unparse_fn = unparse_block

    try:
        chunk = parse_fn(source)
    except TargetSyntaxError:
        return None

    ctx = FlattenContext(rng, gen_name_fn, detect_var=detect_var)
    try:
        chunk['body'] = flatten_block(chunk['body'], ctx, in_loop=False)
    except Exception:
        return None

    try:
        out = unparse_fn(chunk['body'])
    except Exception:
        return None

    return out


def _parse_num_val(raw):
    clean = raw.replace('_', '')
    try:
        if clean.lower().startswith('0x'):
            return int(clean, 16)
        if clean.lower().startswith('0b'):
            return int(clean, 2)
        if '.' in clean or 'e' in clean.lower():
            v = float(clean)
            if v != v or v == float('inf') or v == float('-inf'):
                return None
            return v
        return int(clean)
    except Exception:
        return None


def _build_bst_if(cases, sm_name):
    if len(cases) <= 3:
        first_cond, first_body = None, None
        elseifs = []
        for sid, blk in cases:
            cond = N('Binop', op='==', left=sm_name, right=N('Number', raw=str(sid)))
            if first_cond is None:
                first_cond, first_body = cond, blk
            else:
                elseifs.append((cond, blk))
        return N('If', cond=first_cond, body=first_body, elseifs=elseifs, orelse=None)
    mid = len(cases) // 2
    pivot = cases[mid][0]
    left_if = _build_bst_if(cases[:mid], sm_name)
    right_if = _build_bst_if(cases[mid:], sm_name)
    return N('If', cond=N('Binop', op='<', left=sm_name, right=N('Number', raw=str(pivot))),
             body=[left_if], elseifs=[], orelse=[right_if])


def _count_fn_locals(stmts):
    cnt = 0
    for s in stmts:
        t = s['type']
        if t == 'Local':
            cnt += len(s['names'])
        elif t == 'LocalFunction':
            cnt += 1
        elif t == 'NumericFor':
            cnt += 2 + _count_fn_locals(s['body'])
        elif t == 'GenericFor':
            cnt += len(s['names']) + 3 + _count_fn_locals(s['body'])
        elif t == 'If':
            cnt += _count_fn_locals(s['body'])
            for _, b in s['elseifs']:
                cnt += _count_fn_locals(b)
            if s['orelse'] is not None:
                cnt += _count_fn_locals(s['orelse'])
        elif t in ('While', 'Repeat', 'Do'):
            cnt += _count_fn_locals(s['body'])
    return cnt


def _collect_and_hoist_vault(chunk, rng, gen_name_fn, nv_var, sv_var):
    num_map = {}
    str_map = {}
    nums = []
    strs = []

    def reg_num(v):
        key = (type(v) is float, v)
        if key not in num_map:
            num_map[key] = len(nums)
            nums.append(float(v))
        return num_map[key]

    def reg_str(s):
        if s not in str_map:
            str_map[s] = len(strs)
            strs.append(s)
        return str_map[s]

    def scan_expr(expr, loop_w, fn_counts):
        t = expr['type']
        if t == 'Number':
            v = _parse_num_val(expr['raw'])
            if v is not None and not (isinstance(v, int) and (v == 0 or v == 1)):
                k = ('N', (type(v) is float, v))
                reg_num(v)
                fn_counts[k] = fn_counts.get(k, 0) + loop_w
        elif t == 'String':
            k = ('S', expr['value'])
            reg_str(expr['value'])
            fn_counts[k] = fn_counts.get(k, 0) + loop_w
        elif t == 'FunctionExpr':
            process_fn_body(expr['body'], len(expr['params']), fn_counts)
        elif t == 'Call':
            scan_expr(expr['fn'], loop_w, fn_counts)
            for a in expr['args']:
                scan_expr(a, loop_w, fn_counts)
        elif t == 'MethodCall':
            scan_expr(expr['obj'], loop_w, fn_counts)
            for a in expr['args']:
                scan_expr(a, loop_w, fn_counts)
        elif t == 'Binop':
            scan_expr(expr['left'], loop_w, fn_counts)
            scan_expr(expr['right'], loop_w, fn_counts)
        elif t == 'Unop':
            scan_expr(expr['operand'], loop_w, fn_counts)
        elif t == 'Paren':
            scan_expr(expr['expr'], loop_w, fn_counts)
        elif t == 'Index':
            scan_expr(expr['obj'], loop_w, fn_counts)
            if not expr['dot']:
                scan_expr(expr['key'], loop_w, fn_counts)
        elif t == 'Table':
            for f in expr['fields']:
                if f['key'] is not None and f['kind'] == 'computed':
                    scan_expr(f['key'], loop_w, fn_counts)
                scan_expr(f['value'], loop_w, fn_counts)

    def scan_stmts(stmts, loop_w, fn_counts):
        for s in stmts:
            t = s['type']
            if t == 'Local' or t == 'Return':
                for v in s.get('values', []):
                    scan_expr(v, loop_w, fn_counts)
            elif t == 'Assign':
                for tgt in s.get('targets', []):
                    scan_expr(tgt, loop_w, fn_counts)
                for v in s.get('values', []):
                    scan_expr(v, loop_w, fn_counts)
            elif t == 'ExprStat':
                scan_expr(s['expr'], loop_w, fn_counts)
            elif t == 'If':
                scan_expr(s['cond'], loop_w, fn_counts)
                scan_stmts(s['body'], loop_w, fn_counts)
                for c, b in s['elseifs']:
                    scan_expr(c, loop_w, fn_counts)
                    scan_stmts(b, loop_w, fn_counts)
                if s['orelse'] is not None:
                    scan_stmts(s['orelse'], loop_w, fn_counts)
            elif t == 'While':
                scan_expr(s['cond'], loop_w, fn_counts)
                scan_stmts(s['body'], loop_w * 8, fn_counts)
            elif t == 'Repeat':
                scan_stmts(s['body'], loop_w * 8, fn_counts)
                scan_expr(s['cond'], loop_w, fn_counts)
            elif t == 'NumericFor':
                scan_expr(s['start'], loop_w, fn_counts)
                scan_expr(s['limit'], loop_w, fn_counts)
                if s['step'] is not None:
                    scan_expr(s['step'], loop_w, fn_counts)
                scan_stmts(s['body'], loop_w * 8, fn_counts)
            elif t == 'GenericFor':
                for it in s['iters']:
                    scan_expr(it, loop_w, fn_counts)
                scan_stmts(s['body'], loop_w * 8, fn_counts)
            elif t == 'Do':
                scan_stmts(s['body'], loop_w, fn_counts)
            elif t in ('LocalFunction', 'FunctionStmt'):
                process_fn_body(s['body'], len(s['params']), fn_counts)

    fn_records = []

    def process_fn_body(stmts, nparams, parent_counts=None):
        if parent_counts is not None and len(stmts) < 4:
            scan_stmts(stmts, 4, parent_counts)
            return
        fn_counts = {}
        scan_stmts(stmts, 1, fn_counts)
        fn_records.append((stmts, nparams, fn_counts))

    process_fn_body(chunk['body'], 0)

    num_perm = list(range(len(nums)))
    str_perm = list(range(len(strs)))
    rng.shuffle(num_perm)
    rng.shuffle(str_perm)
    shuf_nums = [None] * len(nums)
    shuf_strs = [None] * len(strs)
    num_slot = {}
    str_slot = {}
    for orig_i, slot0 in enumerate(num_perm):
        shuf_nums[slot0] = nums[orig_i]
        num_slot[orig_i] = slot0 + 1
    for orig_i, slot0 in enumerate(str_perm):
        shuf_strs[slot0] = strs[orig_i]
        str_slot[orig_i] = slot0 + 1

    def rewrite_expr(expr, hoisted):
        t = expr['type']
        if t == 'Number':
            v = _parse_num_val(expr['raw'])
            if v is not None and not (isinstance(v, int) and (v == 0 or v == 1)):
                k = ('N', (type(v) is float, v))
                if k in hoisted:
                    return N('Name', name=hoisted[k])
                slot = num_slot[num_map[k[1]]]
                return N('Call', fn=N('Name', name=nv_var), args=[N('Number', raw=str(slot))])
            return expr
        if t == 'String':
            k = ('S', expr['value'])
            if k in hoisted:
                return N('Name', name=hoisted[k])
            slot = str_slot[str_map[k[1]]]
            return N('Call', fn=N('Name', name=sv_var), args=[N('Number', raw=str(slot))])
        if t == 'FunctionExpr':
            if len(expr['body']) < 4:
                rewrite_stmts(expr['body'], hoisted)
            return expr
        if t == 'Call':
            expr['fn'] = rewrite_expr(expr['fn'], hoisted)
            expr['args'] = [rewrite_expr(a, hoisted) for a in expr['args']]
        elif t == 'MethodCall':
            expr['obj'] = rewrite_expr(expr['obj'], hoisted)
            expr['args'] = [rewrite_expr(a, hoisted) for a in expr['args']]
        elif t == 'Binop':
            expr['left'] = rewrite_expr(expr['left'], hoisted)
            expr['right'] = rewrite_expr(expr['right'], hoisted)
        elif t == 'Unop':
            expr['operand'] = rewrite_expr(expr['operand'], hoisted)
        elif t == 'Paren':
            expr['expr'] = rewrite_expr(expr['expr'], hoisted)
        elif t == 'Index':
            expr['obj'] = rewrite_expr(expr['obj'], hoisted)
            if not expr['dot']:
                expr['key'] = rewrite_expr(expr['key'], hoisted)
        elif t == 'Table':
            for f in expr['fields']:
                if f['key'] is not None and f['kind'] == 'computed':
                    f['key'] = rewrite_expr(f['key'], hoisted)
                f['value'] = rewrite_expr(f['value'], hoisted)
        return expr

    def rewrite_stmts(stmts, hoisted):
        for s in stmts:
            t = s['type']
            if t in ('Local', 'Return'):
                s['values'] = [rewrite_expr(v, hoisted) for v in s.get('values', [])]
            elif t == 'Assign':
                s['targets'] = [rewrite_expr(tgt, hoisted) for tgt in s.get('targets', [])]
                s['values'] = [rewrite_expr(v, hoisted) for v in s.get('values', [])]
            elif t == 'ExprStat':
                s['expr'] = rewrite_expr(s['expr'], hoisted)
            elif t == 'If':
                s['cond'] = rewrite_expr(s['cond'], hoisted)
                rewrite_stmts(s['body'], hoisted)
                s['elseifs'] = [(rewrite_expr(c, hoisted), b) for c, b in s['elseifs']]
                for _, b in s['elseifs']:
                    rewrite_stmts(b, hoisted)
                if s['orelse'] is not None:
                    rewrite_stmts(s['orelse'], hoisted)
            elif t == 'While':
                s['cond'] = rewrite_expr(s['cond'], hoisted)
                rewrite_stmts(s['body'], hoisted)
            elif t == 'Repeat':
                rewrite_stmts(s['body'], hoisted)
                s['cond'] = rewrite_expr(s['cond'], hoisted)
            elif t == 'NumericFor':
                s['start'] = rewrite_expr(s['start'], hoisted)
                s['limit'] = rewrite_expr(s['limit'], hoisted)
                if s['step'] is not None:
                    s['step'] = rewrite_expr(s['step'], hoisted)
                rewrite_stmts(s['body'], hoisted)
            elif t == 'GenericFor':
                s['iters'] = [rewrite_expr(it, hoisted) for it in s['iters']]
                rewrite_stmts(s['body'], hoisted)
            elif t == 'Do':
                rewrite_stmts(s['body'], hoisted)
            elif t in ('LocalFunction', 'FunctionStmt'):
                if len(s['body']) < 4:
                    rewrite_stmts(s['body'], hoisted)

    for stmts, nparams, fn_counts in fn_records:
        if not fn_counts:
            continue
        existing = nparams + _count_fn_locals(stmts)
        budget = max(0, min(24, 150 - existing))
        if budget <= 0:
            hoisted = {}
        else:
            ranked = sorted(fn_counts.items(), key=lambda x: -x[1])[:budget]
            hoisted = {k: gen_name_fn(rng) for k, _ in ranked}
        rewrite_stmts(stmts, hoisted)
        if hoisted:
            h_names = []
            h_vals = []
            for k, lname in hoisted.items():
                h_names.append(lname)
                if k[0] == 'N':
                    slot = num_slot[num_map[k[1]]]
                    h_vals.append(N('Call', fn=N('Name', name=nv_var), args=[N('Number', raw=str(slot))]))
                else:
                    slot = str_slot[str_map[k[1]]]
                    h_vals.append(N('Call', fn=N('Name', name=sv_var), args=[N('Number', raw=str(slot))]))
            stmts.insert(0, N('Local', names=h_names, attribs=[None] * len(h_names), values=h_vals))

    return shuf_nums, shuf_strs


def _make_true_pred(rng, inv_t_var, inv_f_var, z0_var):
    kind = rng.randrange(4 if z0_var else 2)
    if kind == 0:
        return N('Name', name=inv_t_var)
    if kind == 1:
        return N('Unop', op='not', operand=N('Name', name=inv_f_var))
    if kind == 2:
        return N('Binop', op='==', left=N('Name', name=z0_var), right=N('Number', raw='0'))
    return N('Binop', op='and', left=N('Name', name=inv_t_var), right=N('Binop', op='==', left=N('Name', name=z0_var), right=N('Number', raw='0')))


def _make_poly_poison(ctx, inv_t_var, inv_f_var, z0_var=None):
    rng = ctx.rng
    va = ctx.gen()
    vb = ctx.gen()
    vc = ctx.gen()
    v1 = rng.randint(17, 997)
    v2 = rng.randint(13, 503)
    v3 = rng.randint(5, 89)
    variant = rng.randrange(6)
    if variant == 0:
        cond = N('Name', name=inv_f_var)
        body = [
            N('Local', names=[va, vb, vc], attribs=[None, None, None],
              values=[N('Number', raw=str(v1)), N('Number', raw=str(v2)), N('Number', raw='0')]),
            N('While', cond=N('Name', name=inv_t_var), body=[
                N('Repeat', body=[
                    N('Assign', targets=[N('Name', name=va)],
                      values=[N('Binop', op='+', left=N('Name', name=va), right=N('Name', name=vb))], op='='),
                ], cond=N('Name', name=inv_f_var)),
                N('If', cond=N('Binop', op='==', left=N('Name', name=va), right=N('Number', raw=str(v1 + v2))),
                  body=[N('Break')], elseifs=[], orelse=None),
            ]),
        ]
    elif variant == 1:
        cond = N('Binop', op='~=', left=N('Name', name=z0_var), right=N('Number', raw='0')) if z0_var else N('Name', name=inv_f_var)
        body = [
            N('Local', names=[va], attribs=[None], values=[N('Number', raw=str(v1))]),
            N('While', cond=N('Binop', op='<', left=N('Name', name=va), right=N('Number', raw=str(v1 + v2))), body=[
                N('Assign', targets=[N('Name', name=va)],
                  values=[N('Binop', op='+', left=N('Name', name=va), right=N('Number', raw=str(v3)))], op='='),
            ]),
        ]
    elif variant == 2:
        cond = N('Unop', op='not', operand=N('Name', name=inv_t_var))
        body = [
            N('Local', names=[va], attribs=[None], values=[N('Table', fields=[
                {'kind': 'item', 'key': None, 'value': N('Number', raw=str(v1))},
                {'kind': 'item', 'key': None, 'value': N('Number', raw=str(v2))},
            ])]),
            N('NumericFor', var=vb, start=N('Number', raw='1'), limit=N('Number', raw=str(v3)), step=None, body=[
                N('Assign', targets=[N('Index', dot=False, obj=N('Name', name=va), key=N('Number', raw='1'))],
                  values=[N('Binop', op='+', left=N('Index', dot=False, obj=N('Name', name=va), key=N('Number', raw='1')), right=N('Name', name=vb))], op='='),
            ]),
        ]
    elif variant == 3:
        cond = (
            N('Binop', op='==', left=N('Binop', op='+', left=N('Name', name=z0_var), right=N('Number', raw=str(v1))), right=N('Number', raw=str(v1 + v3)))
            if z0_var else N('Binop', op='==', left=N('Name', name=inv_f_var), right=N('Name', name=inv_t_var))
        )
        body = [
            N('Local', names=[va], attribs=[None], values=[N('Number', raw=str(v2))]),
            N('Repeat', body=[
                N('Assign', targets=[N('Name', name=va)],
                  values=[N('Binop', op='+', left=N('Name', name=va), right=N('Number', raw=str(v3)))], op='='),
            ], cond=N('Binop', op='>', left=N('Name', name=va), right=N('Number', raw=str(v2 + v1)))),
        ]
    elif variant == 4:
        cond = N('Binop', op='and', left=N('Name', name=inv_f_var), right=N('Name', name=inv_t_var))
        body = [
            N('Local', names=[va, vb], attribs=[None, None], values=[N('Number', raw=str(v1)), N('Number', raw=str(v2))]),
            N('While', cond=N('Name', name=inv_t_var), body=[
                N('Assign', targets=[N('Name', name=va)],
                  values=[N('Binop', op='+', left=N('Name', name=va), right=N('Name', name=vb))], op='='),
                N('If', cond=N('Binop', op='>', left=N('Name', name=va), right=N('Number', raw=str(v1 + v2 * 2))),
                  body=[N('Break')], elseifs=[], orelse=None),
            ]),
        ]
    else:
        cond = (
            N('Binop', op='or', left=N('Unop', op='not', operand=N('Name', name=inv_t_var)),
              right=N('Binop', op='~=', left=N('Name', name=z0_var), right=N('Number', raw='0')))
            if z0_var else N('Name', name=inv_f_var)
        )
        body = [
            N('Local', names=[va], attribs=[None], values=[N('Number', raw=str(v1))]),
            N('If', cond=N('Name', name=inv_f_var),
              body=[N('Assign', targets=[N('Name', name=va)], values=[N('Binop', op='+', left=N('Name', name=va), right=N('Number', raw=str(v2)))], op='=')],
              elseifs=[],
              orelse=[N('Assign', targets=[N('Name', name=va)], values=[N('Binop', op='-', left=N('Name', name=va), right=N('Number', raw=str(v3)))], op='=')]),
        ]
    return N('If', cond=cond, body=body, elseifs=[], orelse=None)


def _native_flatten_block(stmts, ctx, in_loop, inv_t_var, inv_f_var, loop_depth=0, z0_var=None):
    def walk_expr_nat(expr):
        t = expr['type']
        if t == 'FunctionExpr':
            expr['body'] = _native_flatten_block(expr['body'], ctx, False, inv_t_var, inv_f_var, 0, z0_var)
        elif t == 'Call':
            walk_expr_nat(expr['fn'])
            for a in expr['args']:
                walk_expr_nat(a)
        elif t == 'MethodCall':
            walk_expr_nat(expr['obj'])
            for a in expr['args']:
                walk_expr_nat(a)
        elif t == 'Binop':
            walk_expr_nat(expr['left'])
            walk_expr_nat(expr['right'])
        elif t == 'Unop':
            walk_expr_nat(expr['operand'])
        elif t == 'Paren':
            walk_expr_nat(expr['expr'])
        elif t == 'Index':
            walk_expr_nat(expr['obj'])
            if not expr['dot']:
                walk_expr_nat(expr['key'])
        elif t == 'Table':
            for f in expr['fields']:
                if f['key'] is not None and f['kind'] == 'computed':
                    walk_expr_nat(f['key'])
                walk_expr_nat(f['value'])

    out_stmts = []
    for s in stmts:
        t = s['type']
        if t == 'If':
            walk_expr_nat(s['cond'])
            s['body'] = _native_flatten_block(s['body'], ctx, in_loop, inv_t_var, inv_f_var, loop_depth, z0_var)
            new_elseifs = []
            for c, b in s['elseifs']:
                walk_expr_nat(c)
                new_elseifs.append((c, _native_flatten_block(b, ctx, in_loop, inv_t_var, inv_f_var, loop_depth, z0_var)))
            s['elseifs'] = new_elseifs
            if s['orelse'] is not None:
                s['orelse'] = _native_flatten_block(s['orelse'], ctx, in_loop, inv_t_var, inv_f_var, loop_depth, z0_var)
            out_stmts.append(s)
        elif t == 'While':
            walk_expr_nat(s['cond'])
            s['body'] = _native_flatten_block(s['body'], ctx, True, inv_t_var, inv_f_var, loop_depth + 1, z0_var)
            if loop_depth == 0:
                out_stmts.append(N('If', cond=_make_true_pred(ctx.rng, inv_t_var, inv_f_var, z0_var), body=[s], elseifs=[], orelse=[_make_poly_poison(ctx, inv_t_var, inv_f_var, z0_var)]))
            else:
                out_stmts.append(s)
        elif t == 'Repeat':
            s['body'] = _native_flatten_block(s['body'], ctx, True, inv_t_var, inv_f_var, loop_depth + 1, z0_var)
            walk_expr_nat(s['cond'])
            if loop_depth == 0:
                out_stmts.append(N('If', cond=_make_true_pred(ctx.rng, inv_t_var, inv_f_var, z0_var), body=[s], elseifs=[], orelse=[_make_poly_poison(ctx, inv_t_var, inv_f_var, z0_var)]))
            else:
                out_stmts.append(s)
        elif t == 'NumericFor':
            walk_expr_nat(s['start'])
            walk_expr_nat(s['limit'])
            if s['step'] is not None:
                walk_expr_nat(s['step'])
            s['body'] = _native_flatten_block(s['body'], ctx, True, inv_t_var, inv_f_var, loop_depth + 1, z0_var)
            if loop_depth == 0:
                out_stmts.append(N('If', cond=_make_true_pred(ctx.rng, inv_t_var, inv_f_var, z0_var), body=[s], elseifs=[], orelse=[_make_poly_poison(ctx, inv_t_var, inv_f_var, z0_var)]))
            else:
                out_stmts.append(s)
        elif t == 'GenericFor':
            for it in s['iters']:
                walk_expr_nat(it)
            s['body'] = _native_flatten_block(s['body'], ctx, True, inv_t_var, inv_f_var, loop_depth + 1, z0_var)
            if loop_depth == 0:
                out_stmts.append(N('If', cond=_make_true_pred(ctx.rng, inv_t_var, inv_f_var, z0_var), body=[s], elseifs=[], orelse=[_make_poly_poison(ctx, inv_t_var, inv_f_var, z0_var)]))
            else:
                out_stmts.append(s)
        elif t == 'Do':
            s['body'] = _native_flatten_block(s['body'], ctx, in_loop, inv_t_var, inv_f_var, loop_depth, z0_var)
            out_stmts.append(s)
        elif t in ('LocalFunction', 'FunctionStmt'):
            s['body'] = _native_flatten_block(s['body'], ctx, False, inv_t_var, inv_f_var, 0, z0_var)
            out_stmts.append(s)
        elif t in ('Local', 'Return'):
            for v in s.get('values', []):
                walk_expr_nat(v)
            out_stmts.append(s)
        elif t == 'Assign':
            for tgt in s.get('targets', []):
                walk_expr_nat(tgt)
            for v in s.get('values', []):
                walk_expr_nat(v)
            out_stmts.append(s)
        elif t == 'ExprStat':
            walk_expr_nat(s['expr'])
            out_stmts.append(s)
        else:
            out_stmts.append(s)

    if in_loop or len(out_stmts) < 3 or contains_goto_or_label(out_stmts) or has_mid_block_return(out_stmts) or stmt_list_contains_own_break_or_continue(out_stmts):
        return out_stmts

    used = set()
    rng = ctx.rng
    forward_names = []
    for s in out_stmts:
        forward_names.extend(collect_local_names(s))
    sm_var = ctx.gen()
    n = len(out_stmts)
    state_ids = [ctx.sid(used) for _ in range(n)]
    exit_sid = ctx.sid(used)
    sm_name = N('Name', name=sm_var)
    def make_next_assign(cur_sid, nxt_sid):
        if rng.randrange(2) == 0:
            xval = cur_sid ^ nxt_sid
            rhs = N('Call', fn=N('Index', dot=True, obj=N('Name', name='bit32'), key=N('String', value='bxor')),
                    args=[sm_name, N('Number', raw=str(xval))])
        else:
            diff = nxt_sid - cur_sid
            step_expr = N('Binop', op='+', left=sm_name, right=N('Paren', expr=N('Number', raw=str(diff))))
            rhs = N('Binop', op='+', left=step_expr, right=N('Name', name=z0_var)) if z0_var else step_expr
        return N('Assign', targets=[sm_name], values=[rhs], op='=')

    cases = []
    for idx, s in enumerate(out_stmts):
        nd = stmt_to_non_declaring(s)
        blk = [nd] if nd is not None else []
        nxt = state_ids[idx + 1] if idx + 1 < n else exit_sid
        ends_flow = bool(blk) and blk[-1]['type'] in ('Return', 'Break')
        if not ends_flow:
            blk.append(make_next_assign(state_ids[idx], nxt))
        cases.append((state_ids[idx], blk))

    n_junk = max(3, min(6, n))
    for _ in range(n_junk):
        jsid = ctx.sid(used)
        fake_next = rng.choice(state_ids + [exit_sid])
        cases.append((jsid, [_make_poly_poison(ctx, inv_t_var, inv_f_var, z0_var), make_next_assign(jsid, fake_next)]))

    cases.sort(key=lambda x: x[0])
    bst_if = _build_bst_if(cases, sm_name)

    res = []
    if forward_names:
        seen = list(dict.fromkeys(forward_names))
        res.append(N('Local', names=seen, attribs=[None] * len(seen), values=[]))
    res.append(N('Local', names=[sm_var], attribs=[None], values=[N('Number', raw=str(state_ids[0]))]))
    res.append(N('While', cond=N('Binop', op='~=', left=sm_name, right=N('Number', raw=str(exit_sid))), body=[bst_if]))
    return res


def native_transform_source(source, rng, gen_name_fn, nv_var, sv_var, inv_t_var, inv_f_var, detect_var=None, z0_var=None):
    try:
        chunk = parse(source)
    except LuauSyntaxError:
        return None
    nums, strs = _collect_and_hoist_vault(chunk, rng, gen_name_fn, nv_var, sv_var)
    ctx = FlattenContext(rng, gen_name_fn, detect_var=detect_var)
    try:
        chunk['body'] = _native_flatten_block(chunk['body'], ctx, False, inv_t_var, inv_f_var, 0, z0_var)
        out = unparse_block(chunk['body'])
    except Exception:
        return None
    return out, nums, strs
