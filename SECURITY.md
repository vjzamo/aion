# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `master` (v0.4 core congelado + capa AION ZERO vigente) | ✅ |
| tags históricos (`aion-v0.4.0-exp`) | snapshots de experimento, no producción |

AION es un proyecto de investigación/infraestructura en fase de validación
(TRL≈4 tras auditoría independiente). **No está diseñado para decisiones
financieras en producción ni trading en vivo** — esa limitación es de
diseño, no una omisión: los gates de la campaña E1–E5 midieron fiabilidad
real y el reposicionamiento vigente está en `docs/AION_DECISIONS.md`
(ADR-015).

## Reporting a Vulnerability

- **No abras un issue público** para vulnerabilidades sin resolver.
- Usa GitHub's private vulnerability reporting (pestaña Security del repo)
  o contacta a los mantenedores por los canales del proyecto.
- Incluye: versión/commit, pasos para reproducir, impacto esperado.
- Me comprometo a respuesta inicial en 72 h; los defectos de integridad
  (datos, hashes, semántica) tienen prioridad máxima — el historial del
  proyecto demuestra corrección de defectos reales con divulgación
  completa (changelog `docs/AION_CHANGELOG.md`).

## Alcance de confianza

- El núcleo v0.4 está **congelado** (tag `aion-v0.4.0-exp`): los hallazgos
  de seguridad se documentan, pero el núcleo no se modifica (disciplina de
  reproducibilidad de la campaña medida).
- La capa operativa `aionzero/` y el shim OpenAI-compatible son **locales
  por diseño** (127.0.0.1, sin auth de transporte): no los expongas a red
  pública sin un reverse proxy con autenticación.
  El shim rechaza peticiones con cabecera `Origin` o, en bind de loopback, con
  `Host` ajeno (protección frente a navegadores y DNS rebinding) — modelo de
  amenazas completo en `docs/AION_THREAT_MODEL.md`, §8.
- Los snapshots (`aionzero-snapshot/v1`) se re-verifican completos al
  restaurar (anti-manipulación por re-parseo + verificación cruzada +
  re-typecheck); no llevan firma criptográfica (declarado en changelog
  XIII) — no los uses como único mecanismo de confianza en entornos
  hostiles.