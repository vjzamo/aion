def max2(a, b):
    return b if a < b else a


if __name__ == "__main__":
    assert max2(3, 9) == 9 and max2(9, 3) == 9
