"""SQL questions. Every answer is produced by running the query in SQLite."""
import sqlite3

NAMES = ["Asha", "Ravi", "Meena", "Kiran", "Divya", "Arjun", "Lakshmi", "Suresh", "Priya", "Vijay"]
DEPTS = ["HR", "IT", "Sales"]
CITIES = ["Chennai", "Madurai", "Salem"]

STEM_ONE = ("What does this query return?", "இந்த வினவல் (query) என்ன தரும்?", "यह क्वेरी क्या लौटाएगी?")
STEM_MANY = ("What does this query return? (Rows are shown in order, separated by commas.)",
             "இந்த வினவல் (query) என்ன தரும்? (வரிசைகள் வரிசையாக, காற்புள்ளியால் பிரிக்கப்பட்டுள்ளன.)",
             "यह क्वेरी क्या लौटाएगी? (पंक्तियाँ क्रम से, कॉमा से अलग दिखाई गई हैं।)")
STEM_DEBUG = ("This query looks right but may surprise you. What does it return?",
              "இந்த வினவல் சரியாகத் தெரிகிறது, ஆனால் ஆச்சரியம் தரலாம். இது என்ன தரும்?",
              "यह क्वेरी सही लगती है, पर चौंका सकती है। यह क्या लौटाएगी?")


def _fmt(v):
    return "NULL" if v is None else str(v)


def table_text(name, cols, rows):
    cells = [cols] + [[_fmt(v) for v in r] for r in rows]
    w = [max(len(str(r[i])) for r in cells) for i in range(len(cols))]
    lines = [name] + [" | ".join(str(r[i]).ljust(w[i]) for i in range(len(cols))).rstrip() for r in cells]
    return "\n".join(lines)


def run(tables, query, setup=""):
    con = sqlite3.connect(":memory:")
    for name, (cols, rows) in tables.items():
        types = []
        for i, c in enumerate(cols):
            vals = [r[i] for r in rows if r[i] is not None]
            types.append("INTEGER" if vals and all(isinstance(v, int) for v in vals) else "TEXT")
        con.execute(f"CREATE TABLE {name} ({', '.join(f'{c} {t}' for c, t in zip(cols, types))})")
        con.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(cols))})", rows)
    if setup:
        con.executescript(setup)
    got = con.execute(query).fetchall()
    con.close()
    lines = [" ".join(_fmt(v) for v in r) for r in got]
    return lines or ["(no rows)"]


def case(tables, query, note, topic, setup="", kind="output", show=None):
    lines = run(tables, query, setup)
    shown = "\n\n".join(table_text(n, *tables[n]) for n in (show or tables))
    code = shown + "\n\n" + (setup.strip() + "\n" if setup else "") + query
    return dict(code=code, lines=lines, note=note, topic=topic, kind=kind,
                stem=STEM_DEBUG if kind == "debug" else (STEM_ONE if len(lines) == 1 else STEM_MANY),
                pool=[n for n in NAMES] + DEPTS)


def emp(rng, c, bonus=False, dept_id=False):
    n = rng.randint(4, 5 + int(c * 2))
    names = rng.sample(NAMES, n)
    rows = []
    for i, nm in enumerate(names, 1):
        d = rng.choice(DEPTS)
        sal = rng.choice(range(30, 95, 5))
        row = [i, nm, d, sal, rng.randint(22, 50)]
        if bonus:
            row.append(rng.choice([None, None, 5, 10, 15]))
        rows.append(row)
    cols = ["id", "name", "dept", "salary", "age"] + (["bonus"] if bonus else [])
    return {"employees": (cols, rows)}


def _val(t, i):
    return [r[i] for r in t["employees"][1]]


# ---- stage 1 ---------------------------------------------------------------------------------
def s_count(rng, c):
    return case(emp(rng, c), "SELECT COUNT(*) FROM employees;", "COUNT(*) counts every row.", "COUNT")


def s_maxmin(rng, c):
    f = rng.choice(["MAX", "MIN"])
    return case(emp(rng, c), f"SELECT {f}(salary) FROM employees;", f"{f} returns the {'largest' if f == 'MAX' else 'smallest'} salary.", f)


