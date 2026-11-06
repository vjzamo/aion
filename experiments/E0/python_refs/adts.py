"""Referencia Python de ex/adts (E0)."""
from dataclasses import dataclass


@dataclass
class Circle:
    r: float


@dataclass
class Rect:
    w: float
    h: float


Shape = Circle | Rect


def area(s: Shape) -> float:
    match s:
        case Circle(r):
            return r * r
        case Rect(w, h):
            return w * h


def total(a: Shape, b: Shape) -> float:
    return area(a) + area(b)


if __name__ == "__main__":
    assert area(Circle(3.0)) == 9.0
    assert total(Circle(3.0), Rect(2.0, 5.0)) == 19.0
