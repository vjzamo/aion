def counttrue(xs):
    acc = 0
    for x in xs:
        if x:
            acc += 1
    return acc


if __name__ == "__main__":
    assert counttrue([True, False, True, True]) == 3 and counttrue([False]) == 0
