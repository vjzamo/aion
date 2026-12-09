"""Formato de operaciones JSON para modelos — la superficie ZERO (ADR-014).

Contrato `zero-ops/v1.1` (superset estricto aditivo de v1): el modelo NUNCA
recibe ni emite módulos completos; emite operaciones sobre el grafo de
definiciones. Cada operación se valida, se aplica con verificación cumulativa
(store), y el resultado se devuelve con hashes y errores estructurados (bucle
de reparación).

Operaciones:
  {"op": "add",     "src": "<fragmento de defs>"}
  {"op": "replace", "hash": "#hex", "src": "<misma unidad, nuevos cuerpos>"}
  {"op": "remove",  "hash": "#hex"}
  {"op": "call",    "hash": "#hex", "args": [JSON...]}
  {"op": "query",   "hash": "#hex"}            → esquema (tipo, no cuerpo)
  {"op": "list"}                                → esquemas disponibles

v1.1 (changelog XII): valores ADT representables en ops —
  args de `call`: {"$c": ["Ctor", [arg, ...]]} (recursivo; semántica idéntica
    al j2v del harness de conformidad congelado: VAdt(tag, tuple(campos)));
  resultados de `call`: VAdt sale como {"$c": [tag, [campos...]]} (antes
    degeneraba a {"$repr": ...} — pérdida de estructura);
  "$repr" queda solo para tipos desconocidos (sin pérdida silenciosa).
"""
import json

from .store import HashStore, OpError

OPS_VERSION = "zero-ops/v1.1"

_REQUIRED = {
    "add": {"src"},
    "replace": {"src"},
    "remove": set(),
    "call": {"args"},
    "query": set(),
    "list": set(),
}
# replace/remove/call/query requieren "hash" o "name" (ver _require_ref)
_REF_KINDS = ("replace", "remove", "call", "query")


def _require_ref(op) -> str | None:
    if "hash" not in op and "name" not in op:
        return f"op {op['op']} requiere 'hash' o 'name'"
    if "hash" in op and "name" in op:
        return None  # permitido: coherencia hash↔nombre se verifica al resolver
    h = op.get("hash")
    if h is not None and (not isinstance(h, str) or
                          not (h.startswith("#") or
                               (len(h) >= 8 and all(c in "0123456789abcdef" for c in h)))):
        return "hash debe ser #hex como el devuelto por add"
    n = op.get("name")
    if n is not None and not isinstance(n, str):
        return "name debe ser una cadena"
    return None


def _validate_c(node, where: str) -> str | None:
    """Valida nodos `$c` (v1.1) de forma recursiva (criterio C4).

    Reglas: `$c` debe ser [nombre_str, lista]; los dicts SIN `$c` se
    rechazan (en v1 carecían de semántica — el j2v congelado lanza ValueError;
    aquí el rechazo es estructurado en la frontera con repair). El resto de
    JSON (escalares, listas) se acepta tal cual: v1 ya lo permitía y el
    núcleo tipa en el typecheck cumulativo. Semántica de campos extra junto
    a `$c`: el j2v congelado los ignora → se ignoran (fidelidad).
    """
    if isinstance(node, dict):
        if "$c" in node:
            c = node["$c"]
            if (not isinstance(c, list) or len(c) != 2 or
                    not isinstance(c[0], str) or not isinstance(c[1], list)):
                return (f"{where}: '$c' debe ser [nombre, [args]], "
                        'p. ej. {"$c": ["Circle", [3.0]]}')
            for i, x in enumerate(c[1]):
                err = _validate_c(x, f"{where}.$c[1][{i}]")
                if err:
                    return err
        else:
            return (f"{where}: dict sin '$c' no soportado — "
                    'valores ADT: {"$c": ["Ctor", [args]]}')
    elif isinstance(node, list):
        for i, x in enumerate(node):
            err = _validate_c(x, f"{where}[{i}]")
            if err:
                return err
    return None


