def axpy(a, x, y):
    return a * x + y


if __name__ == "__main__":
    assert axpy(2, 3, 4) == 10 and axpy(0, 3, 4) == 4
