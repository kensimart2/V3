"""Translate goofyscator's non-standard Luau dialect extensions into vanilla Luau.

goofyscator emits constructs that stock Luau (e.g. Lune 0.10.5) reject:

  1. ``const <name> ...`` / ``const function ...`` declarations -- ``const`` is
     used as an immutable-local keyword.  Luau has no such declaration keyword,
     so these are rewritten to ``local``.

  2. Condition-prefixed assignments used as the loop/if test::

         while <const|local> <name> = <cond> do ... end
         if     <const|local> <name> = <cond> then ... end

     The obfuscator means "bind <name> to <cond> and test <cond>".  Luau has no
     assignment expressions, so the header is rewritten to bind the name in a
     nested scope and test it.

The transformations are positional/lexer based (no regex backtracking) and are
no-ops for ordinary Lua/Luau sources without these constructs.
"""

from __future__ import annotations

import re

_KEYWORDS = (
    "elseif",
    "function",
    "while",
    "repeat",
    "until",
    "local",
    "const",
    "end",
    "then",
    "do",
    "for",
    "if",
    "and",
    "or",
    "not",
    "true",
    "false",
    "nil",
    "break",
)
_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NUM_RE = re.compile(r"0[xX][0-9a-fA-F]+|\d+\.\d+(?:[eE][+-]?\d+)?|\d+|\.\d+")
_BRACKETS = set("()[]{}")
# Operator characters that may be grouped into one token; brackets are handled
# separately so bracket depth tracking stays accurate.
_OP_CHARS = set("+-*/%^#~&|<>=;:.,")


def _tokenize(src: str):
    """Yield (kind, value, start, end). Strings/comments are opaque tokens."""
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "-" and src[i : i + 2] == "--":
            start = i
            if src[i + 2 : i + 3] == "[":
                j = i + 2
                while j < n and src[j] == "=":
                    j += 1
                if j < n and src[j] == "[":
                    eq = j - (i + 2)
                    close = "]" + "=" * eq + "]"
                    k = src.find(close, j + 1)
                    i = n if k < 0 else k + len(close)
                    yield ("comment", src[start:i], start, i)
                    continue
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
            yield ("comment", src[start:i], start, i)
            continue
        if c in "\"'":
            q = c
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    nxt = src[j : j + 2]
                    if nxt == "\\x":
                        h = src[j + 2 : j + 4]
                        j += 4 if (len(h) == 2 and all(ch in "0123456789abcdefABCDEF" for ch in h)) else 2
                    elif nxt == "\\u":
                        k = src.find("}", j)
                        j = (k + 1) if k >= 0 else n
                    elif nxt == "\\z":
                        j += 2
                        while j < n and src[j] in " \t\r\n":
                            j += 1
                    else:
                        j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                j += 1
            yield ("string", src[i:j], i, j)
            i = j
            continue
        if c == "[":
            # long bracket? [=[*[
            j = i + 1
            while j < n and src[j] == "=":
                j += 1
            if j < n and src[j] == "[":
                eq = j - (i + 1)
                close = "]" + "=" * eq + "]"
                k = src.find(close, j + 1)
                start = i
                i = n if k < 0 else k + len(close)
                yield ("string", src[start:i], start, i)
                continue
            # not a long bracket: fall through to a single bracket token
        if c in _BRACKETS:
            yield ("op", c, i, i + 1)
            i += 1
            continue
        matched = False
        for kw in _KEYWORDS:
            if src.startswith(kw, i):
                after = src[i + len(kw) : i + len(kw) + 1]
                if not (after.isalnum() or after == "_"):
                    kind = "name" if kw == "const" else "kw"
                    yield (kind, kw, i, i + len(kw))
                    i += len(kw)
                    matched = True
                    break
        if matched:
            continue
        m = _NAME_RE.match(src, i)
        if m:
            yield ("name", m.group(0), m.start(), m.end())
            i = m.end()
            continue
        m = _NUM_RE.match(src, i)
        if m:
            yield ("num", m.group(0), m.start(), m.end())
            i = m.end()
            continue
        j = i
        while j < n and src[j] in _OP_CHARS:
            j += 1
        if j == i:
            j = i + 1
        yield ("op", src[i:j], i, j)
        i = j


