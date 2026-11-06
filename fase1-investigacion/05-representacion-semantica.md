# FASE 1 · Entregable 5 — Propuesta de representación semántica (AION/S, T, B, D)

> Estado: propuesta de diseño v0.1. Nada de esto es normativo hasta Fase 3 (formalización). Los ejemplos de T son **ilustrativos**, la gramática real se fija en Fase 2.

## 1. AION/S — el núcleo semántico

Un **programa AION** es un conjunto inmutable de **definiciones**; cada definición es:

```
Definición := ( id_semántico, versión, esquema, cuerpo, metadatos )
esquema    := tipo_entrada → tipo_salida & conjunto_efectos & contratos
cuerpo     := AST como grafo dirigido acíclico (con compartición explícita de subexpresiones)
```

- **Grafo, no árbol**: la compartición de subexpresiones es explícita en S, y por tanto deduplicable en T y B sin heurísticas (vs. P1).
- **Tipos**: Hindley–Milner con inferencia + tipos algebraicos (variantes), registros por filas (extensibles), tipos refinados por predicados (verificados; SMT opcional fuera del MVP).
- **Efectos = capacidades** (ADR-001): el esquema declara el conjunto de efectos; el runtime los trata como permisos.
- **Contratos**: precondiciones/postcondiciones/invariantes + tests referenciados; forman parte del esquema y viajan con la definición.
- **Determinismo por defecto** (ADR-007): sin efectos, una definición es una función pura total en su dominio (excepciones modeladas en el tipo, no lanzadas implícitamente).

## 2. AION/T — modo textual compacto (única canónica de texto)

Reglas de diseño (cada una con justificación medible en 06/09):

1. **LL(1)-amigable y bracket-tipado**: cada estructura abre/cierra con delimitadores distintos (`fn…end`, `match…end`, `let…in` abreviados) → apto para decodificación restringida y recuperación ante errores [A: XGrammar/llguidance].
2. **Keywords de 1–2 caracteres + sigilos estructurales**; cero azúcar humana.
3. **Identificadores semánticos compactos y estables** (`std/arith@2/add`) + **pins de hash opcionales** para exactitud (`std/arith@2/add#9f3a…`).
4. **Manifiesto de cabecera obligatorio**: versión del lenguaje, imports con hashes, capacidades requeridas, perfil de verbosidad.
5. **Deduplicación local**: subexpresiones repetidas se ligan una vez (`%1`) y se referencian.
6. **Sin comentarios ni formato obligatorios**; existe un perfil de presentación legible (reserializa a la misma S) para revisión humana o de modelos verbosos.
7. **El manifiesto y las firmas son obligatorios; los cuerpos no se retransmiten** si ya son conocidos por hash (importancia para D).

Borrador ilustrativo (NO normativo):

```
#aion1
@mod demo.stats
@use std/arith@2 (add, mul, sum)
@cap {}

fn sq : (u64) -> u64 & {}
  = mul($1, $1)

fn ss : (u64) -> u64 & {}
  = sum(map(range(1, $1), sq))
```

## 3. AION/B — modo binario canónico

- CBOR determinista (RFC 8949): codificación única por valor → hash estable [E].
- Estructura: manifiesto → tabla de definiciones (con referencias por hash) → cuerpos como grafo compartido (índices en lugar de duplicación).
- **Equivalencia T↔B exacta** es un teorema de la especificación (Fase 3) y una prueba de conformidad obligatoria para toda implementación (Fase 8). La suite de conformance incluirá fuzzing de round-trip (09, E4).
- Los modelos **nunca** leen o escriben B; solo herramientas.

## 4. Doble identidad y el problema del "minting" (ADR-004)

- **Nombre semántico** (estable, versionado) para ergonomía y para registros/descubrimiento.
- **Hash de contenido** (SHA-256 sobre B canónico) para identidad exacta, deduplicación global, deltas y auditoría.
- **Los LLM no pueden calcular hashes** → el protocolo exige que las **herramientas** (parser/validador/registro) minteen y adjunten hashes; el modelo solo emite nombres; el tooling resuelve y pincha. Si un modelo emite un nombre inexistente → error estructurado inmediato (anti-alucinación de APIs, mejora directa sobre Python donde la alucinación falla en runtime).
- Dentro de un documento, referencias cortas `#h8` (primeros 8 hex) resueltas por la tabla local del manifiesto.

## 5. AION/D — protocolo de deltas

Operaciones iniciales (MVP): `addDef(def)`, `replaceDef(hashA→hashB)`, `deprecateDef(hash)`, `setContract(hash, contrato)`, `bundle(mapa_hashes)`.
- Un delta es **un valor tipado, firmable y verificable**: el receptor valida tipos/efectos/contratos *localmente* sin pedir contexto.
- Coste objetivo: proporcional al cambio, no al programa (H3 en 06).
- Los deltas son composibles y conmutables cuando tocan definiciones disjuntas (propiiedad a demostrar en Fase 3).

## 6. AION/X — errores y resultados como valores (resumen; detalle en docs/AION_SECURITY.md)

```
Error := { código, ruta_semántica(hash+nodo), causa, restricción_incumplida?, reparaciones[] }
```

El emisor de un error no retransmite código; la ruta semántica resuelve contra el hash conocido por el receptor. Cualquier texto adjunto es opcional.

## 7. Clasificación honesta de novedades

| Elemento | Clase |
|---|---|
| Grafo semántico canónico con tipos/efectos | [A] (MLIR/Unison/efectos conocidos) |
| Dualidad texto/binario con equivalencia especificada | [A] (precedentes: BINAST, WASM texto/binario) — la **equivalencia como teorema + conformance obligatoria** [I] |
| Direccionamiento por contenido de definiciones | [A] (Unison) |
| Minting de hashes por herramientas, nunca por modelos | [I] |
| Deduplicación local explícita en T (`%n`) | [I] |
| Deltas firmables con verificación local y conmutatividad | [I] |
| Errores como valores con ruta semántica + reparaciones | [I] |
| Dial de redundancia con perfiles de presentación equivalentes | [I] |
