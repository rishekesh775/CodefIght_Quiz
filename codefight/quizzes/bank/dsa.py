"""Data-structure and algorithm questions. Code shown is Python and is executed to get the answer."""
import contextlib
import io

STEM_PRINT = ("What does this code print?", "இந்தக் குறியீடு என்ன அச்சிடும்?", "यह कोड क्या प्रिंट करेगा?")
STEM_PRINTS = ("What does this code print? (Printed lines are shown in order, separated by commas.)",
               "இந்தக் குறியீடு என்ன அச்சிடும்? (அச்சிடப்படும் வரிகள் வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
               "यह कोड क्या प्रिंट करेगा? (प्रिंट होने वाली पंक्तियाँ क्रम से, कॉमा से अलग दिखाई गई हैं।)")
STEM_BIGO = ("What is the time complexity of this code?", "இந்தக் குறியீட்டின் நேரச் சிக்கலளவு (time complexity) என்ன?",
             "इस कोड की टाइम कॉम्प्लेक्सिटी क्या है?")
BIGO = ["O(1)", "O(log n)", "O(n)", "O(n^2)"]
WORDS = ["python", "coding", "quiz", "stack", "queue", "graph", "binary", "search", "recursion", "algorithm", "level", "fight"]


def _run(code):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, "<dsa>", "exec"), {"__name__": "dsa"})
    return buf.getvalue().strip().splitlines()


def ex(code, note, topic, kind="output", stem=None):
    lines = _run(code)
    return dict(code=code.strip("\n") + "\n", lines=lines, note=note, topic=topic, kind=kind,
                stem=stem or (STEM_PRINT if len(lines) == 1 else STEM_PRINTS), pool=None)


def _arr(rng, k=5, hi=40):
    return rng.sample(range(1, hi), k)


# ---- stage 1: complexity ---------------------------------------------------------------------
def bigo(rng, c):
    var = rng.choice(["n", "size", "count"])
    body = rng.choice(["total += i", "print(i)", "x = i * 2"])
    kinds = {
        "O(n)": f"for i in range({var}):\n    {body}",
        "O(n^2)": f"for i in range({var}):\n    for j in range({var}):\n        {body.replace('i', 'j') if 'i' in body else body}",
        "O(log n)": f"while {var} > 1:\n    {var} = {var} // 2",
        "O(1)": f"first = items[0]\nlast = items[-1]\nsum_two = first + last",
    }
    more = {
        "O(n)": f"for i in range({var}):\n    {body}\nfor j in range({var}):\n    {body}",
        "O(n^2)": f"for i in range({var}):\n    for j in range(i):\n        {body}",
        "O(log n)": f"i = 1\nwhile i < {var}:\n    i = i * 2",
        "O(1)": "result = (a + b) * 2",
    }
    ans = rng.choice(BIGO)
    code = (more if rng.random() < .5 else kinds)[ans]
    opts = [{"text": {"en": o, "ta": "", "hi": ""}, "correct": o == ans} for o in BIGO]
    rng.shuffle(opts)
    return dict(code=code + "\n", lines=[ans], note=f"The work grows like {ans} as the input size grows.", topic="Big-O",
                kind="concept", stem=STEM_BIGO, options=opts)


def count_ops(rng, c):
    a, b = rng.randint(2, 4 + int(c * 4)), rng.randint(2, 5)
    inner = rng.choice([f"count += 1", f"count += i + j"])
    code = f"count = 0\nfor i in range({a}):\n    for j in range({b}):\n        {inner}\nprint(count)"
    return ex(code, "Count the inner loop runs: outer rounds times inner rounds.", "Counting operations")


# ---- stage 2: arrays and strings ---------------------------------------------------------------
def arr_slice(rng, c):
    v = _arr(rng, 6)
    i = rng.randint(0, 2)
    j = rng.randint(i + 2, 6)
    return ex(f"a = {v}\nprint(a[{i}:{j}])", "A slice includes the start index but not the end index.", "Slicing")


def str_rev(rng, c):
    w = rng.choice(WORDS)
    form = rng.choice(["[::-1]", f"[{rng.randint(0, 2)}:{rng.randint(3, 5)}]", f".upper()"])
    return ex(f's = "{w}"\nprint(s{form})', "Strings can be sliced or transformed like lists of characters.", "Strings")


