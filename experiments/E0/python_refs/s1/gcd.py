def gcd(a, b):
    return a if b == 0 else gcd(b, a % b)


if __name__ == "__main__":
    assert gcd(48, 18) == 6 and gcd(17, 5) == 1
