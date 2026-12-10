# Parity Python/Rust — aionzero vs aionzero-rs

**Estado**: Fase 1 consolidación (diciembre 2026)  
**Última actualización**: 2026-12-10

## Resumen ejecutivo

AION INTEROP tiene dos implementaciones paralelas:
- **Python** (`aionzero/`): implementación de referencia, completa
- **Rust** (`aionzero-rs/`): puerto nativo para casos de uso de alto rendimiento

Ambas implementaciones comparten el mismo contrato (`aion-intake/v1`) y deben producir resultados idénticos para las clases soportadas nativamente.

## Clases de artefactos y soporte

| Clase | Python | Rust | Notas |
|-------|--------|------|-------|
| **prose** | ✅ completo | ✅ completo | Hash cross-impl verificado (AK2) |
| **json** | ✅ completo | ✅ completo | Canon JSON + hash nativo (AL2) |
| **ops-json** | ✅ completo | ✅ completo | Sobre ops validado + canon JSON (AL3) |
| **python** | ✅ completo | ⚠️ clasificación only | Requiere `ast.parse` + `ast.unparse` (core Python) |
| **aion** | ✅ completo | ⚠️ clasificación only | Requiere núcleo CONGELADO (`prototype-rs`) |
| **fenced** | ✅ completo | ✅ completo | Canonicalización por bloque |

## Funciones implementadas

### Python (`aionzero/intake.py`)

```python
# Completas
verify(text) -> dict           # Clasificación + veredicto + hash
canonicalize(text) -> dict     # Canonicalización determinista
extract_fenced(text) -> list   # Extracción de bloques fenced

# Internas
_domain(cls, payload) -> str   # Hash con separación de dominio
_canon_json(obj) -> bytes      # JSON canónico
_guard_size(text)              # Guarda de tamaño (8M chars)
_guard_utf8(text)              # Guarda UTF-8
_verify_python(src) -> dict    # Verificación clase python
_verify_aion(src) -> dict      # Verificación clase aion
_verify_ops_json(obj) -> dict  # Verificación clase ops-json
_verify_prose(text) -> dict    # Verificación clase prose
_classify_raw(text) -> dict    # Clasificación sin guardas
```

### Rust (`aionzero-rs/src/intake.rs`)

```rust
// Completas
verify(text: &str) -> Verdict                    // Clasificación + veredicto + hash
canonicalize(text: &str) -> Result<Canonical>   // Canonicalización (json/prose/fenced)
extract_fenced(text: &str) -> Vec<(String, String)>  // Extracción de bloques fenced

// Internas
domain(cls: &str, payload: &[u8]) -> String     // Hash con separación de dominio
guard_size(text: &str) -> Option<Verdict>       // Guarda de tamaño (8M chars)
classify_raw(text: &str) -> Verdict             // Clasificación sin guardas
verify_prose(text: &str) -> Verdict             // Verificación clase prose

// Requiere core (OUT divulgado slices 2-3)
// verify_python(src: &str) -> Verdict          // Requiere ast.parse + ast.unparse
// verify_aion(src: &str) -> Verdict            // Requiere núcleo CONGELADO
// verify_ops_json(obj: &Value) -> Verdict      // Implementado inline en classify_raw
```

## Diferencias conocidas y justificadas

### 1. Clases `python` y `aion`

**Python**: Implementación completa con `ast.parse` y núcleo CONGELADO.

**Rust**: Clasificación only (detecta la clase pero no puede verificar/canonicalizar).

**Justificación**: 
- `python`: requiere `ast.parse` + `ast.unparse` de Python (no hay equivalente nativo en Rust sin dependencias externas)
- `aion`: requiere el núcleo CONGELADO (`prototype-rs`) para typecheck + module_hash

**Solución**: Usar la implementación Python para estas clases, o esperar a que `prototype-rs` exponga una API estable.

### 2. Función `canonicalize()`

**Python**: Maneja todas las clases (python, json, ops-json, aion, prose, fenced).

**Rust**: Maneja json, ops-json, prose, fenced. Para python/aion retorna error estructurado.

**Justificación**: Misma razón que arriba — python/aion requieren core.

**Solución**: El error incluye código `python-ast-required` o `aion-core-required` con mensaje claro y reparación sugerida.

### 3. Guarda UTF-8

**Python**: Tiene `_guard_utf8()` que valida UTF-8 estricto.

**Rust**: No tiene guarda explícita (Rust ya garantiza UTF-8 válido en `&str`).

**Justificación**: Rust previene UTF-8 inválido a nivel de tipo — no necesita guarda runtime.

**Solución**: Ninguna — es una ventaja de Rust, no una limitación.

## Verificación cross-impl

### Goldens diferenciales

Ambas implementaciones se verifican contra los mismos goldens:

```bash
# Generar goldens desde Python
python3 tools/gen_intake_goldens.py > aionzero-rs/tests/goldens_intake.json

# Verificar Rust contra goldens
cd aionzero-rs && cargo test --test differential
```

### Tests de paridad

Los siguientes tests verifican paridad Python/Rust:

- **AK2** (XLI): identidad prose cross-impl
- **AL2** (XLII): hash JSON cross-impl
- **AL3** (XLII): hash ops-json cross-impl
- **AL6** (Fase 1.3): canonicalize cross-impl (json, prose, fenced)

### Métricas actuales

```
Python (aionzero):     162 tests (161 passed + 1 skipped)
Rust (aionzero-rs):     39 tests (35 lib + 4 differential)
Total:                 201 tests, 100% passing
```

## Roadmap de paridad

### Completado (Fase 1)
- ✅ SHA-256 nativo (FIPS 180-4)
- ✅ Clasificación + guardas + rechazos
- ✅ Hash prose cross-impl
- ✅ Hash JSON cross-impl (canon_json)
- ✅ Hash ops-json cross-impl
- ✅ Canonicalize (json, prose, fenced)

### Futuro (Fase 2+)
- ⏳ Hash python nativo (requiere parser Python en Rust o binding a `ast`)
- ⏳ Hash aion nativo (requiere `prototype-rs` con API estable)
- ⏳ Ops validation completa (actualmente solo clasificación)

## Cómo contribuir

1. **Nueva clase**: implementar en Python primero, luego puerto Rust con goldens
2. **Bug fix**: arreglar en Python, luego replicar en Rust con test diferencial
3. **Nueva función**: agregar a ambas implementaciones simultáneamente con tests

## Referencias

- [ADR-016](../docs/AION_DECISIONS.md#adr-016): Ingestión canónica y verificación
- [ADR-017](../docs/AION_DECISIONS.md#adr-017): Identidad criptográfica cross-impl
- [Changelog XV](../docs/AION_CHANGELOG.md#xv): Puerto Rust slice 1
- [Changelog XLI](../docs/AION_CHANGELOG.md#xli): Puerto Rust slice 2 (SHA-256 + intake)
- [Changelog XLII](../docs/AION_CHANGELOG.md#xlII): Puerto Rust slice 3 (canon_json)