def str_count(rng, c):
    w = rng.choice(WORDS)
    ch = rng.choice(sorted(set(w)))
    return ex(f's = "{w}"\nprint(s.count("{ch}"))\nprint(len(s))', f'It counts how often "{ch}" appears, then the length.', "Counting characters")


def arr_ops(rng, c):
    v = _arr(rng, 4)
    x, y = rng.randint(41, 60), rng.randint(61, 80)
    return ex(f"a = {v}\na.append({x})\na.insert(0, {y})\nprint(len(a))\nprint(a[-1])", "append adds at the end; insert(0, x) adds at the front.", "List operations")


def arr_sumslice(rng, c):
    v = _arr(rng, 6, 20)
    k = rng.randint(2, 4)
    return ex(f"a = {v}\nprint(sum(a[:{k}]))\nprint(max(a))", f"a[:{k}] is the first {k} items.", "Slicing and sum")


# ---- stage 3: searching ------------------------------------------------------------------------
def lin_search(rng, c):
    v = _arr(rng, 6)
    t = rng.choice(v)
    code = f"a = {v}\ntarget = {t}\nsteps = 0\nfor i in range(len(a)):\n    steps += 1\n    if a[i] == target:\n        break\nprint(i)\nprint(steps)"
    return ex(code, "Linear search stops at the first match; steps counts the comparisons.", "Linear search")


def bin_search(rng, c):
    v = sorted(_arr(rng, rng.choice([7, 8, 9, 10]), 60))
    t = rng.choice(v)
    code = (f"a = {v}\ntarget = {t}\nlow, high = 0, len(a) - 1\nsteps = 0\nwhile low <= high:\n    mid = (low + high) // 2\n    steps += 1\n"
            "    if a[mid] == target:\n        break\n    elif a[mid] < target:\n        low = mid + 1\n    else:\n        high = mid - 1\nprint(mid)\nprint(steps)")
    return ex(code, "Binary search checks the middle element and discards half of the range each time.", "Binary search")


def bin_missing(rng, c):
    v = sorted(_arr(rng, 7, 40))
    t = rng.choice([x for x in range(1, 45) if x not in v])
    code = f"a = {v}\ntarget = {t}\nlow, high = 0, len(a) - 1\nfound = False\nwhile low <= high:\n    mid = (low + high) // 2\n    if a[mid] == target:\n        found = True\n        break\n    elif a[mid] < target:\n        low = mid + 1\n    else:\n        high = mid - 1\nprint(found)"
    return ex(code, "If the loop ends without a match the target is not in the list.", "Binary search result")


# ---- stage 4: sorting ----------------------------------------------------------------------------
def bubble_pass(rng, c):
    v = _arr(rng, 5)
    code = f"a = {v}\nfor i in range(len(a) - 1):\n    if a[i] > a[i + 1]:\n        a[i], a[i + 1] = a[i + 1], a[i]\nprint(a)"
    return ex(code, "One bubble-sort pass pushes the largest value to the end.", "Bubble sort")


def bubble_swaps(rng, c):
    v = _arr(rng, 5)
    code = f"a = {v}\nswaps = 0\nfor p in range(len(a)):\n    for i in range(len(a) - 1 - p):\n        if a[i] > a[i + 1]:\n            a[i], a[i + 1] = a[i + 1], a[i]\n            swaps += 1\nprint(swaps)\nprint(a)"
    return ex(code, "Every out-of-order neighbour pair that is swapped adds 1 to swaps.", "Bubble sort swaps")


def sel_sort(rng, c):
    v = _arr(rng, 5)
    k = rng.randint(1, 2)
    code = (f"a = {v}\nfor i in range({k}):\n    m = i\n    for j in range(i + 1, len(a)):\n        if a[j] < a[m]:\n            m = j\n"
            "    a[i], a[m] = a[m], a[i]\nprint(a)")
    return ex(code, f"After {k} selection-sort step(s) the smallest values are at the front.", "Selection sort")


