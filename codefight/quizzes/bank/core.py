"""Language-neutral mini programs that are emitted as Python, JavaScript, C, C++ or Java.

The expected output of every generated question is obtained by RUNNING the program (the Python
emission is executed), so answers are computed, never guessed.
"""
import contextlib
import io
import re
import random

LANGS = ("python", "javascript", "c", "cpp", "java")
IND = "    "


# ---- statement constructors ------------------------------------------------------------
def L(n, e): return ("let", n, e)
def S(n, e): return ("set", n, e)
def OP(n, op, e): return ("op", n, op, e)
def PR(e): return ("print", e)
def PS(t): return ("prints", t)
def IF(c, a, b=None): return ("if", c, a, b)
def FOR(v, a, b, body): return ("for", v, str(a), str(b), body)
def WH(c, body): return ("while", c, body)
def RET(e): return ("ret", e)
def ARR(n, vals): return ("arr", n, list(vals))
def AS(n, i, e): return ("aset", n, i, e)
def NEW(v, args): return ("new", v, list(args))
def CALL(v, m, args=()): return ("call", v, m, list(args))
def PCALL(v, m, args=()): return ("pcall", v, m, list(args))
def DEF(name, params, body): return ("def", name, list(params), body)


class Prog:
    def __init__(self, body, funcs=(), cls=None):
        self.body, self.funcs, self.cls = list(body), list(funcs), cls


class Case:
    def __init__(self, prog, note, topic, kind="output", story=None):
        self.prog, self.note, self.topic, self.kind, self.story = prog, note, topic, kind, story


# ---- emitters ----------------------------------------------------------------------------
def _e(e, lang):
    e = str(e)
    if lang == "python":
        e = e.replace("&&", " and ").replace("||", " or ")
        e = re.sub(r"!(?!=)", "not ", e)
        return re.sub(r"LEN\((\w+)\)", r"len(\1)", e)
    term = r"(\([^()]*\)|[\w.\[\]]+)"
    if lang == "javascript":
        e = re.sub(term + r" // " + term, r"Math.floor(\1 / \2)", e)
    e = e.replace("//", "/")
    if lang in ("javascript", "java"):
        return re.sub(r"LEN\((\w+)\)", r"\1.length", e)
    return re.sub(r"LEN\((\w+)\)", r"(int)(sizeof(\1) / sizeof(\1[0]))", e)


def _print(e, lang, string=False):
    if lang == "python":
        return f'print("{e}")' if string else f"print({_e(e, lang)})"
    if lang == "javascript":
        return f'console.log("{e}");' if string else f"console.log({_e(e, lang)});"
    if lang == "java":
        return f'System.out.println("{e}");' if string else f"System.out.println({_e(e, lang)});"
    if lang == "cpp":
        return f'cout << "{e}" << endl;' if string else f"cout << ({_e(e, lang)}) << endl;"
    return f'printf("{e}\\n");' if string else f'printf("%d\\n", {_e(e, lang)});'


def _args(a, lang):
    return ", ".join(_e(x, lang) for x in a)


def _if(s, lang, ind, out, elif_=False):
    _, cond, a, b = s
    pad = IND * ind
    c = _e(cond, lang)
    if lang == "python":
        out.append(f"{pad}{'elif' if elif_ else 'if'} {c}:")
        _block(a, lang, ind + 1, out)
        if b:
            if len(b) == 1 and b[0][0] == "if":
                _if(b[0], lang, ind, out, True)
            else:
                out.append(f"{pad}else:")
                _block(b, lang, ind + 1, out)
        return
    out.append(f"{pad}{'} else ' if elif_ else ''}if ({c}) {{")
    _block(a, lang, ind + 1, out)
    if b:
        if len(b) == 1 and b[0][0] == "if":
            _if(b[0], lang, ind, out, True)
            return
        out.append(f"{pad}}} else {{")
        _block(b, lang, ind + 1, out)
    out.append(f"{pad}}}")


