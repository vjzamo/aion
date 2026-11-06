"""AION-B: perfil canónico CBOR (RFC 8949 determinista, subconjunto).

Reglas canónicas de AION v0.1:
- enteros/longitudes en forma más corta (definite lengths)
- claves de mapa ordenadas portecto-lexicográficamente por su codificación
- floats SIEMPRE a 64 bits (fb) — desviación consciente de la recomendación
  de forma más corta de RFC 8949 §4.2.1, elegida para simplificar la
  canonicidad entre plataformas (declarada en docs/AION_SEMANTICS.md)
- NaN prohibido (raise); ±inf permitido
"""
import struct


def _head(major: int, val: int) -> bytes:
    if val < 24:
        return bytes([(major << 5) | val])
    if val < 0x100:
        return bytes([(major << 5) | 24, val])
    if val < 0x10000:
        return bytes([(major << 5) | 25]) + val.to_bytes(2, "big")
    if val < 0x1_0000_0000:
        return bytes([(major << 5) | 26]) + val.to_bytes(4, "big")
    return bytes([(major << 5) | 27]) + val.to_bytes(8, "big")


def encode(o) -> bytes:
    if o is True:
        return b"\xf5"
    if o is False:
        return b"\xf4"
    if o is None:
        return b"\xf6"
    if isinstance(o, int):
        return _head(0, o) if o >= 0 else _head(1, -o - 1)
    if isinstance(o, float):
        if o != o:  # NaN
            raise ValueError("NaN prohibido en AION-B canónico")
        return b"\xfb" + struct.pack(">d", o)
    if isinstance(o, bytes):
        return _head(2, len(o)) + o
    if isinstance(o, str):
        b = o.encode("utf-8")
        return _head(3, len(b)) + b
    if isinstance(o, list):
        return _head(4, len(o)) + b"".join(encode(x) for x in o)
    if isinstance(o, dict):
        items = sorted((encode(k), encode(v)) for k, v in o.items())
        return _head(5, len(items)) + b"".join(k + v for k, v in items)
    raise TypeError(f"tipo no serializable: {type(o)}")


class _Dec:
    __slots__ = ("b", "i")

    def __init__(self, b: bytes):
        self.b = b
        self.i = 0

    def _take(self, n: int) -> bytes:
        if self.i + n > len(self.b):
            raise ValueError("CBOR truncado")
        out = self.b[self.i : self.i + n]
        self.i += n
        return out

    def _head(self):
        ib = self._take(1)[0]
        major, info = ib >> 5, ib & 0x1F
        if major == 7 and info >= 25:
            return major, info  # 25/26/27 = f16/f32/f64: los bytes van a continuación
        if info < 24:
            return major, info
        n = {24: 1, 25: 2, 26: 4, 27: 8}[info]
        return major, int.from_bytes(self._take(n), "big")

    def value(self):
        major, val = self._head()
        if major == 0:
            return val
        if major == 1:
            return -val - 1
        if major == 2:
            return self._take(val)
        if major == 3:
            return self._take(val).decode("utf-8")
        if major == 4:
            return [self.value() for _ in range(val)]
        if major == 5:
            return {self.value(): self.value() for _ in range(val)}
        if major == 7:
            simple = {20: False, 21: True, 22: None}
            if val in simple:
                return simple[val]
            if val == 26:
                return struct.unpack(">f", self._take(4))[0]
            if val == 27:
                return struct.unpack(">d", self._take(8))[0]
            raise ValueError(f"simple/primitivo no soportado en AION-B: {val}")
        raise ValueError(f"major no soportado: {major}")


def decode(b: bytes):
    d = _Dec(b)
    v = d.value()
    if d.i != len(b):
        raise ValueError("CBOR con bytes sobrantes")
    return v