def sort_key(rng, c):
    ws = rng.sample(WORDS, 4)
    form = rng.choice(["sorted(w)", "sorted(w, key=len)", "sorted(w, reverse=True)"])
    return ex(f"w = {ws}\nprint({form})", "sorted returns a new list; key and reverse change the order.", "Python sorted")


# ---- stage 5: stacks and queues -------------------------------------------------------------------
def stack_ops(rng, c):
    a, b, d = rng.sample(range(1, 30), 3)
    code = f"stack = []\nstack.append({a})\nstack.append({b})\nprint(stack.pop())\nstack.append({d})\nprint(stack)"
    return ex(code, "A stack is last-in, first-out: pop removes the most recent item.", "Stack")


def queue_ops(rng, c):
    a, b, d = rng.sample(range(1, 30), 3)
    code = f"from collections import deque\nq = deque()\nq.append({a})\nq.append({b})\nq.append({d})\nprint(q.popleft())\nprint(len(q))"
    return ex(code, "A queue is first-in, first-out: popleft removes the oldest item.", "Queue")


def stack_rev(rng, c):
    w = rng.choice(WORDS)
    code = f's = "{w}"\nstack = []\nfor ch in s:\n    stack.append(ch)\nout = ""\nwhile stack:\n    out += stack.pop()\nprint(out)'
    return ex(code, "Pushing letters and popping them reverses the order.", "Stack reversal")


def paren(rng, c):
    s = rng.choice(["(())", "(()", "())(", "()()", "((()))", "(()))"])
    code = (f's = "{s}"\nstack = []\nok = True\nfor ch in s:\n    if ch == "(":\n        stack.append(ch)\n    elif stack:\n        stack.pop()\n    else:\n        ok = False\nprint(ok and not stack)')
    return ex(code, "Brackets are balanced only if every ( is matched and nothing is left over.", "Stack: brackets")


# ---- stage 6: linked lists --------------------------------------------------------------------------
NODE = "class Node:\n    def __init__(self, v):\n        self.v = v\n        self.next = None\n\n"


def ll_head(rng, c):
    v = rng.sample(range(1, 20), 3)
    code = NODE + f"head = None\nfor x in {v}:\n    node = Node(x)\n    node.next = head\n    head = node\ncur = head\nwhile cur:\n    print(cur.v)\n    cur = cur.next"
    return ex(code, "Each new node is placed in front of the old head, so the order is reversed.", "Insert at head")


def ll_tail(rng, c):
    v = rng.sample(range(1, 20), 3)
    code = NODE + f"head = None\ntail = None\nfor x in {v}:\n    node = Node(x)\n    if head is None:\n        head = node\n    else:\n        tail.next = node\n    tail = node\ncur = head\nwhile cur:\n    print(cur.v)\n    cur = cur.next"
    return ex(code, "Each new node is attached after the tail, so the order is kept.", "Insert at tail")


def ll_delete(rng, c):
    v = rng.sample(range(1, 20), 4)
    code = NODE + f"head = None\nfor x in {list(reversed(v))}:\n    node = Node(x)\n    node.next = head\n    head = node\nhead = head.next\ncur = head\nwhile cur:\n    print(cur.v)\n    cur = cur.next"
    return ex(code, "Moving head to head.next removes the first node.", "Delete first node")


def ll_count(rng, c):
    v = rng.sample(range(1, 20), rng.randint(3, 5))
    code = NODE + f"head = None\nfor x in {v}:\n    node = Node(x)\n    node.next = head\n    head = node\ncount = 0\ntotal = 0\ncur = head\nwhile cur:\n    count += 1\n    total += cur.v\n    cur = cur.next\nprint(count)\nprint(total)"
    return ex(code, "The loop visits every node once, counting and adding.", "Traversal")


# ---- stage 7: trees (helper computed) ---------------------------------------------------------------
class _T:
    def __init__(self, v):
        self.v, self.l, self.r = v, None, None


def _insert(root, v):
    if root is None:
        return _T(v)
    if v < root.v:
        root.l = _insert(root.l, v)
    else:
        root.r = _insert(root.r, v)
    return root


