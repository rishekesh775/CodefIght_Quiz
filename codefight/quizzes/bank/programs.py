"""Ten stages of language-neutral 'predict the output' templates (used by Python, JavaScript, C, C++, Java)."""
from .core import *  # noqa: F401,F403

WORDS = ["Hello", "Code", "Fight", "Quiz", "Learn", "Win", "Level", "Start", "Done", "Go"]
NAMES = ["a", "b", "x", "y", "p", "q", "m", "n"]


def hi(c, base, extra):
    return base + int(c * extra)


# ---- stage 1: fundamentals -------------------------------------------------------------------
def f_print_seq(rng, c):
    ws = rng.sample(WORDS, rng.randint(2, 3 + int(c * 2)))
    body = [PS(w) for w in ws]
    if c > .5:
        body.insert(rng.randint(0, len(body)), PR(str(rng.randint(1, 99))))
    return Case(Prog(body), "Each print statement writes one line, from top to bottom.", "Print order")


def f_print_math(rng, c):
    a, b = rng.randint(2, hi(c, 9, 15)), rng.randint(2, hi(c, 9, 15))
    k = rng.randint(1, a + b)
    ex = rng.sample([f"{a} + {b}", f"{a} * {b}", f"{a + b} - {k}", f"{a} * {b} + {k}"], rng.randint(2, 3))
    return Case(Prog([PR(e) for e in ex]), "Each expression is calculated first, then its value is printed.", "Printing values")


def f_print_mix(rng, c):
    a, b = rng.randint(2, 9), rng.randint(2, 9)
    body = [PS(rng.choice(WORDS)), PR(f"{a} + {b}"), PS(rng.choice(WORDS)), PR(f"{a} * {b}")]
    return Case(Prog(body), "Text is printed as written, numbers are calculated before printing.", "Text and numbers")


# ---- stage 2: variables ------------------------------------------------------------------------
def v_swap(rng, c):
    a, b = rng.sample(NAMES, 2)
    va, vb = rng.randint(1, hi(c, 9, 40)), rng.randint(1, hi(c, 9, 40))
    body = [L(a, va), L(b, vb), L("temp", a), S(a, b), S(b, "temp"), PR(a), PR(b)]
    return Case(Prog(body), f"The values of {a} and {b} are swapped using temp.", "Swapping variables")


def v_chain(rng, c):
    a, b, k = rng.randint(2, hi(c, 9, 20)), rng.randint(2, 9), rng.randint(2, 5)
    body = [L("x", a), L("y", f"x + {b}"), S("x", f"y * {k}"), PR("x"), PR("y")]
    return Case(Prog(body), "A variable keeps its value until it is assigned again; y was fixed before x changed.", "Assignment")


def v_update(rng, c):
    a, b, k = rng.randint(1, hi(c, 9, 30)), rng.randint(1, 9), rng.randint(2, 4)
    body = [L("total", a), OP("total", "+=", b), OP("total", "*=", k), PR("total")]
    if c > .6:
        body.insert(3, OP("total", "-=", rng.randint(1, a)))
    return Case(Prog(body), "Each compound assignment updates total using its latest value.", "Updating a variable")


def v_divmod(rng, c):
    b = rng.randint(2, hi(c, 9, 10))
    a = rng.randint(b + 1, b * hi(c, 6, 10) + b - 1)
    return Case(Prog([L("a", a), L("b", b), PR("a // b"), PR("a % b")]),
                "Integer division gives the whole-number quotient and % gives the remainder.", "Quotient and remainder")


# ---- stage 3: operators ------------------------------------------------------------------------
def o_prec(rng, c):
    a, b, k = rng.randint(2, hi(c, 9, 10)), rng.randint(2, 9), rng.randint(2, 9)
    ex = [f"{a} + {b} * {k}", f"({a} + {b}) * {k}"]
    if c > .5:
        ex.append(f"{a} * {b} % {k} + {k}")
    return Case(Prog([PR(e) for e in ex]), "Brackets first, then * / %, then + -.", "Operator precedence")