def validate_op(op) -> str | None:
    """Devuelve None si la op es válida, o un mensaje de error estructurado."""
    if not isinstance(op, dict):
        return "op debe ser un objeto JSON"
    kind = op.get("op")
    if kind not in _REQUIRED:
        return f"op desconocida: {kind!r} (válidas: {sorted(_REQUIRED)})"
    missing = _REQUIRED[kind] - set(op.keys())
    if missing:
        return f"op {kind} requiere campos: {sorted(missing)}"
    allowed = _REQUIRED[kind] | {"op"}
    if kind in _REF_KINDS:
        allowed |= {"hash", "name"}
    extra = set(op.keys()) - allowed
    if extra:
        return f"op {kind} tiene campos inesperados: {sorted(extra)}"
    if kind in _REF_KINDS:
        err = _require_ref(op)
        if err:
            return err
    if kind == "call":
        if not isinstance(op["args"], list):
            return "args debe ser una lista JSON"
        for i, a in enumerate(op["args"]):
            err = _validate_c(a, f"args[{i}]")
            if err:
                return err
    return None


def _shadow(store: HashStore) -> HashStore:
    """Copia ligera del store para validación SIN efectos: los campos de
    verificación son datos (strings/dicts); los Program compartidos son de
    solo lectura para la validación en sombra."""
    sh = HashStore()
    sh.defs = dict(store.defs)
    sh.def_loc = dict(store.def_loc)
    sh.mod_def_loc = dict(store.mod_def_loc)
    sh.units = list(store.units)
    sh.unit_defs = [dict(u) for u in store.unit_defs]
    sh._cum_text = store._cum_text
    sh._cum_mod = store._cum_mod
    sh._progs = dict(store._progs)
    return sh


def _resolve_ref(store: HashStore, op: dict, pre_map: dict) -> str:
    """Resuelve la referencia de una op estructural a un hash del store.
    Reglas de integridad (ADR-004): los hashes los mina el tooling; el nombre
    es un alias que el tooling vincula al hash VIGENTE pre-lote. Si la op
    aporta hash Y name, deben coincidir (hash_mismatch = targeting a ciegas)."""
    name = op.get("name")
    h = op.get("hash")
    if name is not None:
        cur = pre_map.get(name)
        if cur is None:
            raise OpError("unknown_name", f"nombre {name!r} no existe en el store",
                          "usa list para ver los esquemas vigentes")
        if h is not None and _norm(h) != cur:
            raise OpError("hash_mismatch",
                          f"el hash aportado no corresponde a {name!r} vigente",
                          "usa solo 'name' (el tooling vincula el hash vigente) "
                          "o el hash correcto devuelto por add/replace")
        return cur
    return _norm(h)


