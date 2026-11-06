def sumlist(xs):
    acc = 0
    for x in xs:
        acc += x
    return acc


if __name__ == "__main__":
    assert sumlist([1, 2, 3, 4, 5]) == 15 and sumlist([]) == 0
