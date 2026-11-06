def countneg(xs):
    acc = 0
    for x in xs:
        if x < 0:
            acc += 1
    return acc


if __name__ == "__main__":
    assert countneg([-1, 2, -3]) == 2 and countneg([1, 2]) == 0