def _apply_all(store: HashStore, ops: list) -> list:
    """Aplica el lote con semántica de ESTADO FINAL:
    Fase 1 (estructural): add/replace/remove construyen la lista final de
    unidades y se verifica UNA SOLA VEZ el cumulativo resultante (el checker
    del núcleo es topológico dentro del módulo; validar estados intermedios
    rechazaría lotes válidos, p.ej. caller antes que callee o replace que
    introduce una dependencia del mismo lote).
    Fase 2 (consultas/ejecución): call/query/list se resuelven contra el
    estado final; un hash reemplazado en el lote se mapea por nombre a la
    def vigente.
    Lanza OpError en el primer fallo; el store queda SIN efectos (llamada
    siempre en sombra primero)."""
    # ---- Fase 1: estructural
    hash_to_unit = {}
    pre_map = {}   # nombre → hash vigente PRE-lote (referencias por nombre)
    for i, ud in enumerate(store.unit_defs):
        for n, h in ud.items():
            pre_map[n] = h
            hash_to_unit[h] = i
    units = list(store.units)
    unit_defs = [dict(ud) for ud in store.unit_defs]
    targeted = set()
    structural = []
    for i, op in enumerate(ops):
        kind = op["op"]
        if kind == "add":
            fdefs = _syntax_defs_checked(op["src"])
            known = {n for ud in unit_defs for n in ud}
            clash = [d.name for d in fdefs if d.name in known]
            if clash:
                raise OpError("name_collision", f"nombres ya existentes: {clash}",
                              "usa replace sobre el hash correspondiente o renombra")
            # colisión de CONTENIDO: def_hash excluye el nombre (núcleo
            # congelado) → dos nombres con mismo tipo+cuerpo compartirían hash;
            # el direccionado por hash sería ambiguo (replace/query/call).
            # Rechazo estructurado — misma lógica en sombra y replay.
            from aionzero.store import _content_clash, _live_map, _REPAIR_COLLISION
            msg = _content_clash(fdefs, _live_map(unit_defs))
            if msg:
                raise OpError("content_collision", msg, _REPAIR_COLLISION)
            units.append(op["src"])
            unit_defs.append({d.name: _hash_of(d) for d in fdefs})
            for d in fdefs:
                store.defs[_hash_of(d)] = d  # histórico inmutable por hash
            structural.append({"i": i, "op": kind,
                               "hashes": [_hash_of(d) for d in fdefs]})
        elif kind in ("replace", "remove"):
            h = _resolve_ref(store, op, pre_map)
            if h not in hash_to_unit:
                raise OpError("unknown_hash",
                              f"referencia {op.get('hash') or op.get('name')} no existe",
                              "usa list para ver los esquemas vigentes")
            ui = hash_to_unit[h]
            if ui in targeted:
                raise OpError("batch_conflict",
                              f"dos ops apuntan a la misma unidad (índice {ui})",
                              "fusiona las operaciones sobre esa unidad en una sola")
            targeted.add(ui)
            if kind == "replace":
                fdefs = _syntax_defs_checked(op["src"])
                old_names = set(unit_defs[ui].keys())
                new_names = {d.name for d in fdefs}
                if new_names != old_names:
                    raise OpError("replace_scope",
                                  f"el reemplazo debe definir exactamente {sorted(old_names)}, "
                                  f"define {sorted(new_names)}",
                                  "emite la unidad completa con los mismos nombres")
                from aionzero.store import _content_clash, _live_map, _REPAIR_COLLISION
                live = _live_map([ud for j, ud in enumerate(unit_defs) if j != ui])
                msg = _content_clash(fdefs, live)
                if msg:
                    raise OpError("content_collision", msg, _REPAIR_COLLISION)
                units[ui] = op["src"]
                unit_defs[ui] = {d.name: _hash_of(d) for d in fdefs}
                for d in fdefs:
                    store.defs[_hash_of(d)] = d  # histórico inmutable por hash
                structural.append({"i": i, "op": kind, "old": "#" + h,
                                   "hashes": [_hash_of(d) for d in fdefs]})
            else:
                removed = dict(unit_defs[ui])
                del units[ui]
                del unit_defs[ui]
                hash_to_unit = {}  # índices desplazados: reconstruir
                for j, ud in enumerate(unit_defs):
                    for hh in ud.values():
                        hash_to_unit[hh] = j
                structural.append({"i": i, "op": kind, "removed": removed})
    # verificación ÚNICA del estado final
    if units:
        cum_text = _build_cum_text(units)
    else:
        cum_text = None
    if cum_text is not None:
        store._commit_cum(cum_text)
    else:
        store._cum_text = None
        store._cum_mod = None
        store._evals.clear()
    store.units = units
    store.unit_defs = unit_defs
    # def_loc apunta solo a las vigentes (el histórico ya está en store.defs)
    store.def_loc = {}
    for ud in unit_defs:
        for n, h in ud.items():
            store.def_loc[n] = h
    results = list(structural)
    # ---- Fase 2: consultas y ejecución contra el estado final
    name_to_current = {}
    for ud in unit_defs:
        name_to_current.update(ud)
    for i, op in enumerate(ops):
        kind = op["op"]
        if kind in ("call", "query"):
            if op.get("name") is not None:
                h = name_to_current.get(op["name"])
                if h is None:
                    raise OpError("unknown_name",
                                  f"nombre {op['name']!r} no existe tras el lote",
                                  "usa list para ver los esquemas vigentes")
            else:
                h = _norm(op["hash"])
                d = store.defs.get(h)
                if d is not None and store.def_loc.get(d.name) != h:
                    # hash reemplazado en el lote → resolver por nombre al vigente
                    cur = name_to_current.get(d.name)
                    if cur is None:
                        raise OpError("removed_in_batch",
                                      f"la def {d.name} fue eliminada en el mismo lote",
                                      "emite el call contra la def vigente en otro lote")
                    h = cur
            if kind == "call":
                # v1.1: args JSON → valores del intérprete (semántica del
                # j2v del harness congelado; ya validados en validate_op).
                v = store.run("#" + h, [_j2v(a) for a in op["args"]])
                results.append({"i": i, "op": kind, "value": _jsonable(v)})
            else:
                s = store.schema_of("#" + h)
                if s is None:
                    raise OpError("unknown_hash", f"hash {op['hash']} no existe",
                                  "usa list para ver esquemas disponibles")
                results.append({"i": i, "op": kind, **s})
        elif kind == "list":
            results.append({"i": i, "op": kind, "schemas": store.available()})
    return results


