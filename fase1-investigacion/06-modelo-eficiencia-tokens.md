# FASE 1 · Entregable 6 — Modelo matemático de eficiencia de tokens

> Propósito: definir **qué se optimiza exactamente** antes de medir nada. Todo lo que sigue es un **modelo a validar** (no un resultado demostrado). Los umbrales numéricos se fijarán tras la línea base (regla del prompt §21: no imponer porcentajes artificialmente).

## 1. Definiciones básicas

- $\tau$ : tokenizador de un modelo; $|\cdot|_\tau$ : número de tokens de $\tau$ sobre una cadena.
- $\mathcal{T} = \{\tau_1..\tau_k\}$ : conjunto de referencia de tokenizadores (≥5: o200k, cl100k, Llama-3, Qwen, DeepSeek, Gemma) — independencia de fabricante (prompt §4).
- $S(P)$ : semántica canónica del programa $P$; $\mathrm{T}(P)$, $\mathrm{B}(P)$ : sus serializaciones textual/binaria.
- **ATU (AION Token Unit)**: media de $|\cdot|_{\tau}$ sobre $\mathcal{T}$, reportada **junto a** el peor caso ($\max_\tau$) y la tabla completa. Nunca se cita un solo tokenizador.

## 2. La cantidad objetivo: coste de ciclo de vida con fiabilidad

Para una tarea de software $Q$ con programa resultado $P$, flota de modelos $M$ y flujo de trabajo $W$ (secuencia de operaciones entre agentes):

$$
C(Q; W, M) \;=\; \sum_{op \in W} \sum_{m \in M} p(m)\cdot \Big[ \underbrace{c_m(op)\cdot \mathbb{E}[n_{op}]}_{\text{tokens} \times \text{intentos}} + \underbrace{\lambda_m(op)}_{\text{latencia}} + \underbrace{\$m(op)}_{\text{coste}} \Big]
$$

con:
- $c_m(op) = |\mathrm{entrada}(op)|_{\tau_m} + |\mathrm{salida}(op)|_{\tau_m}$ — tokens reales de entrada+salida (no caracteres).
- $\mathbb{E}[n_{op}] \ge 1$: intentos esperados hasta éxito (fiabilidad). Si $r$ = prob. de éxito de primera pasada con reparación local barata, $\mathbb{E}[n] \approx 1/r$; con reparaciones caras el término crece con $c$ del reenvío — por eso **el error es multiplicador, no aditivo**.
- $op \in \{\text{generar}, \text{entender}, \text{verificar}, \text{modificar}, \text{depurar}, \text{transmitir}, \text{mantener}\}$.

**Tesis central medible**: los lenguajes humanos optimizan $c$ a costa de $r$ (fiabilidad) y de $\mathbb{E}[n]$ en relevos; AION optimiza el producto total, no $c$.

## 3. Descomposición por mecanismo (qué compres cada mecanismo y cuándo)

| Mecanismo | Efecto sobre C | Válido si… | Hipótesis |
|---|---|---|---|
| Gramática minimal T | ↓ c(gen) | sin ↑(1−r) | H1 |
| Decodificación restringida | ↑ r | soporte del motor | H2 |
| Direccionamiento por contenido | ↓ c(transmitir, mantener) ~ O(referencia) en vez de O(definición) | deduplicación real en la flota | H3a |
| Deltas D | ↓ c(modificar) ~ O(cambio) | cambios localizados (típico) | H3b |
| Contratos/errores tipados | ↓ E[n] en depurar/verificar | menos reenvío de contexto | H4 |
| Dedup local `%n` | ↓ c gen | repetición real en el programa | H3c |
| Perfiles de presentación | ↓ c(entender) según modelo | semántica idéntica verificada | H6 |

## 4. Cota inferior informacional y ratio de redundancia

- $I_0(P) := |\mathrm{B}(P)|$ bytes (proxy de información irreducible; no es Kolmogorov, es cota práctica).
- Redundancia: $\rho_\tau(P) = \dfrac{|\mathrm{T}(P)|_\tau - \alpha \cdot I_0(P)}{\alpha \cdot I_0(P)}$, con $\alpha$ = bytes→tokens del paquete de tokens más denso observado en $\mathcal{T}$.
- Uso: comparar $\rho$ de AION-T vs Python/TS/JSON **sobre la misma $S(P)$** para separar "compactitud" de "ganancia por relevos". Regla del prompt §4: **nunca** reportar caracteres como tokens; siempre bytes, caracteres y tokens por tokenizador.

## 5. Hipótesis falsables (para 09; umbrales tras línea base)

- **H1 (compacidad)**: $|\mathrm{T}(P)|_{ATU} < |\mathrm{Python}(P)|_{ATU}$ en los suites S1–S3, manteniendo $r$ no inferior.
- **H2 (fiabilidad)**: con decodificación restringida, $r_{AION} \ge r_{Python}$ (tasa de error sintáctico≈0; error semántico medido por tests).
- **H3 (relevos)**: en pipelines multiagente multi-módulo, $C_{AION} < C_{Python+JSON}$ dominado por los mecanismos de direccionamiento y deltas (esperamos el efecto dominante aquí, no en H1).
- **H4 (depuración)**: coste del ciclo error→reparación menor con errores estructurados que con stack traces.
- **H5 (latente [X])**: un puente latente↔canónico con round-trip sin pérdida *medida*; si no se demuestra, se cierra la pista.
- **H6 (perfiles)**: la variación de perfil no cambia $S$ (verificación automática) y sí $c$ por modelo.

## 6. Anti-patrones prohibidos por este modelo

1. Reportar compactitud sin fiabilidad ($c$ sin $r$).
2. Comparar lenguajes sobre tareas distintas o sin semántica equivalente verificada.
3. Optimizar para un tokenizador (por eso ATU + peor caso).
4. Contar "tokens ahorrados" de un único paso ignorando reintentos y relevos.
5. Confundir deduplicación teórica con real: solo cuentan dedups que ocurren en las tareas del benchmark.

## 7. Estatus

Este modelo define métricas y diseña experimentos; **no hay resultados aún** (prompt §13, regla 1: no inventar resultados). La primera ejecución es el experimento E0 (línea base) de 09.