def _ino(t): return _ino(t.l) + [t.v] + _ino(t.r) if t else []
def _pre(t): return [t.v] + _pre(t.l) + _pre(t.r) if t else []
def _post(t): return _post(t.l) + _post(t.r) + [t.v] if t else []
def _h(t): return 1 + max(_h(t.l), _h(t.r)) if t else 0
def _leaves(t): return 0 if not t else (1 if not t.l and not t.r else _leaves(t.l) + _leaves(t.r))


TREE_STEMS = {
    "in": ("What is the in-order traversal (left, node, right) of the tree? (Values are shown in order, separated by commas.)",
           "மரத்தின் in-order பயணம் (இடது, முனை, வலது) என்ன? (மதிப்புகள் வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
           "ट्री का इन-ऑर्डर ट्रैवर्सल (बायाँ, नोड, दायाँ) क्या है? (मान क्रम से, कॉमा से अलग दिखाए गए हैं।)"),
    "pre": ("What is the pre-order traversal (node, left, right) of the tree? (Values are shown in order, separated by commas.)",
            "மரத்தின் pre-order பயணம் (முனை, இடது, வலது) என்ன? (மதிப்புகள் வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
            "ट्री का प्री-ऑर्डर ट्रैवर्सल (नोड, बायाँ, दायाँ) क्या है? (मान क्रम से, कॉमा से अलग दिखाए गए हैं।)"),
    "post": ("What is the post-order traversal (left, right, node) of the tree? (Values are shown in order, separated by commas.)",
             "மரத்தின் post-order பயணம் (இடது, வலது, முனை) என்ன? (மதிப்புகள் வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
             "ट्री का पोस्ट-ऑर्डर ट्रैवर्सल (बायाँ, दायाँ, नोड) क्या है? (मान क्रम से, कॉमा से अलग दिखाए गए हैं।)"),
    "height": ("What is the height of the tree (number of levels, counting the root as level 1)?",
               "மரத்தின் உயரம் என்ன (வேரை நிலை 1 எனக் கொண்டு நிலைகளின் எண்ணிக்கை)?",
               "ट्री की ऊँचाई क्या है (रूट को लेवल 1 मानकर लेवल की संख्या)?"),
    "leaves": ("How many leaf nodes (nodes with no children) does the tree have?",
               "மரத்தில் எத்தனை இலை முனைகள் (குழந்தைகள் இல்லாத முனைகள்) உள்ளன?",
               "ट्री में कितने लीफ नोड (बिना चाइल्ड वाले नोड) हैं?"),
}


def tree_q(rng, c):
    vals = rng.sample(range(1, 30), rng.randint(5, 6 + int(c * 2)))
    root = None
    for v in vals:
        root = _insert(root, v)
    ask = rng.choice(list(TREE_STEMS))
    fn = {"in": _ino, "pre": _pre, "post": _post, "height": _h, "leaves": _leaves}[ask]
    res = fn(root)
    lines = [str(x) for x in res] if isinstance(res, list) else [str(res)]
    code = f"# Insert these values, in this order, into an empty binary search tree\n# (smaller goes left, larger or equal goes right):\n{vals}"
    note = {"in": "In-order on a binary search tree gives the values in sorted order.", "pre": "Pre-order visits the node before its subtrees.",
            "post": "Post-order visits both subtrees before the node.", "height": "Count the longest path from the root down, in levels.",
            "leaves": "A leaf has neither a left nor a right child."}[ask]
    return dict(code=code + "\n", lines=lines, note=note, topic="Binary search tree", kind="output", stem=TREE_STEMS[ask], pool=None)


# ---- stage 8: graphs (helper computed) ------------------------------------------------------------------
def _graph(rng, n):
    nodes = "ABCDEFG"[:n]
    edges = set()
    for i in range(1, n):
        edges.add((nodes[rng.randrange(i)], nodes[i]))
    for _ in range(rng.randint(0, 2)):
        a, b = rng.sample(nodes, 2)
        edges.add(tuple(sorted((a, b))))
    adj = {x: [] for x in nodes}
    for a, b in sorted(edges):
        adj[a].append(b)
        adj[b].append(a)
    return {k: sorted(v) for k, v in adj.items()}, len(edges)


def _bfs(adj, s):
    seen, q, out = {s}, [s], []
    while q:
        x = q.pop(0)
        out.append(x)
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                q.append(y)
    return out


