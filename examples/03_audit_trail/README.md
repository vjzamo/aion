# 03 — Audit trail: veredictos como datos deterministas

**Un comando** (desde la raíz del repo, 0 llamadas API):

```bash
python3 examples/03_audit_trail/audit.py                     # escanea artifacts/ incluidos
python3 examples/03_audit_trail/audit.py --out trail.jsonl   # además escribe el trail
```

Un registro JSONL por artefacto, ordenado por nombre de fichero, **sin
timestamp de reloj** → salida byte-idéntica entre ejecuciones (comprobable:
`audit.py --out a.jsonl && audit.py --out b.jsonl && cmp a.jsonl b.jsonl`).

El audit **no gatea** (eso es el patrón 01): registra veredictos como datos
para análisis posterior. `exit 0` = trail generado; los artefactos rechazados
se registran como rechazo estructurado, no como error del audit.

## Divulgación

Artefactos incluidos y deterministas: Python válido · AION válido · AION
inválido (hábito Z5 real → `aion-syntax`) · prosa (hash honesto, sin semántica
fingida). Directorio heterogéneo real: `--dir` apunta a cualquier directorio
(p. ej. `--dir prototype/examples/`).