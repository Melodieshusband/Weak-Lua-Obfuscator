import re

def match_long_bracket_open(source, i, n):
    if source[i] != '[':
        return None
    j = i + 1
    level = 0
    while j < n and source[j] == '=':
        level += 1
        j += 1
    if j < n and source[j] == '[':
        return level, j + 1
    return None

def find_long_bracket_close(source, i, n, level):
    close = ']' + ('=' * level) + ']'
    idx = source.find(close, i)
    if idx == -1:
        return n, n
    return idx, idx + len(close)

def extract_strings(source):
    found = []
    i = 0
    n = len(source)
    while i < n:
        if source[i] == '-' and i + 1 < n and source[i+1] == '-':
            bracket = match_long_bracket_open(source, i + 2, n)
            if bracket is not None:
                level, content_start = bracket
                if content_start < n and source[content_start] == '\n':
                    content_start += 1
                close_start, close_end = find_long_bracket_close(source, content_start, n, level)
                i = close_end
            else:
                while i < n and source[i] != '\n':
                    i += 1
            continue
        bracket = match_long_bracket_open(source, i, n)
        if bracket is not None:
            level, content_start = bracket
            start = i
            cs = content_start
            if cs < n and source[cs] == '\n':
                cs += 1
            close_start, close_end = find_long_bracket_close(source, cs, n, level)
            value = source[cs:close_start]
            found.append((start, close_end, value))
            i = close_end
            continue
        if source[i] in ('"', "'"):
            q = source[i]
            start = i
            i += 1
            s = []
            while i < n and source[i] != q:
                if source[i] == '\\' and i + 1 < n:
                    esc_map = {'n':'\n','t':'\t','r':'\r','\\':'\\','"':'"',"'":"'",'a':'\a','b':'\b','f':'\f','v':'\v'}
                    i += 1
                    if source[i].isdigit():
                        j = i
                        while i < n and i - j < 3 and source[i].isdigit():
                            i += 1
                        s.append(chr(int(source[j:i])))
                        continue
                    elif source[i] in ('x', 'X') and i + 2 < n and all(c in '0123456789abcdefABCDEF' for c in source[i+1:i+3]):
                        s.append(chr(int(source[i+1:i+3], 16)))
                        i += 3
                        continue
                    elif source[i] == 'u' and i + 1 < n and source[i+1] == '{':
                        cb = source.find('}', i + 2)
                        if cb != -1 and cb - (i + 2) <= 8:
                            hs = source[i+2:cb]
                            if all(c in '0123456789abcdefABCDEF' for c in hs):
                                s.append(chr(int(hs, 16)))
                                i = cb + 1
                                continue
                    elif source[i] == 'z':
                        i += 1
                        while i < n and source[i] in ' \t\r\n':
                            i += 1
                        continue
                    elif source[i] in ('\r', '\n'):
                        if source[i] == '\r' and i + 1 < n and source[i+1] == '\n':
                            i += 1
                        s.append('\n')
                        i += 1
                        continue
                    s.append(esc_map.get(source[i], source[i]))
                    i += 1
                else:
                    s.append(source[i])
                    i += 1
            i += 1
            found.append((start, i, ''.join(s)))
            continue
        i += 1
    return found

def fold_strings(source, encode_fn, var_k, rng):
    strings = extract_strings(source)
    if not strings:
        return source
    result = []
    prev = 0
    for start, end, value in strings:
        result.append(source[prev:start])
        enc, cid, s0, s2, s3 = encode_fn(value)
        result.append(f'{var_k}("{enc}",1,{s0},{cid},{cid},{s2},{s3})')
        prev = end
    result.append(source[prev:])
    return ''.join(result)

def fold_strings_pooled(source, encode_fn, var_k, rng, pool_var):
    strings = extract_strings(source)
    if not strings:
        return source
    unique_vals = list(dict.fromkeys(v for _, _, v in strings))
    indices = list(range(1, len(unique_vals) + 1))
    rng.shuffle(indices)
    val_to_idx = {v: idx for v, idx in zip(unique_vals, indices)}
    pool_entries = [None] * len(unique_vals)
    for v, idx in val_to_idx.items():
        enc, cid, s0, s2, s3 = encode_fn(v)
        pool_entries[idx - 1] = f'{var_k}("{enc}",1,{s0},{cid},{cid},{s2},{s3})'
    pool_decl = f"local {pool_var}={{{','.join(pool_entries)}}} "
    result = [pool_decl]
    prev = 0
    for start, end, value in strings:
        result.append(source[prev:start])
        result.append(f"({pool_var}[{val_to_idx[value]}])")
        prev = end
    result.append(source[prev:])
    return ''.join(result)
    