def _dfs(adj, s, seen=None):
    seen = seen if seen is not None else set()
    seen.add(s)
    out = [s]
    for y in adj[s]:
        if y not in seen:
            out += _dfs(adj, y, seen)
    return out


GRAPH_STEMS = {
    "bfs": ("In what order does breadth-first search (BFS) visit the nodes starting from A? (Neighbours are visited alphabetically. Shown in order, separated by commas.)",
            "A-இலிருந்து தொடங்கி breadth-first search (BFS) முனைகளை எந்த வரிசையில் பார்வையிடும்? (அண்டை முனைகள் அகரவரிசையில். வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
            "A से शुरू करके ब्रेड्थ-फ़र्स्ट सर्च (BFS) नोड को किस क्रम में देखेगा? (पड़ोसी वर्णानुक्रम में। क्रम से, कॉमा से अलग दिखाए गए हैं।)"),
    "dfs": ("In what order does depth-first search (DFS) visit the nodes starting from A? (Neighbours are visited alphabetically. Shown in order, separated by commas.)",
            "A-இலிருந்து தொடங்கி depth-first search (DFS) முனைகளை எந்த வரிசையில் பார்வையிடும்? (அண்டை முனைகள் அகரவரிசையில். வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
            "A से शुरू करके डेप्थ-फ़र्स्ट सर्च (DFS) नोड को किस क्रम में देखेगा? (पड़ोसी वर्णानुक्रम में। क्रम से, कॉमा से अलग दिखाए गए हैं।)"),
    "edges": ("How many edges does this undirected graph have?", "இந்த திசையற்ற வரைபடத்தில் எத்தனை விளிம்புகள் (edges) உள்ளன?",
              "इस अनिर्देशित ग्राफ़ में कितने एज हैं?"),
    "degree": ("How many neighbours does node A have?", "A முனைக்கு எத்தனை அண்டை முனைகள் உள்ளன?", "नोड A के कितने पड़ोसी हैं?"),
}


def graph_q(rng, c):
    adj, ne = _graph(rng, rng.randint(5, 6 + int(c)))
    ask = rng.choice(list(GRAPH_STEMS))
    if ask == "bfs":
        lines = _bfs(adj, "A"); note = "BFS visits all neighbours of a node before going deeper."
    elif ask == "dfs":
        lines = _dfs(adj, "A"); note = "DFS follows one path as deep as it can before backtracking."
    elif ask == "edges":
        lines = [str(ne)]; note = "Each connection is counted once."
    else:
        lines = [str(len(adj["A"]))]; note = "Count the entries in A's neighbour list."
    code = "graph = {\n" + "\n".join(f"    '{k}': {v}," for k, v in adj.items()) + "\n}"
    return dict(code=code + "\n", lines=lines, note=note, topic="Graph", kind="output", stem=GRAPH_STEMS[ask], pool=None)


# ---- stage 9: recursion and dynamic programming ---------------------------------------------------------
def rec_fib(rng, c):
    n = rng.randint(5, 9 + int(c * 3))
    code = f"def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n\nprint(fib({n}))"
    return ex(code, "Each value is the sum of the previous two.", "Recursion")


def dp_stairs(rng, c):
    n = rng.randint(4, 8 + int(c * 4))
    code = f"n = {n}\nways = [1, 1]\nfor i in range(2, n + 1):\n    ways.append(ways[i - 1] + ways[i - 2])\nprint(ways[n])"
    return ex(code, "Ways to reach step i = ways to reach i-1 plus ways to reach i-2.", "Dynamic programming")


def dp_coins(rng, c):
    coins = sorted(rng.choice([[1, 3, 4], [1, 5, 6], [1, 2, 5], [2, 3]]))
    amt = rng.randint(6, 11)
    code = (f"coins = {coins}\namount = {amt}\nbest = [0] + [99] * amount\nfor a in range(1, amount + 1):\n    for k in coins:\n        if k <= a and best[a - k] + 1 < best[a]:\n            best[a] = best[a - k] + 1\nprint(best[amount])")
    return ex(code, "best[a] stores the fewest coins needed to make amount a.", "Coin change")


