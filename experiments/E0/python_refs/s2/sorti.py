def insert(x, xs):
    if not xs:
        return [x]
    y, rest = xs[0], xs[1:]
    if x < y:
        return [x] + xs
    return [y] + insert(x, rest)


def sorti(xs):
    if not xs:
        return []
    return insert(xs[0], sorti(xs[1:]))


if __name__ == "__main__":
    assert sorti([3, 1, 2]) == [1, 2, 3] and sorti([]) == [] and sorti([5, 1, 4, 2, 3]) == [1, 2, 3, 4, 5]