def _find_block_end(tokens, open_idx):
    """Char offset just past the ``end``/``until`` closing the block at open_idx."""
    stack = ["opened"]
    pending_do = False
    for k in range(open_idx + 1, len(tokens)):
        kind, value = tokens[k][0], tokens[k][1]
        if kind not in ("kw", "name"):
            continue
        if value in ("for", "while"):
            pending_do = True
            stack.append(value)
            continue
        if value == "do":
            if pending_do:
                pending_do = False
                continue
            stack.append("do")
            continue
        if value in ("if", "function", "repeat"):
            stack.append(value)
            continue
        if value == "end":
            if stack:
                stack.pop()
                if not stack:
                    return tokens[k][3]
            continue
        if value == "until":
            if stack and stack[-1] == "repeat":
                stack.pop()
                if not stack:
                    return tokens[k][3]
            continue
    return tokens[-1][3] if tokens else open_idx


def _iter_condition_decls(tokens):
    """Yield (kw_idx, kw_value, var_idx, eq_idx, term_idx) for condition decls."""
    i = 0
    n = len(tokens)
    while i < n:
        kind, value = tokens[i][0], tokens[i][1]
        if kind == "kw" and value in ("while", "if"):
            j = i + 1
            if j < n and tokens[j][1] in ("const", "local"):
                k = j + 1
                if (
                    k < n
                    and tokens[k][0] == "name"
                    and k + 1 < n
                    and tokens[k + 1][1] == "="
                ):
                    depth = 0
                    term = None
                    for t in range(k + 2, n):
                        tk, tv = tokens[t][0], tokens[t][1]
                        if tk == "op":
                            if tv in ("(", "[", "{"):
                                depth += 1
                            elif tv in (")", "]", "}"):
                                depth -= 1
                            continue
                        if tk == "kw" and depth == 0 and tv in ("do", "then"):
                            term = t
                            break
                    if term is not None:
                        yield i, value, k, k + 1, term
                        i = term
                        continue
        i += 1


def _is_decl_const(tokens, idx):
    """True if the `const` token at idx is a declaration keyword."""
    j = idx + 1
    if j < len(tokens) and tokens[j][1] == "function" and tokens[j][0] == "kw":
        return True
    if j < len(tokens) and tokens[j][0] == "name":
        if j + 1 < len(tokens) and tokens[j + 1][1] in (".", ":"):
            return False
        if idx == 0:
            return True
        return tokens[idx - 1][1] in _BOUNDARY_VALUES
    return False


_BOUNDARY_VALUES = {
    "",
    ";",
    "end",
    "else",
    "elseif",
    "then",
    "do",
    "repeat",
    "until",
    ")",
    "]",
    "}",
}


def fix_luau_dialect(src: str) -> str:
    if "const" not in src and not __import__("re").search(
        r"\b(?:while|if)\s+(?:const|local)\s+\w+\s*=", src
    ):
        return src
    tokens = list(_tokenize(src))
    edits: list[tuple[int, int, str]] = []
    covered: list[tuple[int, int]] = []

    cond_decls = list(_iter_condition_decls(tokens))
    broad = len(cond_decls) > 0

    # 1) condition-prefixed declarations
    for kw_idx, kw_value, var_idx, eq_idx, term_idx in cond_decls:
        var = tokens[var_idx][1]
        cond = src[tokens[eq_idx][3] : tokens[term_idx][2]]
        header_start = tokens[kw_idx][2]
        header_end = tokens[term_idx][3]
        covered.append((header_start, header_end))
        if kw_value == "while":
            new_header = f"while true do local {var} = {cond} if not {var} then break end"
            edits.append((header_start, header_end, new_header))
        else:
            edits.append((header_start, header_end, f"do local {var} = {cond} if {var} then"))
            end_pos = _find_block_end(tokens, kw_idx)
            edits.append((end_pos, end_pos, " end"))

    # 2) remaining `const` declaration keywords -> `local`
    for idx, tok in enumerate(tokens):
        if tok[0] == "name" and tok[1] == "const":
            if any(a <= tok[2] < b for a, b in covered):
                continue
            if broad:
                # In goofyscator output `const` is a keyword, so any remaining
                # `const` introducing a name/function is a declaration even when
                # the previous token is a value (minified statements lack `;`).
                j = idx + 1
                is_decl = (j < len(tokens) and tokens[j][0] == "name") or (
                    j < len(tokens)
                    and tokens[j][1] == "function"
                    and tokens[j][0] == "kw"
                )
                if is_decl and not (idx > 0 and tokens[idx - 1][1] in (".", ":")):
                    edits.append((tok[2], tok[3], "local"))
            elif _is_decl_const(tokens, idx):
                edits.append((tok[2], tok[3], "local"))

    if not edits:
        return src

    edits.sort(key=lambda e: e[0], reverse=True)
    out = src
    for start, end, text in edits:
        out = out[:start] + text + out[end:]
    return out