"""Tests for the call graph and change detection."""
import ast

from impact import build_graph, changed_functions, find_functions, module_level


def project(**files):
    return {name.replace("__", "."): ast.parse(code) for name, code in files.items()}


def edges(trees):
    functions = find_functions(trees, methods=True)
    return set(build_graph(trees, {**functions, **module_level(trees)}).edges)


def test_relative_import():
    trees = project(shop__rules="def rate(): pass",
                    shop__cart="from .rules import rate\ndef total(): rate()")
    assert ("shop.rules.rate", "shop.cart.total") in edges(trees)


def test_self_method_call():
    trees = project(m="class Cart:\n def a(self): pass\n def b(self): self.a()")
    assert ("m.Cart.a", "m.Cart.b") in edges(trees)


def test_module_level_call():
    trees = project(m="def f(): pass\nX = f()")
    assert ("m.f", "m.<module>") in edges(trees)


def test_comments_are_not_a_change():
    old = find_functions(project(m="def f():\n    return 1"))
    new = find_functions(project(m="def f():\n    # note\n    return 1"))
    assert changed_functions(old, new) == {}


def test_changed_added_deleted():
    old = find_functions(project(m="def a(): return 1\ndef b(): pass"))
    new = find_functions(project(m="def a(): return 2\ndef c(): pass"))
    assert changed_functions(old, new) == {"m.a": "CHANGED", "m.b": "DELETED", "m.c": "ADDED"}
