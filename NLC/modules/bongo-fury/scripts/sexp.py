"""Minimal KiCad S-expression reader; preserves strings vs symbols."""
import json
import re

class Atom(str):
    pass

def parse(text):
    stack, roots = [], []
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text):
        if token == '(':
            node = []
            (stack[-1] if stack else roots).append(node)
            stack.append(node)
        elif token == ')':
            stack.pop()
        else:
            stack[-1].append(json.loads(token) if token.startswith('"') else Atom(token))
    assert not stack and len(roots) == 1
    return roots[0]

def dump(node):
    if isinstance(node, list):
        return '(' + ' '.join(map(dump, node)) + ')'
    return str(node) if isinstance(node, Atom) else json.dumps(node, ensure_ascii=False)

def children(node, name):
    return [x for x in node if isinstance(x, list) and x and x[0] == name]

def child(node, name):
    return next(iter(children(node, name)), None)
