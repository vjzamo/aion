"""Sample válido para el gate de CI de AION (patrón 01).

Python válido: el gate lo verifica estructuralmente y le asigna hash
(veredicto `ok: true` → exit 0). Sample determinista incluido en el repo.
"""


def add(a: int, b: int) -> int:
    """Suma dos enteros."""
    return a + b