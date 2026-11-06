def powi(b, e):
    return 1 if e == 0 else b * powi(b, e - 1)


if __name__ == "__main__":
    assert powi(2, 10) == 1024 and powi(5, 0) == 1
