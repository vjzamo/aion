def absi(x):
    return -x if x < 0 else x


if __name__ == "__main__":
    assert absi(-7) == 7 and absi(7) == 7
