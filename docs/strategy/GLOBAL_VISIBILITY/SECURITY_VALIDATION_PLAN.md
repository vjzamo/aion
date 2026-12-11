# Fase VII — Plan de validación de seguridad y confianza

**Estado: plan, no ejecución.** Este documento prepara la validación; no
activa ninguna función de seguridad por sí mismo. La regla del promotor es
explícita: *no activar funciones de seguridad automáticamente si pueden producir
falsos positivos o alterar comportamientos*.

## 1. Lo que ya está verificado (no hay que rehacerlo)

| Superficie | Verificación | Evidencia |
|---|---|---|
| Shim HTTP: `Origin` de navegador | 403 `forbidden_origin` | medido con `curl` contra el binario real (XLIII, hallazgo 6) |
| Shim HTTP: `Host` ajeno | 403 `forbidden_host` | ídem |
| Shim HTTP: `Content-Length` > 32 MiB | 413 antes de leer | ídem |
| Shim HTTP: cliente normal | 200 | ídem |
| Shim: timeout 60 s | configurado | código + tests |
| Intake: anidación extrema | rechazo estructurado `input-too-complex` | 4 tests (XLIII, hallazgo 1) |
| Intake: veredicto de anidación independiente del intérprete | umbral pre-registrado `MAX_NESTING_DEPTH` (misma respuesta en 3.12/3.13/3.14) | tests + medición CI 2026-12-11 (XLV, `cdea8ff`) |
| Intake: documento fenced rechazado | omite la clave `hash` (nunca identidad fabricada; C1) | test de regresión + corpus 571 + Rust alineado (XLV) |
| Intake: determinismo entre procesos | semillas fijas 0/7/13/99, comparación exacta | mutación 5/5 (XLIII, hallazgo 5) |
| Puerto Rust: fail-closed | `Unsupported`, nunca hash sin verificar | corpus 571 (XLIII, hallazgo 4) |
| Build reproducible | dos builds → mismo sha256 | job `wheel` de CI |
| Secretos en el repo | 0 patrones en 2312 ficheros seguidos | `check_claims.py` C10 |

## 2. Pendiente: el shim no tiene pen-test ni navegadores reales

Es la brecha más honesta del proyecto y está declarada en el README y en el
threat model. Plan para cerrarla:

### 2.1 Navegadores reales (Chrome DevTools MCP disponible)

Objetivo: comprobar que un navegador **no** consigue que el shim acepte una
petición que un cliente legítimo sí aceptaría, y que la protección de `Origin`
no depende de una cabecera que el navegador pueda omitir.

Casos mínimos:

1. Página en `http://localhost:PUERTO` → `fetch` al shim → debe responder.
2. Página en un origen ajeno (`https://ejemplo.invalid`) → `fetch` al shim →
   debe dar 403.
3. Petición con `Origin: null` (iframes sandbox, `file://`) → debe dar 403.
4. Comprobar en la consola del navegador qué cabeceras envía realmente
   `fetch` cross-origin con `mode: no-cors` (no se puede leer la respuesta,
   pero la petición sí sale).
5. Verificar que el tope de 32 MiB se aplica antes de leer el cuerpo.

Herramienta: `mcp__plugin_chrome-devtools-mcp_chrome-devtools__*` (navegar,
evaluar script, leer consola y red).

### 2.2 Pen-test del shim

Superficie: único componente que escucha en un puerto. Casos:

- DNS rebinding (el hallazgo que motivó la protección de `Host`).
- Peticiones con `Host` mutable mid-resolución.
- Concurrencia: N conexiones simultáneas, agotamiento de descriptores.
- Cuerpos malformados, `Transfer-Encoding: chunked`, `Expect: 100-continue`.
- Comportamiento al Bind en interfaces no loopback (el aviso ya existe).

## 3. Versiones de Python: medir, no afirmar — HECHO (2026-12-11)

AN4 añadió la matriz 3.12 / 3.13 / 3.14 al job `python` de CI. **Medido
2026-12-11 (run 48745199154, commit `cdea8ff`)**: núcleo congelado
144 passed + 2 skipped y aionzero 178 passed + 1 skipped **en las tres
versiones**, con los pasos de suite en `success` verificado **a nivel de paso**
(el `success` del job no prueba nada por sí solo con `continue-on-error`: el
run previo 48743080796 dio `success` global con un test fallido anotado).
Registrado con fecha en el RESULTADO de XLV.

La primera medición destapó una divergencia real: con CPython 3.14.10 el
veredicto de anidación patológica dependía de qué error elevaba `json.loads`.
Corregida con umbral pre-registrado (`MAX_NESTING_DEPTH`, `cdea8ff`) — ver el
incidente divulgado en el RESULTADO de XLV.

Regla cumplida: la documentación afirma compatibilidad solo hasta lo medido
aquí (3.12, 3.13 y 3.14 en Linux). Sin probar: Windows, macOS y otros
intérpretes.

## 4. Detección de secretos

Situación medida: `secret scanning` y `push protection` activados;
**patrones no-provider sin activar**. La API de GitHub acepta la petición
(HTTP 200) pero **no tiene efecto**: es un paso manual de la interfaz.

Plan: el promotor debe activarlos en Settings → Code security and analysis.
No es automatizable desde aquí y no debe intentarse por API.

Riesgo residual: los patrones no-provider cubren proveedores que GitHub no
conoce; el proyecto usa `nodeclub.ai`, que no es un proveedor conocido.

## 5. Threat model

Ya existe: `docs/AION_THREAT_MODEL.md` (10/10 ítems OWASP + shim en §8).
Acción pendiente: añadir la evidencia de la sección 2 cuando se obtenga, y
fechar cada afirmación.

## 6. Divulgación de vulnerabilidades

Ya existe: `SECURITY.md` + *private vulnerability reporting* activado el
2026-12-10. Coherencia verificada en XLIII.

## 7. Orden sugerido

1. ~~Medir 3.13/3.14 en CI~~ **hecho 2026-12-11** (run 48745199154; verde en las tres versiones).
2. Navegadores reales con Chrome DevTools MCP (cierra la brecha más visible).
3. Pen-test del shim (más costoso; requiere ventana de tiempo).
4. Secretos no-provider (paso manual del promotor).

## 8. Lo que NO se hará

- No se activará ninguna función de seguridad automáticamente.
- No se ejecutará `snyk-agent-scan scan` (envía datos a un servicio externo).
- No se abrirá ningún issue público en repos de terceros.