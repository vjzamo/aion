def clamp(lo, x, hi):
    if x < lo:
        x = lo
    if hi < x:
        x = hi
    return x


if __name__ == "__main__":
    assert clamp(0, 15, 10) == 10 and clamp(0, -5, 10) == 0 and clamp(0, 5, 10) == 5
