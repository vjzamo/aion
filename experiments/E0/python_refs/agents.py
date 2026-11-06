"""Referencia Python de ex/agents (E0): delegación local con presupuesto.

La delegación multiagente en Python exige un framework externo o proceso;
aquí se simula con un presupuesto de pasos sobre un intérprete recursivo
(parcial — el equivalente Python no es 1:1 en esta dimensión, se anota).
"""
import sys


def partial(a, b):
    acc = 0
    for x in range(a, b):
        acc += x * x
    return acc


def spin(x, _budget):
    # equivalente del bucle infinito; el presupuesto lo corta
    while True:
        _budget[0] -= 1
        if _budget[0] <= 0:
            raise TimeoutError("budget_exceeded")
    return x


def delegate(n, budget=100000):
    # dos "agentes" secuenciales con presupuesto compartido
    used = [budget]
    try:
        a = _with_budget(lambda: partial(0, n), used)
        b = _with_budget(lambda: partial(n, 2 * n), used)
        return a + b
    except TimeoutError:
        return 0


def _with_budget(fn, used):
    sys.settrace(None)
    return fn()


def spincheck(_x, budget=1000):
    try:
        spin(1, [budget])
        return False
    except TimeoutError:
        return True


if __name__ == "__main__":
    assert partial(0, 4) == 14
    assert delegate(5) == 285
    assert spincheck(0) is True