def o_compound(rng, c):
    v = rng.randint(2, hi(c, 9, 20))
    ops = rng.sample([("+=", rng.randint(1, 9)), ("*=", rng.randint(2, 4)), ("-=", rng.randint(1, v))], 3)
    body = [L("x", v)] + [OP("x", o, k) for o, k in ops] + [PR("x")]
    return Case(Prog(body), "Apply each compound assignment in order to the running value of x.", "Compound assignment")


def o_modmix(rng, c):
    a, b, k, d = rng.randint(10, hi(c, 40, 60)), rng.randint(3, 9), rng.randint(1, 9), rng.randint(2, 5)
    return Case(Prog([PR(f"{a} % {b} + {k}"), PR(f"{a} // {d} + {b}")]),
                "Evaluate % and // first (left to right), then add.", "Modulo and division")


def o_compare(rng, c):
    a, b = rng.randint(1, hi(c, 15, 20)), rng.randint(1, hi(c, 15, 20))
    cond = rng.choice([f"a > b", f"a == b", f"a + 1 > b", "a % 2 == 0 && b % 2 == 0", "a > b || b > 10"])
    body = [L("a", a), L("b", b), IF(cond, [PS("yes")], [PS("no")])]
    return Case(Prog(body), f"The condition `{cond}` is checked with a={a} and b={b}.".replace("&&", "and").replace("||", "or"),
                "Comparison and logic")


# ---- stage 4: conditions ----------------------------------------------------------------------
def c_evenodd(rng, c):
    n = rng.randint(1, hi(c, 20, 80))
    body = [L("n", n), IF("n % 2 == 0", [PS("even")], [PS("odd")])]
    if c > .4:
        body.append(IF(f"n > {rng.randint(5, 40)}", [PS("big")], [PS("small")]))
    return Case(Prog(body), "n % 2 is 0 for even numbers.", "if / else")


def c_grade(rng, c):
    m = rng.randint(20, 100)
    t1, t2, t3 = 90, rng.choice([70, 75, 80]), rng.choice([40, 50, 60])
    chain = IF(f"m >= {t1}", [PS("A")], [IF(f"m >= {t2}", [PS("B")], [IF(f"m >= {t3}", [PS("C")], [PS("D")])])])
    return Case(Prog([L("m", m), chain]), f"The first true condition wins; marks={m}.", "else-if chain")


def c_logic(rng, c):
    a, b = rng.randint(1, 20), rng.randint(1, 20)
    op = rng.choice(["&&", "||"])
    t1, t2 = rng.randint(3, 15), rng.randint(3, 15)
    cond = f"a > {t1} {op} b < {t2}"
    body = [L("a", a), L("b", b), IF(cond, [PR("a + b")], [PR("a - b" if a >= b else "b - a")])]
    return Case(Prog(body), "&& needs both parts true, || needs at least one.", "Logical operators")


def c_nested(rng, c):
    a, b = rng.randint(1, 20), rng.randint(1, 20)
    t1, t2 = rng.randint(4, 12), rng.randint(4, 12)
    inner = IF(f"b > {t2}", [PS("both")], [PS("first")])
    body = [L("a", a), L("b", b), IF(f"a > {t1}", [inner], [PS("none")])]
    return Case(Prog(body), "The inner if runs only when the outer condition is true.", "Nested conditions")


def c_ticket(rng, c):
    age = rng.randint(2, 80)
    t1, t2, p = rng.choice([10, 12]), rng.choice([60, 65]), rng.choice([100, 120, 150, 200])
    body = [L("age", age), L("price", p), IF(f"age < {t1} || age >= {t2}", [S("price", "price // 2")]), PR("price")]
    story = ("A cinema program charges half price for children and senior citizens. What price does it print?",
             "ஒரு திரையரங்கு நிரல் குழந்தைகளுக்கும் முதியவர்களுக்கும் பாதிக் கட்டணம் வசூலிக்கிறது. அது என்ன விலையை அச்சிடும்?",
             "एक सिनेमा प्रोग्राम बच्चों और बुज़ुर्गों से आधा शुल्क लेता है। यह कौन-सी कीमत प्रिंट करेगा?")
    return Case(Prog(body), f"With age {age} the discount condition is {'true' if (age < t1 or age >= t2) else 'false'}.",
                "Real-world condition", "scenario", story)


