def revl(xs):
    acc = []
    for x in xs:
        acc = [x] + acc
    return acc


if __name__ == "__main__":
    assert revl([1, 2, 3]) == [3, 2, 1] and revl([]) == []