def s_limit(rng, c):
    k = rng.randint(1, 3)
    return case(emp(rng, c), f"SELECT name FROM employees LIMIT {k};", f"LIMIT {k} keeps only the first {k} row(s).", "LIMIT")


# ---- stage 2 ---------------------------------------------------------------------------------
def s_insert(rng, c):
    t = emp(rng, c)
    new = [len(t["employees"][1]) + 1, rng.choice([n for n in NAMES if n not in _val(t, 1)] or ["Zed"]),
           rng.choice(DEPTS), rng.choice(range(30, 95, 5)), rng.randint(22, 50)]
    d = rng.choice(DEPTS)
    setup = f"INSERT INTO employees VALUES ({new[0]}, '{new[1]}', '{new[2]}', {new[3]}, {new[4]});"
    return case(t, f"SELECT COUNT(*) FROM employees WHERE dept = '{d}';", "The new row is counted if its dept matches.", "INSERT", setup)


def s_update(rng, c):
    t = emp(rng, c)
    k = rng.randint(1, len(t["employees"][1]))
    inc = rng.choice([5, 10, 20])
    return case(t, f"SELECT salary FROM employees WHERE id = {k};", f"The UPDATE adds {inc} to that one salary.", "UPDATE",
                f"UPDATE employees SET salary = salary + {inc} WHERE id = {k};")


def s_delete(rng, c):
    t = emp(rng, c)
    lim = rng.choice([40, 50, 60, 70])
    return case(t, "SELECT COUNT(*) FROM employees;", f"DELETE removes every row with salary below {lim}.", "DELETE",
                f"DELETE FROM employees WHERE salary < {lim};")


# ---- stage 3 ---------------------------------------------------------------------------------
def s_where(rng, c):
    return case(emp(rng, c), f"SELECT name FROM employees WHERE salary > {rng.choice([40, 50, 60, 70])};",
                "Only rows where the condition is true are returned.", "WHERE")


def s_distinct(rng, c):
    return case(emp(rng, c), "SELECT DISTINCT dept FROM employees;", "DISTINCT removes duplicate values.", "DISTINCT")


def s_twocols(rng, c):
    return case(emp(rng, c), f"SELECT name, salary FROM employees WHERE dept = '{rng.choice(DEPTS)}';",
                "Two columns are returned for each matching row.", "SELECT columns")


def s_age(rng, c):
    return case(emp(rng, c), f"SELECT name FROM employees WHERE age < {rng.randint(28, 45)};", "Rows with a smaller age are returned.", "WHERE")


# ---- stage 4 ---------------------------------------------------------------------------------
def s_and(rng, c):
    return case(emp(rng, c), f"SELECT name FROM employees WHERE dept = '{rng.choice(DEPTS)}' AND salary >= {rng.choice([40, 50, 60])};",
                "AND needs both conditions to be true.", "AND")


def s_or(rng, c):
    a, b = rng.sample(DEPTS, 2)
    return case(emp(rng, c), f"SELECT name FROM employees WHERE dept = '{a}' OR dept = '{b}';", "OR needs at least one condition.", "OR")


def s_in(rng, c):
    a, b = rng.sample(DEPTS, 2)
    return case(emp(rng, c), f"SELECT name FROM employees WHERE dept IN ('{a}', '{b}');", "IN matches any value in the list.", "IN")


def s_between(rng, c):
    lo = rng.choice([35, 40, 45, 50]); hi = lo + rng.choice([10, 15, 20])
    return case(emp(rng, c), f"SELECT name FROM employees WHERE salary BETWEEN {lo} AND {hi};", "BETWEEN includes both end values.", "BETWEEN")


def s_like(rng, c):
    t = emp(rng, c)
    ch = rng.choice(_val(t, 1))[0]
    return case(t, f"SELECT name FROM employees WHERE name LIKE '{ch}%';", "LIKE 'X%' matches names that start with X.", "LIKE")


# ---- stage 5 ---------------------------------------------------------------------------------
def s_orderlimit(rng, c):
    k = rng.randint(1, 3)
    return case(emp(rng, c), f"SELECT name FROM employees ORDER BY salary DESC, id LIMIT {k};", "Sort by salary (highest first), then keep the first rows.", "ORDER BY")