# ---- stage 5: loops -----------------------------------------------------------------------------
def l_sum(rng, c):
    a = rng.randint(0, 3)
    b = rng.randint(a + 3, hi(c, 8, 10))
    body = [L("s", 0), FOR("i", a, b, [OP("s", "+=", "i")]), PR("s")]
    return Case(Prog(body), f"The loop runs for i from {a} up to {b - 1} (the end value is not included).", "for loop sum")


def l_print(rng, c):
    n, k = rng.randint(3, hi(c, 4, 3)), rng.randint(2, 7)
    return Case(Prog([FOR("i", 1, n + 1, [PR(f"i * {k}")])]), f"i takes the values 1 to {n}; each is multiplied by {k}.", "Loop output")


def l_while(rng, c):
    x, lim = rng.randint(1, 4), rng.randint(20, hi(c, 60, 300))
    body = [L("x", x), L("count", 0), WH(f"x < {lim}", [S("x", "x * 2"), OP("count", "+=", 1)]), PR("x"), PR("count")]
    return Case(Prog(body), f"x doubles until it is no longer below {lim}.", "while loop")


def l_nested(rng, c):
    a, b = rng.randint(2, hi(c, 4, 3)), rng.randint(2, hi(c, 4, 3))
    body = [L("count", 0), FOR("i", 0, a, [FOR("j", 0, b, [OP("count", "+=", "i + j")])]), PR("count")]
    return Case(Prog(body), f"The inner loop runs {b} times for each of the {a} outer rounds.", "Nested loops")


def l_countif(rng, c):
    n, k = rng.randint(8, hi(c, 20, 30)), rng.randint(2, 5)
    body = [L("count", 0), FOR("i", 1, n + 1, [IF(f"i % {k} == 0", [OP("count", "+=", 1)])]), PR("count")]
    return Case(Prog(body), f"It counts the multiples of {k} from 1 to {n}.", "Loop with condition")


# ---- stage 6: functions -------------------------------------------------------------------------
def fn_basic(rng, c):
    k = rng.randint(1, 9)
    a, b = rng.randint(2, hi(c, 9, 10)), rng.randint(2, 9)
    f = DEF("calc", ["a", "b"], [RET(f"a * b + {k}")])
    return Case(Prog([PR(f"calc({a}, {b})"), PR(f"calc({b}, {a})")], [f]), "The function returns a * b + %d for the values it receives." % k, "Function call")


def fn_nested(rng, c):
    k, d = rng.randint(1, 9), rng.randint(2, 4)
    fs = [DEF("twice", ["x"], [RET("x * 2")]), DEF("plus_k", ["x"], [RET(f"x + {k}")])]
    v = rng.randint(2, hi(c, 9, 10))
    return Case(Prog([PR(f"twice(plus_k({v}))"), PR(f"plus_k(twice({v}))")], fs),
                "The inner call runs first and its result becomes the argument.", "Nested calls")


def fn_scope(rng, c):
    v, k = rng.randint(1, 20), rng.randint(2, 15)
    f = DEF("bump", ["x"], [S("x", f"x + {k}"), RET("x")])
    return Case(Prog([L("v", v), L("r", "bump(v)"), PR("v"), PR("r")], [f]),
                "The function changes its own copy of the argument; v in the caller is unchanged.", "Pass by value")


def fn_loop(rng, c):
    n = rng.randint(4, hi(c, 8, 12))
    f = DEF("sum_to", ["n"], [L("s", 0), FOR("i", 1, "n + 1", [OP("s", "+=", "i")]), RET("s")])
    return Case(Prog([PR(f"sum_to({n})")], [f]), f"sum_to adds 1 + 2 + ... + {n}.", "Function with loop")


def fn_max(rng, c):
    a, b, d = rng.randint(1, 50), rng.randint(1, 50), rng.randint(1, 50)
    f = DEF("max_of", ["a", "b"], [IF("a > b", [RET("a")], [RET("b")])])
    return Case(Prog([PR(f"max_of({a}, {b})"), PR(f"max_of(max_of({a}, {b}), {d})")], [f]),
                "max_of returns the larger of its two arguments.", "Function with condition")


