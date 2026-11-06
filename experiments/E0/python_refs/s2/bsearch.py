def bgo(xs, t, lo, hi):
    if lo > hi:
        return -1
    mid = (lo + hi) // 2
    v = xs[mid]
    if v == t:
        return mid
    if v < t:
        return bgo(xs, t, mid + 1, hi)
    return bgo(xs, t, lo, mid - 1)


def bsearch(xs, t):
    return bgo(xs, t, 0, len(xs) - 1)


if __name__ == "__main__":
    assert bsearch([1, 3, 5, 7, 9], 5) == 2 and bsearch([1, 3, 5], 4) == -1 and bsearch([], 1) == -1
