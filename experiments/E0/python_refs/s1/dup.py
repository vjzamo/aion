def dup(s, n):
    acc = ""
    for _ in range(0, n):
        acc += s
    return acc


if __name__ == "__main__":
    assert dup("ab", 3) == "ababab" and dup("x", 0) == ""