# ---- stage 7: arrays / lists ------------------------------------------------------------------
def _arr(rng, c, lo=2, top=9):
    return [rng.randint(lo, top + int(c * 20)) for _ in range(rng.randint(4, 5 + int(c * 3)))]


def a_index(rng, c):
    v = _arr(rng, c)
    i, j = rng.sample(range(len(v)), 2)
    body = [ARR("a", v), PR(f"a[{i}] + a[{j}]"), PR("a[LEN(a) - 1]")]
    return Case(Prog(body), "Indexes start at 0; the last index is length - 1.", "Indexing")


def a_sum(rng, c):
    v = _arr(rng, c)
    body = [ARR("a", v), L("s", 0), FOR("i", 0, "LEN(a)", [OP("s", "+=", "a[i]")]), PR("s")]
    return Case(Prog(body), "The loop visits every element once and adds it to s.", "Summing an array")


def a_max(rng, c):
    v = _arr(rng, c)
    body = [ARR("a", v), L("m", "a[0]"), FOR("i", 1, "LEN(a)", [IF("a[i] > m", [S("m", "a[i]")])]), PR("m")]
    return Case(Prog(body), "m keeps the largest value seen so far.", "Finding the maximum")


def a_modify(rng, c):
    v = _arr(rng, c)
    i = rng.randrange(len(v))
    body = [ARR("a", v), AS("a", i, f"a[{i}] * 2"), FOR("k", 0, "LEN(a)", [PR("a[k]")])]
    return Case(Prog(body), f"Element {i} is doubled before the loop prints everything.", "Changing elements")


def a_count(rng, c):
    v = _arr(rng, c)
    t = rng.randint(4, 12)
    body = [ARR("a", v), L("count", 0), FOR("i", 0, "LEN(a)", [IF(f"a[i] > {t}", [OP("count", "+=", 1)])]), PR("count")]
    return Case(Prog(body), f"It counts the elements greater than {t}.", "Counting with a condition")


# ---- stage 8: objects --------------------------------------------------------------------------
RECT = dict(name="Rect", fields=["w", "h"],
            mutators=[("grow", ["n"], [("w", "+=", "n"), ("h", "+=", "n")])],
            getters=[("area", [], "w * h"), ("perimeter", [], "2 * (w + h)")])
COUNTER = dict(name="Counter", fields=["value"],
               mutators=[("add", ["n"], [("value", "+=", "n")]), ("double_it", [], [("value", "*=", "2")])],
               getters=[("get", [], "value")])


def o_rect(rng, c):
    w, h, n = rng.randint(2, 9), rng.randint(2, 9), rng.randint(1, 4)
    body = [NEW("r", [w, h]), PCALL("r", "area")]
    body += [CALL("r", "grow", [n]), PCALL("r", rng.choice(["area", "perimeter"]))]
    return Case(Prog(body, cls=RECT), "Each method works on the object's current w and h.", "Methods and fields")


def o_counter(rng, c):
    st = rng.randint(0, 9)
    body = [NEW("c", [st]), CALL("c", "add", [rng.randint(1, 9)]), CALL("c", "double_it"), PCALL("c", "get")]
    if c > .5:
        body.insert(3, CALL("c", "add", [rng.randint(1, 9)]))
    return Case(Prog(body, cls=COUNTER), "The object remembers its value between method calls.", "Object state")


def o_two(rng, c):
    a, b, n = rng.randint(1, 9), rng.randint(1, 9), rng.randint(1, 9)
    body = [NEW("c1", [a]), NEW("c2", [b]), CALL("c1", "add", [n]), PCALL("c1", "get"), PCALL("c2", "get")]
    return Case(Prog(body, cls=COUNTER), "Each object has its own copy of the data; changing c1 does not touch c2.", "Separate objects")


# ---- stage 9: debugging and algorithms ---------------------------------------------------------
def d_offby(rng, c):
    n = rng.randint(4, hi(c, 7, 8))
    body = [L("s", 0), FOR("i", 1, n, [OP("s", "+=", "i")]), PR("s")]
    story = (f"This program should add the numbers 1 to {n}, but it prints a different total. What does it actually print?",
             f"இந்த நிரல் 1 முதல் {n} வரையிலான எண்களைக் கூட்ட வேண்டும், ஆனால் வேறு மொத்தத்தை அச்சிடுகிறது. உண்மையில் என்ன அச்சிடும்?",
             f"यह प्रोग्राम 1 से {n} तक की संख्याओं को जोड़ना चाहिए, लेकिन अलग कुल प्रिंट करता है। असल में यह क्या प्रिंट करेगा?")
    return Case(Prog(body), f"The loop stops before {n}, so {n} is never added (off-by-one bug).", "Off-by-one bug", "debug", story)


