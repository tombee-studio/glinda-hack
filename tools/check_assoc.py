#!/usr/bin/env python3
"""dist/dorothy は二項演算子を右から結合する（a * b / c = a * (b / c)、a - b - c = a - (b - c)）。
括弧なしで同じ優先順位の演算子が並び、結果が変わりうる箇所を列挙する。

使い方: python3 tools/check_assoc.py src   （make check）
"""
import re, sys, glob
ADD = {"+", "-"}; MUL = {"*", "/", "%"}
def check(expr_tokens):
    # expr_tokens: list of tokens at one paren depth
    issues = []
    ops = [t for t in expr_tokens if t in ADD | MUL]
    # split by lower precedence (+,-) to find mul chains
    def chains(tokens, cls, lower):
        cur = []; out = []
        for t in tokens:
            if t in lower: out.append(cur); cur = []
            elif t in cls: cur.append(t)
        out.append(cur); return out
    # additive chain at this level
    seps = {",", "=", "<", ">", "==", "!=", "<=", ">=", "&&", "||", "?"}
    for add_ops in chains(expr_tokens, ADD, seps):
        if len(add_ops) >= 2 and "-" in add_ops[:-1]:
            issues.append("add:" + "".join(add_ops))
    for ch in chains(expr_tokens, MUL, ADD | seps):
        if len(ch) >= 2 and any(o in "/%" for o in ch[:-1]) or (len(ch) >= 2 and ch[0] == "*" and any(o in "/%" for o in ch[1:])) or (len(ch)>=2 and any(o in "/%" for o in ch[1:])):
            if not all(o == "*" for o in ch):
                issues.append("mul:" + "".join(ch))
    return issues
tok_re = re.compile(r'"(?:\\.|[^"])*"|==|!=|<=|>=|->|[A-Za-z_][\w.]*(?:\([^()]*\))?|\d+\.?\d*|[()+\-*/%,=<>;{}\[\]]')
for f in sorted(glob.glob(sys.argv[1] + "/*.dorothy")):
    if f.endswith("font_data.dorothy"): continue
    for ln, line in enumerate(open(f, encoding="utf-8"), 1):
        code = line.split("//")[0]
        toks = [t for t in tok_re.findall(code) if not t.startswith('"')]
        # walk paren levels
        stack = [[]]
        found = []
        for t in toks:
            if t in "([":
                stack.append([])
            elif t in ")]":
                if len(stack) > 1:
                    found += check(stack.pop()); stack[-1].append("X")
            else:
                stack[-1].append(t)
        for s in stack: found += check(s)
        # unary minus heuristic: ignore "0 - 1" style
        found = [x for x in found]
        if found:
            print(f"{f.split('/')[-1]}:{ln}: {found}  | {line.strip()}")