def _norm(ref: str) -> str:
    return ref[1:] if isinstance(ref, str) and ref.startswith("#") else str(ref)


def _syntax_defs_checked(fragment: str) -> list:
    from aionzero.store import _syntax_defs, OpError as _OE
    try:
        return _syntax_defs(fragment)
    except Exception as e:  # noqa: BLE001
        code = getattr(e, "code", None)
        raise _OE("syntax:" + str(code) if code else "syntax",
                  f"{type(e).__name__}: {e}",
                  "fragmento inválido: fn nombre : (tipos) -> tipo = cuerpo") from None


def _hash_of(d) -> str:
    from aioncore.serial import def_hash
    return def_hash(d)


def _build_cum_text(units: list) -> str:
    from aionzero.store import _build_cum
    return _build_cum(units)


def apply_ops(store: HashStore, ops: list) -> dict:
    """Aplica un lote de ops con ATOMICIDAD y semántica de ESTADO FINAL:
    primero se valida completo en una sombra del store (sin efectos); solo si
    el lote entero pasa (esquema + typecheck cumulativo final + ejecución de
    calls) se aplica al store real — replay determinista, que no puede fallar.
    Devuelve {"ok", "version", "results"} o {"ok": False, "error": {...}}."""
    if not isinstance(ops, list):
        return {"ok": False, "version": OPS_VERSION,
                "error": {"code": "bad_payload", "message": "ops debe ser una lista JSON",
                          "repair": 'emite {"ops": [...]}'}}
    for i, op in enumerate(ops):
        err = validate_op(op)
        if err:
            return {"ok": False, "version": OPS_VERSION,
                    "error": {"code": "bad_op", "i": i, "message": err,
                              "repair": "corrige el formato de la operación"}}
    try:
        _apply_all(_shadow(store), ops)
    except OpError as e:
        return {"ok": False, "version": OPS_VERSION,
                "error": {"code": e.code, "message": e.message, "repair": e.repair}}
    except Exception as e:  # noqa: BLE001 — errores del núcleo → estructurados
        return {"ok": False, "version": OPS_VERSION,
                "error": {"code": f"core:{type(e).__name__}", "message": str(e)[:300],
                          "repair": "revisa el lote; el error se originó en el núcleo"}}
    try:
        results = _apply_all(store, ops)  # determinista: ya validado en sombra
    except Exception as e:  # noqa: BLE001 — no debería ocurrir (sombra pasó)
        return {"ok": False, "version": OPS_VERSION,
                "error": {"code": f"replay:{type(e).__name__}", "message": str(e)[:300],
                          "repair": "defecto de determinismo del harness — reportar"}}
    return {"ok": True, "version": OPS_VERSION, "results": results}