def _block(stmts, lang, ind, out, cls=None):
    pad = IND * ind
    typed = lang in ("c", "cpp", "java")
    for s in stmts:
        k = s[0]
        if k == "let":
            decl = "int " if typed else ("let " if lang == "javascript" else "")
            out.append(f"{pad}{decl}{s[1]} = {_e(s[2], lang)}{'' if lang == 'python' else ';'}")
        elif k == "set":
            out.append(f"{pad}{s[1]} = {_e(s[2], lang)}{'' if lang == 'python' else ';'}")
        elif k == "op":
            out.append(f"{pad}{s[1]} {s[2]} {_e(s[3], lang)}{'' if lang == 'python' else ';'}")
        elif k in ("print", "prints"):
            out.append(pad + _print(s[1], lang, k == "prints"))
        elif k == "if":
            _if(s, lang, ind, out)
        elif k == "for":
            _, v, a, b, body = s
            if lang == "python":
                out.append(f"{pad}for {v} in range({_e(a, lang)}, {_e(b, lang)}):")
                _block(body, lang, ind + 1, out)
            else:
                decl = "let" if lang == "javascript" else "int"
                out.append(f"{pad}for ({decl} {v} = {_e(a, lang)}; {v} < {_e(b, lang)}; {v}++) {{")
                _block(body, lang, ind + 1, out)
                out.append(f"{pad}}}")
        elif k == "while":
            if lang == "python":
                out.append(f"{pad}while {_e(s[1], lang)}:")
                _block(s[2], lang, ind + 1, out)
            else:
                out.append(f"{pad}while ({_e(s[1], lang)}) {{")
                _block(s[2], lang, ind + 1, out)
                out.append(f"{pad}}}")
        elif k == "ret":
            out.append(f"{pad}return {_e(s[1], lang)}{'' if lang == 'python' else ';'}")
        elif k == "arr":
            vals = ", ".join(str(v) for v in s[2])
            if lang == "python":
                out.append(f"{pad}{s[1]} = [{vals}]")
            elif lang == "javascript":
                out.append(f"{pad}let {s[1]} = [{vals}];")
            elif lang == "java":
                out.append(f"{pad}int[] {s[1]} = {{{vals}}};")
            else:
                out.append(f"{pad}int {s[1]}[] = {{{vals}}};")
        elif k == "aset":
            out.append(f"{pad}{s[1]}[{_e(s[2], lang)}] = {_e(s[3], lang)}{'' if lang == 'python' else ';'}")
        elif k == "new":
            v, args = s[1], _args(s[2], lang)
            n = cls["name"]
            line = {"python": f"{v} = {n}({args})", "javascript": f"const {v} = new {n}({args});",
                    "java": f"{n} {v} = new {n}({args});", "cpp": f"{n} {v}({args});",
                    "c": f"struct {n} {v} = {{{args}}};"}[lang]
            out.append(pad + line)
        elif k == "call":
            v, m, args = s[1], s[2], _args(s[3], lang)
            out.append(pad + (f"{m}(&{v}{', ' if args else ''}{args});" if lang == "c" else
                              f"{v}.{m}({args})" + ("" if lang == "python" else ";")))
        elif k == "pcall":
            v, m, args = s[1], s[2], _args(s[3], lang)
            call = f"{m}({v}{', ' if args else ''}{args})" if lang == "c" else f"{v}.{m}({args})"
            out.append(pad + _print(call, lang))
        else:
            raise ValueError(k)


def _func(f, lang, ind, out):
    _, name, params, body = f
    pad = IND * ind
    if lang == "python":
        out.append(f"{pad}def {name}({', '.join(params)}):")
    elif lang == "javascript":
        out.append(f"{pad}function {name}({', '.join(params)}) {{")
    else:
        sig = ", ".join(f"int {p}" for p in params)
        out.append(f"{pad}{'static ' if lang == 'java' else ''}int {name}({sig}) {{")
    _block(body, lang, ind + 1, out)
    if lang != "python":
        out.append(f"{pad}}}")


def _field_expr(expr, fields, lang):
    ref = {"python": "self.{}", "javascript": "this.{}", "c": "o.{}"}.get(lang, "{}")
    for f in fields:
        expr = re.sub(rf"\b{f}\b", ref.format(f), expr)
    return expr


