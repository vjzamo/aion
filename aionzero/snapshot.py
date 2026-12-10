"""Snapshots del store cumulativo — durabilidad/versionado (changelog XIII).

Formato `aionzero-snapshot/v1` (JSON determinista, autocontenido en
aionzero — el núcleo congelado NO se modifica):

    {"format": "aionzero-snapshot/v1",
     "modules": {key: fuente, ...},       # módulos explícitos (add_module)
     "units":   [fragmento, ...],         # fragmentos cumulativos (orden de inserción)
     "unit_defs": [{nombre: hash}, ...]}  # verificación cruzada anti-manipulación

Restaurar = re-verificar TODO (ningún estado se acepta por confianza):
1. guardas de formato/JSON → OpError estructurado;
2. módulos explícitos re-validados vía `add_module` (parse+typecheck del
   núcleo);
3. `unit_defs` almacenadas se RE-COMPUTAN desde `units` y se comparan
   (divergencia → `snapshot:tampered`);
4. el cumulativo se re-compila y re-verifica vía `_commit_cum`
   (tipos/caps/imports del núcleo);
5. `defs`/`def_loc` se re-indexan desde las units.

Alcance declarado (OUT del changelog XIII): el snapshot captura el estado
VIVO (units + módulos explícitos), no el histórico de defs reemplazadas
(tras restaurar, query/replace sobre hashes históricos → unknown_hash);
las cachés (_evals/_progs) se reconstruyen bajo demanda; sin firma
criptográfica — la integridad se verifica por re-parseo + verificación
cruzada + re-typecheck.
"""
import json

from aioncore.serial import def_hash

from .store import HashStore, OpError, _build_cum, _syntax_defs

SNAPSHOT_FORMAT = "aionzero-snapshot/v1"


