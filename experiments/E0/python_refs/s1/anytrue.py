def anytrue(xs):
    acc = False
    for x in xs:
        acc = acc or x
    return acc


if __name__ == "__main__":
    assert anytrue([False, False]) is False and anytrue([False, True]) is True
