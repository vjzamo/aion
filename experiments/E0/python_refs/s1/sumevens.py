def sumevens(xs):
    acc = 0
    for x in xs:
        if x % 2 == 0:
            acc += x
    return acc


if __name__ == "__main__":
    assert sumevens([1, 2, 3, 4, 5, 6]) == 12 and sumevens([1, 3]) == 0