def d_wrongvar(rng, c):
    a, b = rng.randint(2, 9), rng.randint(2, 9)
    body = [L("w", a), L("h", b), L("area", "w * w"), PR("area")]
    story = (f"A program should print the area of a {a} by {b} rectangle, but it prints a different number. What does it print?",
             f"{a} by {b} செவ்வகத்தின் பரப்பளவை நிரல் அச்சிட வேண்டும், ஆனால் வேறு எண்ணை அச்சிடுகிறது. அது என்ன அச்சிடும்?",
             f"प्रोग्राम को {a} गुणा {b} आयत का क्षेत्रफल प्रिंट करना चाहिए, लेकिन वह दूसरी संख्या प्रिंट करता है। वह क्या प्रिंट करेगा?")
    return Case(Prog(body), "The code multiplies w by w instead of w by h.", "Wrong variable bug", "debug", story)


def d_gcd(rng, c):
    g = rng.randint(2, 9)
    a, b = g * rng.randint(2, hi(c, 6, 8)), g * rng.randint(2, hi(c, 6, 8))
    f = DEF("gcd_of", ["a", "b"], [WH("b != 0", [L("t", "b"), S("b", "a % b"), S("a", "t")]), RET("a")])
    return Case(Prog([PR(f"gcd_of({a}, {b})")], [f]), "Euclid's algorithm repeats a, b = b, a % b until b is 0.", "Algorithm: GCD")


def d_digsum(rng, c):
    n = rng.randint(100, hi(c, 999, 90000))
    f = DEF("digit_sum", ["n"], [L("s", 0), WH("n > 0", [OP("s", "+=", "n % 10"), S("n", "n // 10")]), RET("s")])
    return Case(Prog([PR(f"digit_sum({n})")], [f]), "n % 10 is the last digit; n // 10 removes it.", "Algorithm: digit sum")


def d_prime(rng, c):
    n = rng.randint(10, hi(c, 20, 25))
    f = DEF("is_prime", ["n"], [IF("n < 2", [RET("0")]), FOR("i", 2, "n", [IF("n % i == 0", [RET("0")])]), RET("1")])
    body = [L("count", 0), FOR("k", 1, n + 1, [OP("count", "+=", "is_prime(k)")]), PR("count")]
    return Case(Prog(body, [f]), f"It counts how many primes there are from 1 to {n}.", "Algorithm: primes")


def d_fibloop(rng, c):
    n = rng.randint(4, hi(c, 8, 10))
    body = [L("a", 0), L("b", 1), FOR("i", 0, n, [L("t", "a + b"), S("a", "b"), S("b", "t")]), PR("a")]
    return Case(Prog(body), f"After {n} rounds a holds the {n}-th Fibonacci number.", "Algorithm: Fibonacci")


def d_reverse(rng, c):
    n = rng.randint(120, hi(c, 999, 9000))
    f = DEF("reverse_num", ["n"], [L("r", 0), WH("n > 0", [S("r", "r * 10 + n % 10"), S("n", "n // 10")]), RET("r")])
    return Case(Prog([PR(f"reverse_num({n})")], [f]), "Each round moves the last digit of n to the end of r.", "Algorithm: reverse digits")


# ---- stage 10: recursion and real-world -------------------------------------------------------
def r_fact(rng, c):
    n = rng.randint(3, hi(c, 6, 4))
    f = DEF("fact", ["n"], [IF("n <= 1", [RET("1")], [RET("n * fact(n - 1)")])])
    return Case(Prog([PR(f"fact({n})")], [f]), f"fact({n}) = {n} * fact({n - 1}) ... down to fact(1) = 1.", "Recursion: factorial")


