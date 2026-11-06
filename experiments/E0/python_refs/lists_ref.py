"""Referencia Python de ex/collections (E0)."""


def square(x):
    return x * x


def squares(xs):
    return [square(x) for x in xs]


def evens(xs):
    return [x for x in xs if x % 2 == 0]


def total(xs):
    acc = 0
    for x in xs:
        acc += x
    return acc


def upto(n):
    return list(range(0, n))


if __name__ == "__main__":
    assert squares([1, 2, 3]) == [1, 4, 9]
    assert evens([1, 2, 3, 4]) == [2, 4]
    assert total([1, 2, 3]) == 6
    assert upto(3) == [0, 1, 2]