def s_groupsum(rng, c):
    return case(emp(rng, c), "SELECT dept, SUM(salary) FROM employees GROUP BY dept ORDER BY dept;", "Each department's salaries are added together.", "GROUP BY")


def s_groupcount(rng, c):
    return case(emp(rng, c), "SELECT dept, COUNT(*) FROM employees GROUP BY dept ORDER BY dept;", "COUNT(*) counts the rows in each group.", "GROUP BY")


def s_orderasc(rng, c):
    return case(emp(rng, c), "SELECT name FROM employees ORDER BY name;", "Names are sorted alphabetically.", "ORDER BY")


def s_sumdept(rng, c):
    t = emp(rng, c)
    d = rng.choice(_val(t, 2))
    return case(t, f"SELECT SUM(salary) FROM employees WHERE dept = '{d}';", "Only that department's salaries are added.", "SUM")


# ---- stage 6 ---------------------------------------------------------------------------------
def _join_tables(rng, c):
    n = rng.randint(4, 5 + int(c * 2))
    names = rng.sample(NAMES, n)
    depts = [(1, "HR", CITIES[0]), (2, "IT", CITIES[1]), (3, "Sales", CITIES[2]), (4, "Legal", CITIES[0])]
    used = rng.sample([1, 2, 3, 4], 3)
    emps = [(i, nm, rng.choice(used)) for i, nm in enumerate(names, 1)]
    return {"employees": (["id", "name", "dept_id"], emps), "departments": (["id", "dname", "city"], depts)}


def s_join(rng, c):
    return case(_join_tables(rng, c), "SELECT e.name, d.dname FROM employees e JOIN departments d ON e.dept_id = d.id ORDER BY e.id;",
                "JOIN pairs each employee with the department row that has the matching id.", "INNER JOIN")


def s_leftcount(rng, c):
    return case(_join_tables(rng, c), "SELECT d.dname, COUNT(e.id) FROM departments d LEFT JOIN employees e ON e.dept_id = d.id GROUP BY d.dname ORDER BY d.dname;",
                "LEFT JOIN keeps departments with no employees; COUNT(e.id) gives 0 for them.", "LEFT JOIN")


def s_joinwhere(rng, c):
    return case(_join_tables(rng, c), f"SELECT e.name FROM employees e JOIN departments d ON e.dept_id = d.id WHERE d.city = '{rng.choice(CITIES)}' ORDER BY e.id;",
                "Join first, then keep only rows whose department city matches.", "JOIN with WHERE")


def s_joincount(rng, c):
    return case(_join_tables(rng, c), f"SELECT COUNT(*) FROM employees e JOIN departments d ON e.dept_id = d.id WHERE d.dname = '{rng.choice(['HR', 'IT', 'Sales'])}';",
                "It counts the employees whose department name matches.", "JOIN and COUNT")


# ---- stage 7 ---------------------------------------------------------------------------------
def s_subavg(rng, c):
    return case(emp(rng, c), "SELECT name FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);", "The inner query computes the average; the outer query compares each salary to it.", "Subquery")


def s_subin(rng, c):
    t = emp(rng, c)
    return case(t, f"SELECT name FROM employees WHERE dept IN (SELECT dept FROM employees WHERE salary >= {rng.choice([60, 70, 75])});",
                "The inner query lists departments that have a high earner; the outer query returns everyone in them.", "Subquery with IN")


def s_view(rng, c):
    lim = rng.choice([45, 55, 65])
    return case(emp(rng, c), "SELECT COUNT(*) FROM high_paid;", f"The view contains only rows with salary >= {lim}.", "VIEW",
                f"CREATE VIEW high_paid AS SELECT * FROM employees WHERE salary >= {lim};")


def s_submax(rng, c):
    return case(emp(rng, c), "SELECT name FROM employees WHERE salary = (SELECT MAX(salary) FROM employees);", "The subquery finds the top salary; the outer query finds who has it.", "Subquery with MAX")