def rec_sumlist(rng, c):
    v = _arr(rng, rng.randint(3, 5), 15)
    code = f"def total(a):\n    if not a:\n        return 0\n    return a[0] + total(a[1:])\n\nprint(total({v}))"
    return ex(code, "The function adds the first item to the total of the rest.", "Recursion on lists")


def rec_trace(rng, c):
    n = rng.randint(3, 5)
    code = f"def show(n):\n    if n == 0:\n        return\n    print(n)\n    show(n - 1)\n    print(n)\n\nshow({n})"
    return ex(code, "Prints before the recursive call count down; prints after it count back up.", "Recursion order")


def dp_grid(rng, c):
    r, k = rng.randint(2, 4), rng.randint(2, 4 + int(c * 2))
    code = f"rows, cols = {r}, {k}\ngrid = [[1] * cols for _ in range(rows)]\nfor i in range(1, rows):\n    for j in range(1, cols):\n        grid[i][j] = grid[i - 1][j] + grid[i][j - 1]\nprint(grid[rows - 1][cols - 1])"
    return ex(code, "Each cell adds the paths from the cell above and the cell to the left.", "Grid paths")


# ---- stage 10: interview style ----------------------------------------------------------------------------
def i_twosum(rng, c):
    v = _arr(rng, 6, 25)
    i, j = sorted(rng.sample(range(6), 2))
    t = v[i] + v[j]
    code = f"nums = {v}\ntarget = {t}\nseen = {{}}\nfor i, x in enumerate(nums):\n    if target - x in seen:\n        print(seen[target - x], i)\n        break\n    seen[x] = i"
    return ex(code, "A dictionary remembers earlier values so each partner is found in one pass.", "Two-sum")


def i_anagram(rng, c):
    w = rng.choice(WORDS)
    other = rng.choice([w[::-1], "".join(sorted(w)), w[:-1] + "z"])
    code = f'a = "{w}"\nb = "{other}"\nprint(sorted(a) == sorted(b))'
    return ex(code, "Two words are anagrams if their sorted letters are equal.", "Anagram check")


def i_kadane(rng, c):
    v = [rng.randint(-5, 9) for _ in range(rng.randint(6, 8))]
    code = f"nums = {v}\nbest = cur = nums[0]\nfor x in nums[1:]:\n    cur = max(x, cur + x)\n    best = max(best, cur)\nprint(best)"
    return ex(code, "cur is the best sum ending at this element; best is the overall maximum.", "Maximum subarray")


def i_dedupe(rng, c):
    v = [rng.randint(1, 6) for _ in range(rng.randint(6, 9))]
    code = f"nums = {v}\nseen = set()\nout = []\nfor x in nums:\n    if x not in seen:\n        seen.add(x)\n        out.append(x)\nprint(out)\nprint(len(out))"
    return ex(code, "Only the first occurrence of each value is kept, in the original order.", "Remove duplicates")


def i_rotate(rng, c):
    v = _arr(rng, 6, 30)
    k = rng.randint(1, 4)
    code = f"nums = {v}\nk = {k}\nprint(nums[k:] + nums[:k])"
    return ex(code, f"The first {k} items move to the end.", "Rotate a list")


def i_freq(rng, c):
    w = rng.choice(WORDS)
    code = f's = "{w}"\ncounts = {{}}\nfor ch in s:\n    counts[ch] = counts.get(ch, 0) + 1\nprint(max(counts.values()))\nprint(len(counts))'
    return ex(code, "counts stores how many times each letter appears; the second line is the number of distinct letters.", "Frequency count")


STAGES = [
    [bigo, count_ops],
    [arr_slice, str_rev, str_count, arr_ops, arr_sumslice],
    [lin_search, bin_search, bin_missing],
    [bubble_pass, bubble_swaps, sel_sort, sort_key],
    [stack_ops, queue_ops, stack_rev, paren],
    [ll_head, ll_tail, ll_delete, ll_count],
    [tree_q],
    [graph_q],
    [rec_fib, dp_stairs, dp_coins, rec_sumlist, rec_trace, dp_grid],
    [i_twosum, i_anagram, i_kadane, i_dedupe, i_rotate, i_freq],
]
