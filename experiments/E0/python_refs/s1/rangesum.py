def rangesum(a, b):
    acc = 0
    for x in range(a, b):
        acc += x
    return acc


if __name__ == "__main__":
    assert rangesum(1, 5) == 10 and rangesum(5, 5) == 0
