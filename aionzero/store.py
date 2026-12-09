"""HashStore — catálogo de definiciones direccionadas por hash de contenido.

Reutiliza el núcleo v0.4 CONGELADO (parse, Program/Evaluator, def_hash,
module_hash, type_). Nada del núcleo se modifica: esta capa lo importa.

Modelo de verificación (ADR-014):
- Las unidades son fragmentos de fuente aportados por el modelo (defs, no
  módulos completos). Cada inserción/reemplazo/borrado se verifica en
  CONTEXTO CUMULATIVO (todas las unidades) antes de comprometerse.
- Los hashes los mina el tooling localmente; el modelo nunca los computa.
- Errores estructurados (código + mensaje + reparación) para el bucle de
  reparación del modelo.
"""
from aioncore import ast as A
from aioncore.parser import parse
from aioncore.serial import def_hash, module_hash
from aioncore.interp import Program, Evaluator
from aioncore.typesys import CheckError

CUM_HEADER = "#aion 1\n@mod zero/cum\n"
CUM_NAME = "zero/cum"


class OpError(Exception):
    """Error estructurado de operación (código + mensaje + reparación)."""

    def __init__(self, code: str, message: str, repair: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.repair = repair

    def to_dict(self) -> dict:
        return {"code": self.code, "message": self.message, "repair": self.repair}


def _norm_hash(ref) -> str:
    if not isinstance(ref, str):
        raise OpError("bad_hash", f"referencia de hash inválida: {ref!r}",
                      "usa la cadena #hex devuelta por add")
    return ref[1:] if ref.startswith("#") else ref


def _syntax_defs(fragment: str) -> list:
    """Parseo sintáctico aislado de un fragmento (refs no resueltas OK —
    la resolución de nombres es del typechecker, no del parser)."""
    return parse(CUM_HEADER + fragment).defs


def _check_err(e) -> OpError:
    code = getattr(e, "code", "error")
    if code:
        return OpError("check:" + str(code), str(e),
                       "ajusta tipos/aridad/imports según el error estructurado; "
                       "los builtins requieren @use std/core@1 (nombres)")
    return OpError("check:error", f"{type(e).__name__}: {e}",
                   "ajusta el fragmento según el error")


def _build_cum(units: list) -> str:
    """Construye el texto del cumulativo: cabecera + imports/tipos/caps
    hoisted (dedupe, orden estable) + cuerpos de fragmentos. Determinista:
    mismas units → mismo texto → mismo hash. Las cabeceras (@use, typ, @cap)
    de cualquier fragmento se elevan a la zona inicial (el parser las exige
    contiguas); los @cap se UNIONAN (un def io exige @cap {io} del módulo)."""
    uses, typs, bodies = [], [], []
    caps = set()
    for u in units:
        for line in u.split("\n"):
            if line.startswith("@use"):
                if line not in uses:
                    uses.append(line)
            elif line.startswith("typ "):
                if line not in typs:
                    typs.append(line)
            elif line.startswith("@cap"):
                inner = line[len("@cap"):].strip()
                if inner.startswith("{") and inner.endswith("}"):
                    caps.update(c.strip() for c in inner[1:-1].split(",") if c.strip())
            else:
                bodies.append(line)
    cap_line = "@cap {" + ", ".join(sorted(caps)) + "}" if caps else ""
    header = CUM_HEADER + "\n".join(uses + typs)
    if cap_line:
        header += "\n" + cap_line
    return header + "\n" + "\n".join(bodies) + "\n"


_REPAIR_COLLISION = ("reutiliza la def existente con call/query, o renombra: "
                     "modifica el cuerpo para que el contenido no se duplique")


def _live_map(unit_defs: list) -> dict:
    """hash → nombres vigentes que lo comparten (para detectar colisiones)."""
    m: dict = {}
    for ud in unit_defs:
        for n, h in ud.items():
            m.setdefault(h, []).append(n)
    return m


def _content_clash(fdefs: list, live: dict):
    """def_hash EXCLUYE el nombre (núcleo congelado, direccionado por
    contenido): dos defs con mismo tipo+cuerpo y nombres distintos colisionan.
    El indexado por hash de ZERO sería ambiguo (replace/query/call por hash)
    y available() mostraría el nombre equivocado → rechazo estructurado."""
    for d in fdefs:
        h = def_hash(d)
        others = [n for n in live.get(h, []) if n != d.name]
        if others:
            return (f"'{d.name}' tiene el MISMO contenido que la def vigente "
                    f"'{others[0]}' (#{h[:12]}…) — def_hash excluye el nombre")
    return None


def _check_internal_collisions(defs: list) -> None:
    """Colisión de contenido INTERNA a un módulo base (el lenguaje congelado
    la permite; el indexado por hash de ZERO no puede representarla)."""
    seen: dict = {}
    for d in defs:
        h = def_hash(d)
        if h in seen and seen[h] != d.name:
            raise OpError("content_collision",
                          f"duplicado interno: '{seen[h]}' y '{d.name}' comparten "
                          f"contenido (#{h[:12]}…) — def_hash excluye el nombre",
                          "deduplica el módulo base (un nombre por contenido)")
        seen.setdefault(h, d.name)


class HashStore:
    """Store de defs por hash con verificación cumulativa y ejecución local."""

    def __init__(self):
        self.defs: dict = {}        # hash → A.Def (histórico completo, inmutable)
        self.def_loc: dict = {}     # nombre → hash actual (visibilidad viva)
        self.units: list = []       # fragmentos de fuente en orden de inserción
        self.unit_defs: list = []   # por unidad: {nombre: hash}
        self.mod_hashes: dict = {}  # módulos explícitos: key → module_hash
        self.mod_src: dict = {}     # key → fuente del módulo explícito (snapshots)
        self.mod_def_loc: dict = {} # (key, nombre) → hash (módulos explícitos)
        self._progs: dict = {}      # key → (Program, ModuleStore)
        self._evals: dict = {}
        self._cum_text = None       # texto completo del cumulativo verificado
        self._cum_mod = None        # (Module, Program, ModuleStore) del cumulativo

    # ---------------------------------------------------------------- módulos
    def add_module(self, key: str, src: str) -> str:
        """Carga un módulo completo explícito (base del proyecto).
        Verifica (parse + typecheck), indexa defs por hash. Devuelve module_hash."""
        try:
            m = parse(src)
            prog = Program({key: src})
            pstore = prog.load(key)
        except CheckError as e:
            raise _check_err(e) from None
        except Exception as e:  # noqa: BLE001
            raise OpError("load:error", f"{type(e).__name__}: {e}",
                          "corrige el módulo según el error") from None
        _check_internal_collisions(m.defs)
        mh = module_hash(m)
        self.mod_hashes[key] = mh
        self.mod_src[key] = src
        self._progs[key] = (prog, pstore)
        for d in m.defs:
            h = def_hash(d)
            self.defs[h] = d
            self.mod_def_loc[(key, d.name)] = h
            self.def_loc[d.name] = h
        return mh

    # -------------------------------------------------------------- fragmentos
    def load_as_units(self, src: str) -> dict:
        """Onboarding de proyecto base: divide el módulo en unidades por def
        (reemplazables quirúrgicamente) y verifica el cumulativo completo.
        Devuelve {hashes, module_hash, units}."""
        from .units import module_to_units
        units = module_to_units(src)
        if not units:
            raise OpError("no_defs", "el módulo base no contiene defs",
                          "usa un módulo con al menos una fn")
        _check_internal_collisions(parse(src).defs)
        m = self._commit_cum(_build_cum(units))
        self.units = units
        self.unit_defs = []
        hashes = []
        for u in units:
            fdefs = _syntax_defs(u)
            ud = {d.name: def_hash(d) for d in fdefs}
            self.unit_defs.append(ud)
            for d in fdefs:
                h = def_hash(d)
                self.defs[h] = d
                self.def_loc[d.name] = h
            hashes += list(ud.values())
        return {"hashes": hashes, "module_hash": module_hash(m), "units": len(units)}

    def _commit_cum(self, cand: str, new_unit_idx: int = None):
        """Verifica el cumulativo candidato y lo compromete (o lanza OpError)."""
        try:
            m = parse(cand)
            prog = Program({CUM_NAME: cand})
            pstore = prog.load(CUM_NAME)
        except CheckError as e:
            raise _check_err(e) from None
        except Exception as e:  # noqa: BLE001
            raise OpError("load:error", f"{type(e).__name__}: {e}",
                          "revisa el fragmento según el error") from None
        self._cum_text = cand
        self._cum_mod = (m, prog, pstore)
        self._evals.pop(CUM_NAME, None)
        return m

    def add_fragment(self, fragment: str) -> dict:
        """Aporta un fragmento (defs nuevas). Verifica en contexto cumulativo.
        Devuelve {hashes, module_hash}; lanza OpError con reparación."""
        try:
            fdefs = _syntax_defs(fragment)
        except CheckError as e:
            raise _check_err(e) from None
        except Exception as e:  # noqa: BLE001
            raise OpError("syntax", f"{type(e).__name__}: {e}",
                          "el fragmento debe ser defs AION válidas: "
                          "fn nombre : (tipos) -> tipo &{} = cuerpo") from None
        if not fdefs:
            raise OpError("no_defs", "el fragmento no contiene defs",
                          "emite al menos una fn con su anotación")
        known = {n for ud in self.unit_defs for n in ud}
        known |= {n for (_, n) in self.mod_def_loc}
        clash = [d.name for d in fdefs if d.name in known]
        if clash:
            raise OpError("name_collision",
                          f"nombres ya existentes: {clash}",
                          "usa replace sobre el hash correspondiente o renombra")
        msg = _content_clash(fdefs, _live_map(self.unit_defs))
        if msg:
            raise OpError("content_collision", msg, _REPAIR_COLLISION)
        m = self._commit_cum(_build_cum(self.units + [fragment]))
        hashes = {d.name: def_hash(d) for d in fdefs}
        self.units.append(fragment)
        self.unit_defs.append(hashes)
        for d in fdefs:
            h = def_hash(d)
            self.defs[h] = d
            self.def_loc[d.name] = h
        return {"hashes": [hashes[d.name] for d in fdefs],
                "module_hash": module_hash(m)}

    def replace_fragment(self, hash_ref: str, fragment: str) -> dict:
        """Reemplaza quirúrgicamente la unidad que contiene `hash_ref`.
        Exige que el fragmento nuevo defina EXACTAMENTE los mismos nombres.
        Verifica el cumulativo completo. Devuelve {old, hashes}."""
        h = _norm_hash(hash_ref)
        unit_i = None
        for i, ud in enumerate(self.unit_defs):
            if h in ud.values():
                unit_i = i
                break
        if unit_i is None:
            raise OpError("unknown_hash", f"hash {hash_ref} no existe (o ya fue reemplazado)",
                          "usa available_hashes para ver los hashes vigentes")
        old_names = set(self.unit_defs[unit_i].keys())
        try:
            fdefs = _syntax_defs(fragment)
        except CheckError as e:
            raise _check_err(e) from None
        except Exception as e:  # noqa: BLE001
            raise OpError("syntax", f"{type(e).__name__}: {e}",
                          "fragmento inválido") from None
        new_names = {d.name for d in fdefs}
        if new_names != old_names:
            raise OpError("replace_scope",
                          f"el reemplazo debe definir exactamente {sorted(old_names)}, "
                          f"define {sorted(new_names)}",
                          "emite la unidad completa con los mismos nombres")
        live = _live_map([ud for i, ud in enumerate(self.unit_defs) if i != unit_i])
        msg = _content_clash(fdefs, live)
        if msg:
            raise OpError("content_collision", msg, _REPAIR_COLLISION)
        units = list(self.units)
        units[unit_i] = fragment
        m = self._commit_cum(_build_cum(units))
        new_hashes = {d.name: def_hash(d) for d in fdefs}
        self.units[unit_i] = fragment
        self.unit_defs[unit_i] = new_hashes
        for d in fdefs:
            hd = def_hash(d)
            self.defs[hd] = d
            self.def_loc[d.name] = hd
        return {"old": "#" + h, "hashes": [new_hashes[n] for n in sorted(old_names)]}

    def remove_unit(self, hash_ref: str) -> dict:
        """Borra la unidad que contiene `hash_ref` (si nada restante la
        referencia — lo verifica el typechecker cumulativo)."""
        h = _norm_hash(hash_ref)
        unit_i = None
        for i, ud in enumerate(self.unit_defs):
            if h in ud.values():
                unit_i = i
                break
        if unit_i is None:
            raise OpError("unknown_hash", f"hash {hash_ref} no existe",
                          "usa available_hashes")
        units = list(self.units)
        removed = dict(self.unit_defs[unit_i])
        del units[unit_i]
        del self.unit_defs[unit_i]
        if units:
            self._commit_cum(_build_cum(units))  # lanza si algo restante refería la unidad
        else:
            self._cum_text = None
            self._cum_mod = None
            self._evals.pop(CUM_NAME, None)
        self.units = units
        for name, rh in removed.items():
            if self.def_loc.get(name) == rh:
                del self.def_loc[name]
        return {"removed": removed}

    # ------------------------------------------------- resolución y consultas
    def resolve(self, ref):
        return self.defs.get(_norm_hash(ref))

    def schema_of(self, ref) -> dict:
        """Esquema-only: nombre + tipo canónico + hash. NUNCA el cuerpo."""
        d = self.resolve(ref)
        if d is None:
            return None
        return {"name": d.name, "schema": f"{d.name} : {A.type_(d.ttype)}",
                "hash": "#" + def_hash(d)}

    def available(self) -> list:
        """Superficie visible del store: esquemas de las defs vigentes."""
        out = []
        for name in sorted(self.def_loc):
            s = self.schema_of(self.def_loc[name])
            if s:
                out.append(s)
        return out

    def available_hashes(self) -> list:
        return sorted(set(self.def_loc.values()))

    # ------------------------------------------------- ejecución local (0 API)
    def run(self, ref, args: list):
        h = _norm_hash(ref)
        d = self.defs.get(h)
        if d is None:
            raise OpError("unknown_hash", f"hash {ref} no existe en el store",
                          "usa query/add primero")
        if self._cum_mod and self.def_loc.get(d.name) == h:
            m, prog, pstore = self._cum_mod
            # defecto corregido (changelog XIII): la def debe PERTENECER al
            # cumulativo — si solo vive en un módulo explícito, la ruta anterior
            # la enviaba al evaluador cumulativo → unknown_def. Los nombres no
            # colisionan entre units y módulos (name_collision en add_fragment),
            # así que la comprobación es inequívoca.
            if any(x.name == d.name for x in m.defs):
                ev = self._evals.setdefault(CUM_NAME, Evaluator(prog, pstore))
                return ev.run_def(pstore, d.name, list(args))
        for key, (prog, pstore) in self._progs.items():
            if self.mod_def_loc.get((key, d.name)) == h:
                ev = self._evals.setdefault(key, Evaluator(prog, pstore))
                return ev.run_def(pstore, d.name, list(args))
        raise OpError("not_runnable", "la def no está indexada para ejecución",
                      "re-indexa el módulo base")
