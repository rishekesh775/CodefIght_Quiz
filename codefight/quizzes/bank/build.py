"""Assemble the question bank: 12 generated questions per level (+ hand-written ones where noted)."""
import random

from . import concepts, dsa, programs, sql
from .core import STEM, HINT, build_options, emit, expected, expl_trio

PER_LEVEL = 12
PROGRAM_SLUGS = ("python", "javascript", "c", "cpp", "java")
XP = {"easy": 10, "medium": 15, "hard": 20}
HINT_STEPS = ("Work through it step by step and write down the intermediate results.",
              "படிப்படியாகச் செய்து இடைநிலை முடிவுகளை எழுதுங்கள்.",
              "कदम-दर-कदम चलाएँ और बीच के नतीजे लिखते चलें।")
TRIO = ("en", "ta", "hi")


def diff_for(n):
    return "easy" if n <= 30 else "medium" if n <= 70 else "hard"


def _complexity(level, rng):
    k = (level - 1) % 10
    return min(1.0, max(0.0, k / 9 + rng.uniform(-0.2, 0.2)))


def _q(slug, level, kind, topic, code, text, hint, expl, options):
    d = diff_for(level)
    return {"language": slug, "level": level, "kind": kind, "topic": topic, "difficulty": d, "xp": XP[d],
            "code": code, "text": dict(zip(TRIO, text)), "hint": dict(zip(TRIO, hint)) if hint else {},
            "explanation": expl, "options": options}


def program_question(slug, level, rng, template):
    case = template(rng, _complexity(level, rng))
    lines = expected(case.prog)
    code = emit(case.prog, slug)
    if case.story:
        text = case.story
    else:
        text = STEM["debug" if case.kind == "debug" else ("many" if len(lines) > 1 else "one")]
    return _q(slug, level, case.kind, case.topic, code, text, HINT, expl_trio(case.note, lines),
              build_options(lines, rng))


def lookup_question(slug, level, rng, template):
    d = template(rng, _complexity(level, rng))
    lines = d["lines"]
    options = d.get("options") or build_options(lines, rng, pool=d.get("pool"))
    return _q(slug, level, d["kind"], d["topic"], d["code"], d["stem"], HINT_STEPS, expl_trio(d["note"], lines), options)


def concept_question(slug, level, row, rng):
    text, right, w1, w2, w3, why = row
    order = [right, w1, w2, w3]
    idx = list(range(4))
    rng.shuffle(idx)
    options = [{"text": {"en": order[i], "ta": "", "hi": ""}, "correct": i == 0} for i in idx]
    return _q(slug, level, "concept", "Concepts", "", (text, "", ""), None, {"en": why, "ta": "", "hi": ""}, options)


def _generated(slug, level, rng, stages, maker):
    templates = stages[(level - 1) // 10]
    out, seen, tries = [], set(), 0
    pool = []
    while len(out) < PER_LEVEL and tries < 400:
        tries += 1
        if not pool:
            pool = list(templates)
            rng.shuffle(pool)
        q = maker(slug, level, rng, pool.pop())
        key = (q["text"]["en"], q["code"])
        if key in seen:
            continue
        seen.add(key)
        out.append(q)
    return out


def questions_for(slug, level):
    rng = random.Random(f"{slug}:{level}")
    if slug in PROGRAM_SLUGS:
        qs = _generated(slug, level, rng, programs.STAGES, program_question)
        if level <= 10:
            rows = concepts.SYNTAX[slug]
            qs += [concept_question(slug, level, rows[(level * 3 + j) % len(rows)], rng) for j in range(3)]
        return qs
    if slug == "sql":
        return _generated(slug, level, rng, sql.STAGES, lookup_question)
    if slug == "dsa":
        return _generated(slug, level, rng, dsa.STAGES, lookup_question)
    pool = concepts.POOLS.get(slug)
    if pool:
        return [concept_question(slug, level, row, rng) for row in pool[(level - 1) // 10]]
    return []


def build_all():
    out = []
    for slug in PROGRAM_SLUGS + ("html-css", "sql", "dsa", "django", "react"):
        for level in range(1, 101):
            out += questions_for(slug, level)
    return out


def check(q):
    """Return an error string if the question is malformed, else ''."""
    opts = q["options"]
    if len(opts) != 4 or sum(1 for o in opts if o["correct"]) != 1:
        return "needs 4 options with exactly one correct"
    if len({o["text"]["en"] for o in opts}) != 4:
        return "options must be different"
    if not q["text"]["en"] or not q["explanation"]["en"]:
        return "missing text or explanation"
    return ""