def _class(cls, lang, out):
    n, fields = cls["name"], cls["fields"]
    if lang == "c":
        out.append(f"struct {n} {{ " + " ".join(f"int {f};" for f in fields) + " };")
        for m, params, ops in cls["mutators"]:
            sig = ", ".join([f"struct {n} *o"] + [f"int {p}" for p in params])
            out.append(f"void {m}({sig}) {{")
            out += [f"{IND}o->{f} {op} {v};" for f, op, v in ops]
            out.append("}")
        for m, params, expr in cls["getters"]:
            sig = ", ".join([f"struct {n} o"] + [f"int {p}" for p in params])
            out.append(f"int {m}({sig}) {{ return {_field_expr(expr, fields, lang)}; }}")
        return
    if lang == "python":
        out.append(f"class {n}:")
        out.append(f"{IND}def __init__(self, {', '.join(fields)}):")
        out += [f"{IND*2}self.{f} = {f}" for f in fields]
        for m, params, ops in cls["mutators"]:
            out.append(f"{IND}def {m}({', '.join(['self'] + params)}):")
            out += [f"{IND*2}self.{f} {op} {v}" for f, op, v in ops]
        for m, params, expr in cls["getters"]:
            out.append(f"{IND}def {m}({', '.join(['self'] + params)}):")
            out.append(f"{IND*2}return {_field_expr(expr, fields, lang)}")
        return
    if lang == "javascript":
        out.append(f"class {n} {{")
        out.append(f"{IND}constructor({', '.join(fields)}) {{")
        out += [f"{IND*2}this.{f} = {f};" for f in fields]
        out.append(f"{IND}}}")
        for m, params, ops in cls["mutators"]:
            out.append(f"{IND}{m}({', '.join(params)}) {{")
            out += [f"{IND*2}this.{f} {op} {v};" for f, op, v in ops]
            out.append(f"{IND}}}")
        for m, params, expr in cls["getters"]:
            out.append(f"{IND}{m}({', '.join(params)}) {{ return {_field_expr(expr, fields, lang)}; }}")
        out.append("}")
        return
    # java / c++
    out.append(f"class {n} {{")
    if lang == "cpp":
        out.append("public:")
    out += [f"{IND}int {f};" for f in fields]
    this = "this->" if lang == "cpp" else "this."
    out.append(f"{IND}{n}({', '.join('int ' + f for f in fields)}) {{")
    out += [f"{IND*2}{this}{f} = {f};" for f in fields]
    out.append(f"{IND}}}")
    for m, params, ops in cls["mutators"]:
        out.append(f"{IND}void {m}({', '.join('int ' + p for p in params)}) {{")
        out += [f"{IND*2}{f} {op} {v};" for f, op, v in ops]
        out.append(f"{IND}}}")
    for m, params, expr in cls["getters"]:
        out.append(f"{IND}int {m}({', '.join('int ' + p for p in params)}) {{ return {expr}; }}")
    out.append("};" if lang == "cpp" else "}")