# ---- stage 8 ---------------------------------------------------------------------------------
def s_raise(rng, c):
    t = emp(rng, c)
    d, n = rng.choice(DEPTS), rng.choice([5, 10])
    return case(t, "SELECT SUM(salary) FROM employees;", f"Only {d} salaries get +{n}.", "UPDATE with WHERE",
                f"UPDATE employees SET salary = salary + {n} WHERE dept = '{d}';")


def s_delnames(rng, c):
    t = emp(rng, c)
    d = rng.choice(DEPTS)
    return case(t, "SELECT name FROM employees;", f"Everyone in {d} is deleted first.", "DELETE with WHERE", f"DELETE FROM employees WHERE dept = '{d}';")


def s_case(rng, c):
    lim = rng.choice([50, 60, 70])
    return case(emp(rng, c), f"SELECT name, CASE WHEN salary >= {lim} THEN 'high' ELSE 'low' END FROM employees;",
                f"CASE labels each row 'high' when salary >= {lim}.", "CASE")


def s_archive(rng, c):
    t = emp(rng, c)
    lim = rng.choice([50, 60, 70])
    setup = f"CREATE TABLE archive (id INTEGER, name TEXT);\nINSERT INTO archive SELECT id, name FROM employees WHERE salary >= {lim};"
    return case(t, "SELECT COUNT(*) FROM archive;", "INSERT ... SELECT copies the matching rows.", "INSERT SELECT", setup)


# ---- stage 9 ---------------------------------------------------------------------------------
def s_eqnull(rng, c):
    return case(emp(rng, c, bonus=True), "SELECT COUNT(*) FROM employees WHERE bonus = NULL;", "Comparing with = NULL is never true; use IS NULL.",
                "NULL comparison", kind="debug")


def s_countcol(rng, c):
    t = emp(rng, c, bonus=True)
    f = rng.choice(["COUNT(bonus)", "COUNT(*)", "SUM(bonus)"])
    return case(t, f"SELECT {f} FROM employees;", "COUNT(column) and SUM ignore NULL values; COUNT(*) counts every row.", "NULL in aggregates", kind="debug")


def s_isnull(rng, c):
    return case(emp(rng, c, bonus=True), "SELECT name FROM employees WHERE bonus IS NULL;", "IS NULL finds rows with no bonus.", "IS NULL")


def s_coalesce(rng, c):
    return case(emp(rng, c, bonus=True), "SELECT SUM(salary + COALESCE(bonus, 0)) FROM employees;", "COALESCE replaces a missing bonus with 0.", "COALESCE")


# ---- stage 10 --------------------------------------------------------------------------------
def s_having(rng, c):
    return case(emp(rng, c), f"SELECT dept FROM employees GROUP BY dept HAVING COUNT(*) >= {rng.choice([1, 2])} ORDER BY dept;",
                "HAVING filters groups after they are counted.", "HAVING")


def s_joingroup(rng, c):
    return case(_join_tables(rng, c), "SELECT d.dname, COUNT(*) FROM employees e JOIN departments d ON e.dept_id = d.id GROUP BY d.dname ORDER BY d.dname;",
                "Join, then count the employees in each department.", "JOIN and GROUP BY")


def s_caseagg(rng, c):
    lim = rng.choice([50, 60, 70])
    return case(emp(rng, c), f"SELECT SUM(CASE WHEN salary > {lim} THEN 1 ELSE 0 END) FROM employees;", f"It counts rows with salary above {lim}.", "CASE inside SUM")


def s_topper(rng, c):
    return case(emp(rng, c), "SELECT dept, MAX(salary) FROM employees GROUP BY dept ORDER BY dept;", "MAX is calculated separately inside each department.", "Per-group maximum")


STAGES = [
    [s_count, s_maxmin, s_limit],
    [s_insert, s_update, s_delete],
    [s_where, s_distinct, s_twocols, s_age],
    [s_and, s_or, s_in, s_between, s_like],
    [s_orderlimit, s_groupsum, s_groupcount, s_orderasc, s_sumdept],
    [s_join, s_leftcount, s_joinwhere, s_joincount],
    [s_subavg, s_subin, s_view, s_submax],
    [s_raise, s_delnames, s_case, s_archive],
    [s_eqnull, s_countcol, s_isnull, s_coalesce],
    [s_having, s_joingroup, s_caseagg, s_topper],
]
