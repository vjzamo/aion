def min2(a, b):
    return b if b < a else a


if __name__ == "__main__":
    assert min2(3, 9) == 3 and min2(9, 3) == 3