def emit(prog, lang):
    out = []
    cls = prog.cls
    if lang == "c":
        out += ["#include <stdio.h>", ""]
    elif lang == "cpp":
        out += ["#include <iostream>", "using namespace std;", ""]
    if cls and lang != "java":
        _class(cls, lang, out)
        out.append("")
    if lang == "java":
        out.append("public class Main {")
        for f in prog.funcs:
            _func(f, lang, 1, out)
            out.append("")
        out.append(f"{IND}public static void main(String[] args) {{")
        _block(prog.body, lang, 2, out, cls)
        out += [f"{IND}}}", "}"]
        if cls:
            out.append("")
            _class(cls, lang, out)
    elif lang in ("c", "cpp"):
        for f in prog.funcs:
            _func(f, lang, 0, out)
            out.append("")
        out.append("int main() {")
        _block(prog.body, lang, 1, out, cls)
        out += [f"{IND}return 0;", "}"]
    else:
        for f in prog.funcs:
            _func(f, lang, 0, out)
            out.append("")
        _block(prog.body, lang, 0, out, cls)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def expected(prog):
    """Run the Python emission and return the printed lines."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(emit(prog, "python"), "<bank>", "exec"), {"__name__": "bank"})
    return buf.getvalue().strip().splitlines()


# ---- answer options ------------------------------------------------------------------------
def _isint(x):
    try:
        int(x)
        return True
    except ValueError:
        return False


def distractors(lines, rng, extras=(), pool=None):
    """Return 3 plausible wrong answers (as strings) for an output given as a list of lines."""
    if len(lines) == 1:
        ans = lines[0]
        if _isint(ans):
            a = int(ans)
            pool = [str(x) for x in list(extras) if isinstance(x, int)]
            pool += [str(a + d) for d in (1, -1, 2, -2, 10, 3, -3)] + [str(a * 2), str(a // 2 if a else 1)]
            nonneg = a >= 0
            pool = [p for p in dict.fromkeys(pool) if p != ans and (not nonneg or int(p) >= 0)]
            rng.shuffle(pool)
            near = [p for p in pool if abs(int(p) - a) <= 3]
            rest = [p for p in pool if p not in near]
            pick = (near + rest)[:3]
            k = 100
            while len(pick) < 3:
                k += 1
                if str(k) != ans and str(k) not in pick:
                    pick.append(str(k))
            return pick
        words = list(pool) if pool else ["yes", "no", "Done", "Error", "Hello", "0", "None"]
        words = [w for w in dict.fromkeys(words) if w != ans]
        rng.shuffle(words)
        k = 0
        while len(words) < 3:
            k += 1
            words.append(f"{ans}{k}")
        return words[:3]
    seq = list(lines)
    cands = []
    nums = all(_isint(x) for x in seq)
    cands.append(seq[:-1])
    cands.append(seq[1:])
    cands.append(list(reversed(seq)))
    cands.append(seq[1:] + seq[:1])
    if nums:
        v = [int(x) for x in seq]
        cands.append([str(x + 1) for x in v])
        cands.append(seq + [str(v[-1] + (v[-1] - v[-2] if len(v) > 1 else 1))])
        cands.append([str(x - 1) if x > 0 else str(x) for x in v])
    else:
        cands.append(seq + [seq[0]])
    for w in (list(pool) if pool else [])[:6]:
        if w not in seq:
            cands.append(seq[:-1] + [w])
            cands.append(seq + [w])
    good, seen = [], {tuple(seq)}
    rng.shuffle(cands)
    for c in cands:
        t = tuple(c)
        if c and t not in seen:
            seen.add(t)
            good.append(", ".join(c))
    k = 0
    while len(good) < 3:
        k += 1
        alt = list(seq)
        alt[-1] = alt[-1] + str(k) if not nums else str(int(alt[-1]) + 5 + k)
        if tuple(alt) not in seen:
            seen.add(tuple(alt))
            good.append(", ".join(alt))
    return good[:3]


def build_options(lines, rng, extras=(), pool=None):
    right = ", ".join(lines)
    opts = [right] + distractors(lines, rng, extras, pool)
    order = list(range(4))
    rng.shuffle(order)
    return [{"text": {"en": opts[i], "ta": "", "hi": ""}, "correct": i == 0} for i in order]


# ---- translated stems ------------------------------------------------------------------------
STEM = {
    "one": ("What does this program print?", "இந்த நிரல் என்ன அச்சிடும்?", "यह प्रोग्राम क्या प्रिंट करेगा?"),
    "many": ("What does this program print? (Printed lines are shown in order, separated by commas.)",
             "இந்த நிரல் என்ன அச்சிடும்? (அச்சிடப்படும் வரிகள் வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
             "यह प्रोग्राम क्या प्रिंट करेगा? (प्रिंट होने वाली पंक्तियाँ क्रम से, कॉमा से अलग दिखाई गई हैं।)"),
    "debug": ("This program has a mistake. What does it actually print?",
              "இந்த நிரலில் பிழை உள்ளது. இது உண்மையில் என்ன அச்சிடும்?",
              "इस प्रोग्राम में गलती है। यह असल में क्या प्रिंट करेगा?"),
}
HINT = ("Trace the variables line by line, writing down each new value.",
        "மாறிகளின் மதிப்பை ஒவ்வொரு வரியாகப் பின்தொடர்ந்து எழுதுங்கள்.",
        "हर पंक्ति के बाद वेरिएबल का नया मान लिखते चलें।")


def expl_trio(note, lines):
    ans = ", ".join(lines)
    return {"en": f"{note} The output is: {ans}.",
            "ta": f"படிப்படியாகக் கண்டறிந்தால் வெளியீடு: {ans}.",
            "hi": f"कदम-दर-कदम चलाने पर आउटपुट: {ans}।"}
