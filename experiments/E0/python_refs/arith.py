"""Referencia Python de ex/arith (E0)."""


def square(x):
    return x * x


def sumsq(n):
    acc = 0
    for i in range(1, n + 1):
        acc += square(i)
    return acc


if __name__ == "__main__":
    assert square(7) == 49
    assert sumsq(5) == 55
