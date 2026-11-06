def rom(n):
    if n >= 1000:
        return "M" + rom(n - 1000)
    if n >= 900:
        return "CM" + rom(n - 900)
    if n >= 500:
        return "D" + rom(n - 500)
    if n >= 400:
        return "CD" + rom(n - 400)
    if n >= 100:
        return "C" + rom(n - 100)
    if n >= 90:
        return "XC" + rom(n - 90)
    if n >= 50:
        return "L" + rom(n - 50)
    if n >= 40:
        return "XL" + rom(n - 40)
    if n >= 10:
        return "X" + rom(n - 10)
    if n >= 9:
        return "IX" + rom(n - 9)
    if n >= 5:
        return "V" + rom(n - 5)
    if n >= 4:
        return "IV" + rom(n - 4)
    if n >= 1:
        return "I" + rom(n - 1)
    return ""


if __name__ == "__main__":
    assert rom(2026) == "MMXXVI" and rom(944) == "CMXLIV" and rom(4) == "IV" and rom(0) == ""
