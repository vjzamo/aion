# AION_SEMANTICS

> Estado: **v0.2 — M1/M2 completados 2026-11-06**. Núcleo S implementado en `prototype/aioncore/` (fuente única: `ast.py`); esquema B canónico abajo; formalización en `AION_FORMAL_SEMANTICS.md`.

## 1. Núcleo S (implementado)

- Programa = conjunto inmutable de **definiciones** `(nombre, TFun, cuerpo)` + tipos (ADTs paramétricos) + imports + capacidades + meta. Normalización canónica por ordenación de nombres.
- Tipos: HM + ADTs paramétricos + listas + tuplas (aridad ≥2) + unit. **Aplazados v0.1**: registros por filas, tipos dependientes, SMT, tipos de sesión.
- **Efectos = capacidades** (ADR-001): conjuntos `&{io, net, time, rand, agent, …}`; comprobación estática de igualdad exacta con lo declarado + gate en runtime.
- Contratos: meta-tests por módulo (`@meta {"tests":[…]}`) ejecutados por conformance. Contratos por definición: Fase 7.
- Parámetros posicionales `$n` (compacidad); lambdas con nombres + `$n` propios.
- Errores estáticos estructurados: `{code, path, cause, constraint, repairs[]}` (typesys.CheckError) — anti-alucinación de APIs por diseño (`unbound_var`, `unknown_import_name`, `unknown_type`, `hash_unknown`).

## 2. AION-B — esquema canónico v0.1 (implementado en serial.py)

Perfil CBOR determinista: enteros/longitudes en forma corta, longitudes definidas, claves de mapa ordenadas portecto, **floats siempre f64 (fb)** — desviación declarada de RFC 8949 §4.2.1 para simplificar canonicidad multiplataforma; NaN prohibido.

```
module_b = { "v":1, "lang":L, "mod":M, "ver":V|null,
             "imports": [[mod, ver, [nombres], pin|null]]… (ordenados),
             "caps": [ordenados], "meta": [literales]…,
             "types": [[nombre, [tparams], [[ctor, [tipo_b]…] ordenados]…]]…,
             "defs": [[nombre, def_hash, tipo_b, término_b]…]… }   (ordenadas por nombre)

tipo_b: [0]=i64 [1]=f64 [2]=bool [3]=str [4]=unit [5,TVar]
        [6,t] list · [7,[t…]] tupla · [8,nombre,[args]] ADT · [9,[params],ret,[efectos]] fun
término_b: [0,int] [1,float] [2,str] [3,bool] [4,unit] [5,var] [6,tupla] [7,lista]
        [8,fn,args] [9,λparams,cuerpo] [10,let,init,cuerpo] [11,if,c,t,e]
        [12,match,[[pat,expr]…]] [13,op,l,r] [14,un,e] [15,$n] [16,#hash]
patrón_b: [0,int] [1,float] [2,str] [3,bool] [4,wild] [5,var] [6,ctor,[pats]] [7,tupla]
```

Hashes: `def_hash = SHA-256(CBOR([tipo_b, término_b]))` — **excluye nombre** (ligadura por manifiesto, estilo Unison) y meta. `module_hash = SHA-256(CBOR(module_b))` para pines de importación. Las herramientas **mintean** hashes (ADR-004): `prototype/tools/mint_registry.py` → `registry.json`.

## 3. Equivalencia T↔B

Teorema objetivo (P2): `parse(print(S)) = S` y `decode(encode(S)) = S`. Evidencia actual: E6 fuzzing — **100.000 módulos aleatorios, 0 fallos** (semilla 20261106; PASS; ver `experiments/E6/results.json`). Prueba formal: esbozo, pendiente (honestidad: no declarada demostrada).

## 4. Restricciones v0.1 declaradas (no silenciosas)

Sin registros por filas · sin tipos dependientes/SMT · defs monomórficas con anotación completa obligatoria · HOFs de stdlib exigen callbacks puros · fns no primeras-clases (vía hash sí) · sin tuplas de 1 · floats sin exponente en T · delegación agentiva local (arg tipo [i64], retorno i64).