def _j2v(j):
    """JSON → valor del intérprete (v1.1; semántica idéntica al j2v del
    harness de conformidad congelado, autocontenida aquí).

    `{"$c": [tag, [args]]}` → VAdt(tag, tuple(...)) recursivo; las listas
    se conservan como listas; escalares JSON tal cual. Los dicts sin `$c`
    lanzan ValueError — inalcanzable: validate_op los rechaza antes.
    """
    from aioncore.interp import VAdt
    if isinstance(j, dict):
        if "$c" in j:
            return VAdt(j["$c"][0], tuple(_j2v(x) for x in j["$c"][1]))
        raise ValueError(f"dict sin $c no soportado: {j}")
    if isinstance(j, list):
        return [_j2v(x) for x in j]
    return j


def _jsonable(v):
    """Valores del intérprete → JSON seguro (sin pérdida silenciosa).

    v1.1: VAdt → {"$c": [tag, [campos...]]} recursivo (antes degeneraba a
    "$repr" — pérdida de estructura). "$repr" queda SOLO para tipos
    desconocidos del intérprete.
    """
    from aioncore.interp import VAdt
    if isinstance(v, VAdt):
        return {"$c": [v.tag, [_jsonable(x) for x in v.fields]]}
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    if isinstance(v, list):
        return [_jsonable(x) for x in v]
    if isinstance(v, tuple):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    return {"$repr": repr(v)}


COMPACT_CONTRACT = (
    "Ops JSON (sin prosa): "
    'add {"op":"add","src":"fn f : (T)->T &{} = ..."}; '
    'replace {"op":"replace","name":"f","src":"<misma unidad>"}; '
    'remove {"op":"remove","name":"f"}; '
    'call {"op":"call","name":"f","args":[...]}; '
    'query/list. Refs por name o hash (#hex, verificado). '
    "Defs nuevas con anotación completa; builtins vía @use std/core@1 (nombres). "
    'Valores ADT en args/resultados: {"$c":["Ctor",[args...]]}.')


def ops_prompt_fragment(schemas: list, instruction: str, compact: bool = False) -> str:
    """Bloque de prompt para el modelo: esquemas vigentes + formato de ops.
    Coste acotado: O(esquemas), nunca O(cuerpos).

    compact=False (v1): reglas expandidas + hashes completos (integridad
    explícita en cada ref; ~200 tokens de overhead fijo — medido en Z3 v1).
    compact=True  (v2): contrato comprimido + esquemas por NOMBRE (el
    tooling vincula name→hash vigente con verificación; hashes solo en los
    resultados de add/replace). Overhead medido en Z3 v2."""
    if compact:
        lines = [COMPACT_CONTRACT, "", "Esquemas vigentes (name : tipo):"]
        lines += [f"  {s['schema']}" for s in schemas] if schemas else ["  (store vacío)"]
        lines += ["", "Instrucción: " + instruction]
        return "\n".join(lines)
    lines = [f"Operaciones disponibles (contrato {OPS_VERSION}, JSON):",
             '  {"op":"add","src":"fn f : (i64) -> i64 &{} = ..."}',
             '  {"op":"replace","hash":"#hex","src":"<misma unidad>"}',
             '  {"op":"remove","hash":"#hex"}',
             '  {"op":"call","hash":"#hex","args":[...]}',
             '  {"op":"query","hash":"#hex"}  /  {"op":"list"}',
             "Reglas: emite SOLO ops JSON (sin prosa). Las defs nuevas llevan",
             "anotación completa. Los builtins requieren @use std/core@1 (nombres).",
             'Valores ADT en args y en resultados: {"$c":["Ctor",[args...]]}.',
             "", "Esquemas vigentes:"]
    if schemas:
        lines += [f"  {s['hash']}  {s['schema']}" for s in schemas]
    else:
        lines.append("  (store vacío)")
    lines += ["", "Instrucción: " + instruction]
    return "\n".join(lines)