def r_fib(rng, c):
    n = rng.randint(4, hi(c, 7, 4))
    f = DEF("fib_n", ["n"], [IF("n < 2", [RET("n")], [RET("fib_n(n - 1) + fib_n(n - 2)")])])
    return Case(Prog([PR(f"fib_n({n})")], [f]), "Each call adds the two previous Fibonacci values.", "Recursion: Fibonacci")


def r_power(rng, c):
    b, e = rng.randint(2, 5), rng.randint(2, hi(c, 5, 4))
    f = DEF("power_of", ["b", "e"], [IF("e == 0", [RET("1")], [RET("b * power_of(b, e - 1)")])])
    return Case(Prog([PR(f"power_of({b}, {e})")], [f]), f"{b} is multiplied by itself {e} times.", "Recursion: power")


def r_sumrec(rng, c):
    n = rng.randint(3, hi(c, 7, 8))
    f = DEF("sum_rec", ["n"], [IF("n == 0", [RET("0")], [RET("n + sum_rec(n - 1)")])])
    return Case(Prog([PR(f"sum_rec({n})")], [f]), f"sum_rec({n}) = {n} + sum_rec({n - 1}) and so on until 0.", "Recursion: sum")


def r_collatz(rng, c):
    n = rng.choice([6, 7, 9, 12, 15, 19, 27][:3 + int(c * 4)])
    body = [L("n", n), L("steps", 0),
            WH("n != 1", [IF("n % 2 == 0", [S("n", "n // 2")], [S("n", "3 * n + 1")]), OP("steps", "+=", 1)]), PR("steps")]
    return Case(Prog(body), "Halve even numbers, otherwise do 3n + 1, and count the steps until 1.", "Collatz steps")


def r_savings(rng, c):
    bal, rate, yrs = rng.choice([1000, 2000, 5000]), rng.choice([5, 10]), rng.randint(2, hi(c, 3, 3))
    body = [L("balance", bal), FOR("year", 0, yrs, [S("balance", f"balance + (balance * {rate}) // 100")]), PR("balance")]
    story = ("A savings program adds yearly interest (whole numbers only). What balance does it print?",
             "ஒரு சேமிப்பு நிரல் ஆண்டு வட்டியைச் சேர்க்கிறது (முழு எண்கள் மட்டும்). அது என்ன இருப்பை அச்சிடும்?",
             "एक बचत प्रोग्राम हर साल ब्याज जोड़ता है (सिर्फ़ पूर्ण संख्याएँ)। यह कौन-सा बैलेंस प्रिंट करेगा?")
    return Case(Prog(body), f"Each year adds {rate}% of the current balance.", "Real-world loop", "scenario", story)


def r_shop(rng, c):
    n, p = rng.randint(2, 9), rng.choice([30, 45, 60, 80, 120])
    lim = rng.choice([200, 300, 400])
    body = [L("bill", f"{n} * {p}"), IF(f"bill > {lim}", [S("bill", "bill - bill // 10")]), PR("bill")]
    story = ("A shop program gives a 10% discount on large bills. What does it print?",
             "ஒரு கடை நிரல் பெரிய பில்லுக்கு 10% தள்ளுபடி தருகிறது. அது என்ன அச்சிடும்?",
             "एक दुकान का प्रोग्राम बड़े बिल पर 10% छूट देता है। यह क्या प्रिंट करेगा?")
    return Case(Prog(body), f"The bill is {n * p}; the discount applies only above {lim}.", "Real-world condition", "scenario", story)


STAGES = [
    [f_print_seq, f_print_math, f_print_mix],
    [v_swap, v_chain, v_update, v_divmod],
    [o_prec, o_compound, o_modmix, o_compare],
    [c_evenodd, c_grade, c_logic, c_nested, c_ticket],
    [l_sum, l_print, l_while, l_nested, l_countif],
    [fn_basic, fn_nested, fn_scope, fn_loop, fn_max],
    [a_index, a_sum, a_max, a_modify, a_count],
    [o_rect, o_counter, o_two, fn_scope, a_max],
    [d_offby, d_wrongvar, d_gcd, d_digsum, d_prime, d_fibloop, d_reverse],
    [r_fact, r_fib, r_power, r_sumrec, r_collatz, r_savings, r_shop],
]
