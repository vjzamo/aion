# AION_RESEARCH — Investigación activa (FASE 5)

## §14 del mandato — protocolo de operaciones semánticas sin programa completo

**Pregunta**: ¿pueden dos agentes SIN memoria compartida, SIN proveedor común y
SIN contexto original intercambiar exclusivamente modificaciones, restricciones,
intenciones, pruebas y referencias — nunca programas completos — manteniendo
corrección verificable?

### Estado de la investigación (honesto)

Lo que YA existe en el prototipo y cubre parte del protocolo:
- **Referencias verificables**: definiciones direccionadas por hash (SHA-256 sobre
  B canónico) — `prototype/aioncore/serial.py`. El receptor valida el hash sin
  contactar a nadie.
- **Deltas firmables** (D v0.2): add/replace/deprecate por hash + edits de
  subárbol reconstruidos y verificados contra el hash destino — `delta.py`.
  Conmutabilidad demostrada mecánicamente (Lean, P3).
- **Contratos como tests**: los meta-tests viajan con el módulo; el receptor
  verifica localmente sin pedir contexto.

Lo que FALTA para el protocolo completo (huecos declarados):
1. **Resolución de referencias sin registro central**: hoy un pin de hash solo
   VERIFICA (el receptor ya tiene el contenido o lo recibe). Falta el mecanismo
   de RECUPERACIÓN (fetch by hash) sin infraestructura propietaria → diseño
   propuesto: red federada de almacenes content-addressed (estilo IPFS/CAS)
   con la especificación pública como contrato. No implementado.
2. **Intenciones/restricciones como operaciones de primera clase**: hoy son
   meta-tests y contratos por módulo; falta el tipo `intent` independiente que
   un agente pueda emitir sin saber el programa destino. Diseño en
   `AION_MULTIAGENT.md` (propuesta, no implementado).
3. **Transformaciones como operaciones**: las 6 ops de E3 cubren el caso
   concreto; falta el vocabulario general (añadir/refinar/sustituir/abstraer).
4. **Pruebas portadas**: Lean cubre P1/P3 del lenguaje; falta el formato de
   prueba adjunta por definición (PCC) — experimental, sin fecha.

### Riesgos identificados
- **Coste de recuperación**: una referencia por hash NO ahorra si el receptor
  debe recuperar y procesar el documento completo en cada operación (§9 del
  mandato). Métrica honesta: coste = recuperación + verificación + aplicación.
  El harness E5 contabiliza las tres por modo (dry-run disponible).
- **Dependencia de tooling**: los modelos no calculan hashes (ADR-004); el
  protocolo exige herramientas en el bucle.

## AION Compact 2 (candidato post-resultados)

Bloqueado por regla: se diseña DESPUÉS de E1–E5 (no a ciegas). Los puntos de
ineficiencia a investigar ya están instrumentalizados: cabecera (62%→34%),
anotaciones (−9% medido con ADR-012), imports implícitos, serialización.
