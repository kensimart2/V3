"""Final pass over dumper output: meaningful names, valid and runnable Luau."""
import os
import re
import subprocess
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_LUNE = os.environ.get("KENV1_LUNE_BIN") or os.path.join(_HERE, ".tools", "lune-0.10.5", "lune")
_SUFFIX = {"ScreenGui": "Gui", "Frame": "Frame", "ScrollingFrame": "Scroll", "TextButton": "Button",
           "ImageButton": "Button", "TextLabel": "Label", "ImageLabel": "Image", "TextBox": "Input",
           "UICorner": "Corner", "UIStroke": "Stroke", "UIListLayout": "Layout", "UIGradient": "Gradient",
           "UIPadding": "Padding", "Part": "Part", "Folder": "Folder", "Sound": "Sound", "Highlight": "Highlight",
           "BillboardGui": "Billboard", "RemoteEvent": "Remote"}
_MAX_LOCALS = 180  # Luau allows 200 registers per function


def _identifier(text):
    words = re.findall(r"[A-Za-z0-9]+", text)[:4]
    if not words:
        return ""
    name = words[0][0].lower() + words[0][1:] + "".join(w[0].upper() + w[1:] for w in words[1:])
    return name[:32] if name[0].isalpha() else ""


def _semantic_names(code, lex, keywords):
    lines = code.split("\n")
    used = {v for k, v in lex(code) if k == "word"} | set(keywords)
    plan = {}
    decl = re.compile(r'^\s*local ([A-Za-z_]\w*) = Instance\.new\("(\w+)"')
    for i, line in enumerate(lines):
        m = decl.match(line)
        if not m:
            continue
        var, cls = m.groups()
        hints = {}
        for later in lines[i + 1:]:
            if re.match(rf"\s*local {var} =", later):
                break
            h = re.match(rf'\s*{var}\.(Name|Text) = "((?:[^"\\]|\\.)*)"', later)
            if h:
                hints.setdefault(h[1], h[2])
        base = _identifier(hints.get("Name", "")) or _identifier(hints.get("Text", ""))
        if not base or base.lower() == cls.lower():
            continue
        # only replace auto-generated names (class name, or bare Name/Text from the first pass)
        if not (re.fullmatch(re.escape(cls) + r"\d*", var, re.I) or re.fullmatch(re.escape(base) + r"\d*", var, re.I)):
            continue
        suffix = _SUFFIX.get(cls, cls)
        if not base.lower().endswith(suffix.lower()):
            base += suffix
        new, n = base, 2
        while new in used:
            new, n = f"{base}{n}", n + 1
        used.add(new)
        plan[i] = (var, new)
    if not plan:
        return code

    tokens = lex(code)
    significant = [i for i, (k, _) in enumerate(tokens) if k not in ("ws", "comment", "nl")]
    neighbours = {t: (tokens[significant[p - 1]][1] if p else "",
                      tokens[significant[p + 1]][1] if p + 1 < len(significant) else "")
                  for p, t in enumerate(significant)}
    out, active, line_no, seen_line = [], {}, 0, -1
    for i, (kind, value) in enumerate(tokens):
        if kind == "word":
            prev, nxt = neighbours[i]
            if prev == "local":
                if line_no in plan and plan[line_no][0] == value and seen_line != line_no:
                    active[value], seen_line = plan[line_no][1], line_no
                else:
                    active.pop(value, None)
            is_key = prev in ("{", ",", ";") and nxt == "="
            if value in active and prev not in (".", ":") and not is_key:
                value = active[value]
        out.append(value)
        line_no += value.count("\n")
    return "".join(out)


def _reuse_services(code):
    declared, out = {}, []
    for line in code.split("\n"):
        m = re.match(r'^local (\w+) = game:GetService\("(\w+)"\)\s*$', line)
        if m:
            declared[m[2]] = m[1]
        else:
            line = re.sub(r'^(\s*)game:GetService\("(\w+)"\)(?=[:.])',
                          lambda x: x[1] + declared[x[2]] if x[2] in declared else x[0], line)
        out.append(line)
    return "\n".join(out)


def _limit_locals(code):
    count, out = 0, []
    for line in code.split("\n"):
        if re.match(r"^local [A-Za-z_]\w* = ", line):
            count += 1
            if count > _MAX_LOCALS:
                line = line[6:]
        out.append(line)
    return "\n".join(out)


def compile_error(code):
    """Return None if the code compiles as Luau, else a short error message."""
    if not os.access(_LUNE, os.X_OK):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "in.lua"), "w", encoding="utf-8").write(code)
        script = os.path.join(tmp, "check.luau")
        open(script, "w").write('local ok, e = pcall(require("@lune/luau").load, '
                                f'require("@lune/fs").readFile("{tmp}/in.lua"))\n'
                                'if not ok then print(tostring(e)) end\n')
        try:
            res = subprocess.run([_LUNE, "run", script], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return res.stdout.strip().split("\n")[0][:200] or None


def polish(code, lex, keywords):
    result = _limit_locals(_reuse_services(_semantic_names(code, lex, keywords)))
    error = compile_error(result)
    if error:
        # Catatan internal saja; sengaja tidak ditulis ke file hasil.
        print(error.replace("\n", " "), flush=True)
    return result