def save_snapshot(store: HashStore) -> str:
    """Serializa el estado vivo del store. Determinista: mismas units y
    módulos → mismo JSON byte a byte (claves ordenadas, compacto)."""
    return json.dumps({
        "format": SNAPSHOT_FORMAT,
        "modules": {k: store.mod_src[k] for k in sorted(store.mod_src)},
        "units": list(store.units),
        "unit_defs": [dict(ud) for ud in store.unit_defs],
    }, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def save_snapshot_file(path, store: HashStore) -> None:
    """Persiste el snapshot en disco (durabilidad)."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(save_snapshot(store))


def load_snapshot_file(path) -> HashStore:
    """Restaura un snapshot desde disco (re-verificación completa)."""
    with open(path, "r", encoding="utf-8") as f:
        return load_snapshot(f.read())


def validate_snapshot(data) -> dict:
    """Valida un snapshot SIN restaurarlo completamente. Útil para verificar
    integridad antes de cargar. Retorna diccionario con resultado de validación:

    {
        "valid": bool,
        "format": str | None,        # formato detectado
        "units_count": int | None,   # número de unidades
        "modules_count": int | None, # número de módulos
        "error": str | None,         # código de error si inválido
        "message": str | None        # mensaje descriptivo si inválido
    }

    No lanza excepciones — retorna el resultado de validación.
    """
    try:
        snap = json.loads(data)
    except (json.JSONDecodeError, TypeError) as e:
        return {"valid": False, "format": None, "units_count": None,
                "modules_count": None, "error": "snapshot:format",
                "message": f"JSON inválido: {e}"}

    if not isinstance(snap, dict):
        return {"valid": False, "format": None, "units_count": None,
                "modules_count": None, "error": "snapshot:format",
                "message": f"estructura inválida: {type(snap).__name__}"}

    format_version = snap.get("format")
    if format_version != SNAPSHOT_FORMAT:
        return {"valid": False, "format": format_version,
                "units_count": None, "modules_count": None,
                "error": "snapshot:format",
                "message": f"formato desconocido: {format_version!r}"}

    units = snap.get("units")
    unit_defs = snap.get("unit_defs")
    modules = snap.get("modules", {})

    if (not isinstance(units, list) or not isinstance(unit_defs, list)
            or not isinstance(modules, dict)
            or len(units) != len(unit_defs)
            or any(not isinstance(u, str) for u in units)
            or any(not isinstance(ud, dict) for ud in unit_defs)):
        return {"valid": False, "format": format_version,
                "units_count": None, "modules_count": None,
                "error": "snapshot:malformed",
                "message": "estructura de snapshot inválida"}

    # Verificación cruzada: re-computar unit_defs desde units
    for i, u in enumerate(units):
        try:
            fdefs = _syntax_defs(u)
        except Exception as e:  # noqa: BLE001
            return {"valid": False, "format": format_version,
                    "units_count": len(units), "modules_count": len(modules),
                    "error": "snapshot:tampered",
                    "message": f"unidad {i} con sintaxis inválida: {e}"}
        recomputed = {d.name: def_hash(d) for d in fdefs}
        if recomputed != dict(unit_defs[i]):
            return {"valid": False, "format": format_version,
                    "units_count": len(units), "modules_count": len(modules),
                    "error": "snapshot:tampered",
                    "message": f"unit_defs[{i}] no coincide con re-computado"}

    # Snapshot válido
    return {"valid": True, "format": format_version,
            "units_count": len(units), "modules_count": len(modules),
            "error": None, "message": None}


def load_snapshot(data) -> HashStore:
    """Restaura y RE-VERIFICA un snapshot. Errores estructurados (OpError
    con código `snapshot:*` o del propio núcleo); nunca un store inválido
    silencioso."""
    try:
        snap = json.loads(data)
    except (json.JSONDecodeError, TypeError) as e:
        raise OpError("snapshot:format", f"JSON inválido: {e}",
                      "el snapshot debe ser JSON del formato "
                      + SNAPSHOT_FORMAT) from None
    if not isinstance(snap, dict) or snap.get("format") != SNAPSHOT_FORMAT:
        got = snap.get("format") if isinstance(snap, dict) else type(snap).__name__
        raise OpError("snapshot:format", f"formato desconocido: {got!r}",
                      "usa un snapshot generado por save_snapshot "
                      "(" + SNAPSHOT_FORMAT + ")")
    units = snap.get("units")
    unit_defs = snap.get("unit_defs")
    modules = snap.get("modules", {})
    if (not isinstance(units, list) or not isinstance(unit_defs, list)
            or not isinstance(modules, dict)
            or len(units) != len(unit_defs)
            or any(not isinstance(u, str) for u in units)
            or any(not isinstance(ud, dict) for ud in unit_defs)):
        raise OpError("snapshot:malformed",
                      "estructura de snapshot inválida",
                      "units/unit_defs deben ser listas del mismo largo "
                      "(strings/dicts); modules debe ser dict")
    st = HashStore()
    # 1. módulos explícitos: re-validación completa vía add_module
    for key in sorted(modules):
        src = modules[key]
        if not isinstance(src, str):
            raise OpError("snapshot:malformed",
                          f"fuente de módulo '{key}' no es string",
                          "modules debe mapear key → fuente string")
        st.add_module(key, src)  # lanza OpError estructurado si no verifica
    # 2. re-computación de unit_defs desde units + verificación cruzada
    recomputed = []
    all_fdefs = []
    for u in units:
        try:
            fdefs = _syntax_defs(u)
        except Exception as e:  # noqa: BLE001
            raise OpError("snapshot:tampered",
                          f"unidad con sintaxis inválida: {type(e).__name__}: {e}",
                          "el snapshot fue modificado; usa el original") from None
        all_fdefs.append(fdefs)
        recomputed.append({d.name: def_hash(d) for d in fdefs})
    if recomputed != [dict(ud) for ud in unit_defs]:
        raise OpError("snapshot:tampered",
                      "unit_defs almacenadas no coinciden con las re-computadas "
                      "desde units",
                      "el snapshot fue modificado; usa el original")
    # 3. re-indexación del estado vivo + re-verificación del cumulativo
    st.units = list(units)
    st.unit_defs = [dict(ud) for ud in unit_defs]
    for fdefs in all_fdefs:
        for d in fdefs:
            h = def_hash(d)
            st.defs[h] = d
            st.def_loc[d.name] = h
    if units:
        st._commit_cum(_build_cum(units))  # re-verifica (tipos/caps/imports)
    return st