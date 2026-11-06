def cat3(a, b, c):
    return a + b + c


if __name__ == "__main__":
    assert cat3("a", "b", "c") == "abc" and cat3("", "", "x") == "x"
