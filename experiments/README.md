# experiments/

Vacío por diseño hasta FASE 4/5 (prompt §13, §19).

Aquí vivirán, por experimento (E0…E7):
- `E*/` — dataset, script ejecutable, `results.json` crudo, log con semillas/fechas/versiones.
- Regla: ningún resultado se cita en `docs/AION_BENCHMARKS.md` sin su carpeta aquí referenciada.
- Los scripts se ejecutan desde FUERA de este directorio (`python -I experiments/E1/run.py`), nunca desde dentro (higiene de imports).
