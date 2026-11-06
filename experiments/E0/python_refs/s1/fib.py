def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


if __name__ == "__main__":
    assert fib(10) == 55 and fib(0) == 0 and fib(1) == 1
