# AION_MEMORY_RESEARCH — Reducción de RAM/VRAM y latencia de modelos de IA mediante optimización automática

> Documento de INVESTIGACIÓN independiente (mandato del promotor, sesión 12).
> **No implementa cambios en AION CORE.** No inicia AION-MEMORY: propuesta con
> gate de autorización expresa. Fecha: 2026-11-06. Estado del arte verificado
> con fuentes (§Referencias).

## 0. Resumen ejecutivo

La carga de trabajo característica de AION (agentes que intercambian artefactos
de código en ciclos crear→modificar→verificar) es **prefill-dominante y con
prefijos repetidos**: cada turno reenvía un sistema + especificación + artefacto
en gran parte idéntico al turno anterior. Eso convierte tres técnicas maduras
del estado del arte (PagedAttention, *prefix caching*, cuantización de KV) en
aplicables casi directamente, y sitúa la reducción de tokens de AION como un
multiplicador del ahorro: menos tokens ⇒ menos entradas de KV cache ⇒ menos
VRAM y menos tiempo de prefill. La hipótesis cuantitativa es verificable con el
harness E1–E5 ya construido, pero **hoy es hipótesis, no resultado** (E1–E5 sin
ejecutar).

## 1. Taxonomía del estado del arte (verificada contra fuentes)

| Familia | Técnica | Ahorro típico (fuentes) | Madurez |
|---|---|---|---|
| Gestión de KV | PagedAttention (vLLM) | desperdicio 60–80% → <4% por fragmentación | madura, "table stakes" |
| Reutilización | Prefix caching / RadixAttention (SGLang) | TTFT y coste ~proporcionales al prefijo compartido; "casi gratis" con tráfico con estructura compartida | madura |
| Compresión de KV | Cuantización FP8/INT8 de KV | VRAM ∝ precisión; habitual 2× | madura con cautelas de calidad |
| Jerarquía | Offloading GPU→CPU/NVMe | habilita contextos largos | madura para long-context |
| Decodificación | Speculative decoding (draft+verify) | latencia multiplicative con cuantización (QSpec); mejor en workloads memory-bound | madura |
| Modelo | Cuantización de pesos / destilación | VRAM y coste de serving | madura |
| Salida estructurada | Gramáticas (xgrammar, guidance) | overhead 5–15% típico; casos patológicos 3,6–8,2×; backends modernos → single-digit o ~0 | en mejora activa |
| Paralelización | Constrained decoding paralelo | hasta 7× en JSON (Apple Silicon) | reciente |

## 2. Aplicabilidad al perfil de carga de AION (análisis, no implementación)

**Perfil**: agentes independientes, turnos con prefijo común alto (mismo sistema,
misma especificación, artefacto que evoluciona por deltas), salida estructurada
(AION-T o AION-B), verificación local en el receptor.

1. **Prefix caching es el palanca principal**: en E5, el prefijo compartido entre
   turnos consecutivos del mismo agente es grande (sistema + especificación +
   parte estable del programa). Con RadixAttention/prefix caching el prefill de
   ese prefijo se paga UNA vez. Hipótesis H-M1: el coste marginal por turno cae
   al coste del DELTA del contexto (medible con contabilidad provider-first si
   el proveedor descuenta caché; verificable localmente con vLLM).
2. **La compacidad de AION multiplica el ahorro de KV**: VRAM del KV cache es
   ∝ tokens en contexto. Si E1–E5 demuestran que AION reduce tokens del ciclo,
   el ahorro se compone con prefix caching (menos entradas nuevas) y cuantización
   (entradas más baratas). H-M2 (dependiente de GATE D): ahorro KV ≈ reducción
   de tokens × densidad de cuantización — a validar, no proclamado.
3. **Salida estructurada para AION-B**: la gramática de AION-T es LL(1)-amigable
   por diseño (ADR-011); el overhead de constrained decoding esperable está en
   el extremo bajo del rango publicado, pero DEBE medirse (E1 ya instrumenta
   latencia). Riesgo conocido: implementaciones con sincronización CPU-GPU
   pobre llegan a 3,6–8,2× — la selección de backend es parte del diseño.
4. **Speculative decoding**: ortogonal a AION; benéfico si el workload es
   memory-bound (agentes con contextos largos lo son). Sin acción específica.

## 3. Propuesta AION-MEMORY (NO INICIADA — requiere autorización expresa)

**Alcance propuesto** (si se autoriza): capa de SERVING y ORQUESTACIÓN, no del
lenguaje: (a) medidor de VRAM/TTFT por turno con vLLM local (perfil real de
E1–E5); (b) planificador de prefijos compartidos entre agentes (memoria
semántica del modo F como clave de caché de prefijos); (c) estudio de cuantización
de KV sobre el perfil medido; (d) integración de los resultados en el informe
de FASE 5 (RAM/VRAM/latencia además de tokens).

**Gate de entrada propuesto**: GATE D de E5 con resultado positivo (o al menos
E1 ejecutado), porque el valor de AION-MEMORY depende de que existan ciclos
multiagente reales que optimizar. **Riesgo principal**: optimizar serving antes
de demostrar la ventaja de tokens = optimizar lo secundario.

**Alternativas existentes que podrían superar a una implementación propia**
(honestidad §7 del mandato): vLLM/SGLang ya dan PagedAttention+prefix caching
con configuración, no con desarrollo propio; la contribución de AION-MEMORY
solo tendría sentido en el pliegue específico "memoria semántica compartida
por contenido como clave de caché de prefijos entre agentes" — idea sin
precedente directo en las fuentes consultadas, marcada [X] experimental.

## 4. Conclusiones

1. Reducir RAM/VRAM/latencia de modelos es hoy principalmente un problema de
   SERVING con técnicas maduras (no de investigación básica).
2. AION se beneficia de ese stack sin tocar el núcleo: su contribución propia
   es la reducción de tokens, cuya demostración es exactamente E1–E5.
3. AION-MEMORY como proyecto propio solo se justifica tras GATE D; su idea
   distintiva (contenido del módulo como clave de caché de prefijos
   multiagente) queda registrada como hipótesis [X].

## Referencias
- Modular — The Five Eras of KV Cache (modular.com/blog/the-five-eras-of-kvcache)
- GMI Cloud — KV Cache Optimization for LLM Inference (gmicloud.ai)
- QSpec: Speculative Decoding with Complementary Quantization (arXiv:2410.11305)
- NVIDIA — Introduction to Speculative Decoding (developer.nvidia.com, 2025)
- GMI Cloud — Structured Output for LLMs (JSON Schema, constrained decoding)
- vLLM project — issues sobre backends de structured output (2025)
