// interp.rs — chequeo de módulos + intérprete con presupuestos/caps (puerto de typesys+interp.py)
use crate::*;
use crate::check::*;
use crate::check::ft_effs;
use std::collections::{BTreeSet, HashMap};
use std::rc::Rc;

// ---------------------------------------------------------------- schemas builtin (std/core)

pub fn builtin_schemes() -> HashMap<String, Scheme> {
    let tv = |n: &str| RTy::Var(n.into());
    let lst = |e: RTy| RTy::List(Rc::new(e));
    let sch = |qv: &[&str], ps: Vec<RTy>, r: RTy, effs: &[&str]| Scheme {
        qvars: qv.iter().map(|s| s.to_string()).collect(),
        ty: RTy::Fun(ps, Rc::new(r), effs.iter().map(|s| s.to_string()).collect()),
    };
    let res = |a: RTy, e: RTy| RTy::Adt("Result".into(), vec![a, e]);
    let mut m = HashMap::new();
    let ii = |c: &mut HashMap<String, Scheme>, n: &str, ps: Vec<RTy>, r: RTy, effs: &[&str]| {
        c.insert(n.into(), sch(&[], ps, r, effs));
    };
    for n in ["add", "sub", "mul", "div", "rem"] {
        ii(&mut m, n, vec![RTy::Int, RTy::Int], RTy::Int, &[]);
    }
    ii(&mut m, "neg", vec![RTy::Int], RTy::Int, &[]);
    for n in ["lt", "lte", "gt", "gte"] {
        ii(&mut m, n, vec![RTy::Int, RTy::Int], RTy::Bool, &[]);
    }
    for n in ["fadd", "fsub", "fmul", "fdiv"] {
        ii(&mut m, n, vec![RTy::Float, RTy::Float], RTy::Float, &[]);
    }
    ii(&mut m, "not", vec![RTy::Bool], RTy::Bool, &[]);
    for n in ["b_and", "b_or"] {
        ii(&mut m, n, vec![RTy::Bool, RTy::Bool], RTy::Bool, &[]);
    }
    m.insert(
        "eq".into(),
        sch(&["a"], vec![tv("a"), tv("a")], RTy::Bool, &[]),
    );
    m.insert(
        "neq".into(),
        sch(&["a"], vec![tv("a"), tv("a")], RTy::Bool, &[]),
    );
    ii(&mut m, "len", vec![lst(tv("a"))], RTy::Int, &[]);
    ii(&mut m, "concat", vec![lst(tv("a")), lst(tv("a"))], lst(tv("a")), &[]);
    m.insert(
        "map".into(),
        sch(
            &["a", "b"],
            vec![
                lst(tv("a")),
                RTy::Fun(vec![tv("a")], Rc::new(tv("b")), BTreeSet::new()),
            ],
            lst(tv("b")),
            &[],
        ),
    );
    m.insert(
        "filter".into(),
        sch(
            &["a"],
            vec![
                lst(tv("a")),
                RTy::Fun(vec![tv("a")], Rc::new(RTy::Bool), BTreeSet::new()),
            ],
            lst(tv("a")),
            &[],
        ),
    );
    m.insert(
        "fold".into(),
        sch(
            &["a", "b"],
            vec![
                lst(tv("a")),
                tv("b"),
                RTy::Fun(vec![tv("b"), tv("a")], Rc::new(tv("b")), BTreeSet::new()),
            ],
            tv("b"),
            &[],
        ),
    );
    ii(&mut m, "range", vec![RTy::Int, RTy::Int], lst(RTy::Int), &[]);
    m.insert(
        "nth".into(),
        sch(&["a"], vec![lst(tv("a")), RTy::Int], res(tv("a"), RTy::Str), &[]),
    );
    ii(&mut m, "tail", vec![lst(tv("a"))], lst(tv("a")), &[]);
    ii(&mut m, "itos", vec![RTy::Int], RTy::Str, &[]);
    ii(&mut m, "cat", vec![RTy::Str, RTy::Str], RTy::Str, &[]);
    ii(&mut m, "print", vec![RTy::Str], RTy::Unit, &["io"]);
    ii(&mut m, "now", vec![RTy::Unit], RTy::Int, &["time"]);
    ii(&mut m, "rand", vec![RTy::Int], RTy::Int, &["rand"]);
    m.insert(
        "agent_eval".into(),
        sch(
            &[],
            vec![RTy::Str, lst(RTy::Int), RTy::Int],
            res(RTy::Int, RTy::Str),
            &["agent"],
        ),
    );
    m
}

// ---------------------------------------------------------------- programa multi-módulo

pub struct ModStore {
    pub module: Module,
    pub caps: BTreeSet<String>,
    pub def_types: HashMap<String, Scheme>,
    pub ctors: HashMap<String, CtorSig>,
    pub adts: HashMap<String, usize>,
    pub hash: String,
}

pub struct Program {
    pub stores: HashMap<String, ModStore>,
    pub sources: HashMap<String, String>,
    pub builtins: HashMap<String, Scheme>,
    // F1/F2/F4 (auditoría): pila de carga, versiones, y detección perezosa de @mod duplicado
    pub loading: std::cell::RefCell<Vec<String>>,
    pub modname_to_key: std::cell::RefCell<HashMap<String, String>>,
}

fn resolve_named(ctx: &Ctx, t: &Ty) -> Result<RTy, String> {
    match t {
        Ty::Int => Ok(RTy::Int),
        Ty::Float => Ok(RTy::Float),
        Ty::Bool => Ok(RTy::Bool),
        Ty::Str => Ok(RTy::Str),
        Ty::Unit => Ok(RTy::Unit),
        Ty::List(e) => Ok(RTy::List(Rc::new(resolve_named(ctx, e)?))),
        Ty::Tuple(items) => Ok(RTy::Tuple(
            items.iter().map(|x| resolve_named(ctx, x)).collect::<Result<Vec<_>, _>>()?,
        )),
        Ty::Adt(n, args) => {
            let ar = *ctx
                .adts
                .get(n)
                .ok_or_else(|| format!("tipo desconocido: {}", n))?;
            if ar != args.len() {
                return Err(format!("el ADT {} espera {} parámetros", n, ar));
            }
            Ok(RTy::Adt(
                n.clone(),
                args.iter().map(|x| resolve_named(ctx, x)).collect::<Result<Vec<_>, _>>()?,
            ))
        }
        Ty::Fun(ps, r, e) => Ok(RTy::Fun(
            ps.iter().map(|x| resolve_named(ctx, x)).collect::<Result<Vec<_>, _>>()?,
            Rc::new(resolve_named(ctx, r)?),
            e.iter().cloned().collect(),
        )),
        Ty::Var(n) => Ok(RTy::Var(n.clone())),
    }
}

impl Program {
    pub fn load(&mut self, name: &str) -> Result<(), String> {
        if self.stores.contains_key(name) {
            return Ok(());
        }
        if self.loading.borrow().iter().any(|x| x == name) {
            return Err(format!("[circular_import] ciclo de importación: {} está en carga", name));
        }
        self.loading.borrow_mut().push(name.to_string());
        let out = self._load_dispatch(name);
        self.loading.borrow_mut().pop();
        out
    }

    fn _load_dispatch(&mut self, name: &str) -> Result<(), String> {
        if name == "std/core" {
            let def_types = self.builtins.clone();
            let mut ctors = HashMap::new();
            ctors.insert(
                "Ok".into(),
                CtorSig {
                    qvars: BTreeSet::from(["a".into(), "e".into()]),
                    args: vec![RTy::Var("a".into())],
                    ret: RTy::Adt("Result".into(), vec![RTy::Var("a".into()), RTy::Var("e".into())]),
                },
            );
            ctors.insert(
                "Err".into(),
                CtorSig {
                    qvars: BTreeSet::from(["a".into(), "e".into()]),
                    args: vec![RTy::Var("e".into())],
                    ret: RTy::Adt("Result".into(), vec![RTy::Var("a".into()), RTy::Var("e".into())]),
                },
            );
            let mut adts = HashMap::new();
            adts.insert("Result".to_string(), 2usize);
            self.stores.insert(
                "std/core".into(),
                ModStore {
                    module: Module {
                        lang: 1,
                        name: "std/core".into(),
                        ver: Some(1),
                        imports: vec![],
                        caps: vec![],
                        meta: vec![],
                        types: vec![],
                        defs: vec![],
                    },
                    caps: BTreeSet::new(),
                    def_types,
                    ctors,
                    adts,
                    hash: "std".into(),
                },
            );
            return Ok(());
        }
        let src = self
            .sources
            .get(name)
            .ok_or_else(|| format!("módulo desconocido: {:?}", name))?
            .clone();
        let module = parse_module(&src)?;
        if module.name != name {
            return Err(format!("@mod {} != clave {:?}", module.name, name));
        }
        if let Some(k) = self.modname_to_key.borrow().get(&module.name) {
            if k != name {
                return Err(format!(
                    "[duplicate_module] @mod {} cargado por dos fuentes: {:?} y {:?}",
                    module.name, k, name
                ));
            }
        }
        self.modname_to_key
            .borrow_mut()
            .insert(module.name.clone(), name.to_string());
        for im in &module.imports {
            // F2 (auditoría): versión de std/core verificada si se declara
            if im.module == "std/core" {
                if let Some(v) = im.ver {
                    if v != 1 {
                        return Err(format!(
                            "[version_mismatch] std/core@{} solicitado; disponible @1",
                            v
                        ));
                    }
                }
            }
            self.load(&im.module)?;
        }
        // construir contexto
        let mut ctx = Ctx {
            modname: module.name.clone(),
            ctors: HashMap::new(),
            adts: HashMap::new(),
            def_types: HashMap::new(),
        };
        for im in &module.imports {
            let store = self.stores.get(&im.module).unwrap();
            if let Some(h) = &im.hash {
                if store.hash != *h {
                    return Err(format!(
                        "el hash de {} no coincide con el fijado",
                        im.module
                    ));
                }
            }
            for n in &im.names {
                if let Some(sch) = store.def_types.get(n) {
                    ctx.def_types.insert(n.clone(), sch.clone());
                } else if let Some(c) = store.ctors.get(n) {
                    ctx.ctors.insert(n.clone(), c.clone());
                } else if let Some(ar) = store.adts.get(n) {
                    ctx.adts.insert(n.clone(), *ar);
                } else {
                    return Err(format!("{} no exporta {:?}", im.module, n));
                }
            }
            for (adt, ar) in &store.adts {
                ctx.adts.entry(adt.clone()).or_insert(*ar);
            }
        }
        for td in &module.types {
            if ctx.adts.contains_key(&td.name) {
                return Err(format!("tipo duplicado: {}", td.name));
            }
            ctx.adts.insert(td.name.clone(), td.tparams.len());
        }
        for td in &module.types {
            let tp: BTreeSet<String> = td.tparams.iter().cloned().collect();
            let tp_set = td.tparams.iter().cloned().collect::<BTreeSet<String>>();
            for (cname, argts) in &td.variants {
                if ctx.ctors.contains_key(cname) || ctx.def_types.contains_key(cname) {
                    return Err(format!("constructor duplicado: {}", cname));
                }
                let rargs = argts
                    .iter()
                    .map(|a| resolve_tp(a, &tp_set))
                    .collect::<Result<Vec<_>, _>>()?;
                let ret = RTy::Adt(
                    td.name.clone(),
                    td.tparams.iter().map(|p| RTy::Var(p.clone())).collect(),
                );
                ctx.ctors.insert(
                    cname.clone(),
                    CtorSig {
                        qvars: tp_set.clone(),
                        args: rargs,
                        ret,
                    },
                );
            }
        }
        // tipos de las defs anotadas + comprobación de cuerpos
        let mut def_types = HashMap::new();
        for d in &module.defs {
            let params = d
                .ttype
                .fun_params()
                .iter()
                .map(|p| resolve_named(&ctx, p))
                .collect::<Result<Vec<_>, _>>()?;
            let ret = resolve_named(&ctx, d.ttype.fun_ret())?;
            let effs: BTreeSet<String> = d.ttype.fun_effs().iter().cloned().collect();
            def_types.insert(
                d.name.clone(),
                Scheme {
                    qvars: BTreeSet::new(),
                    ty: RTy::Fun(params, Rc::new(ret), effs),
                },
            );
        }
        // las defs propias entran en el contexto (recursión y llamadas entre hermanas)
        for (n, sch) in &def_types {
            ctx.def_types.insert(n.clone(), sch.clone());
        }
        let used: BTreeSet<String> = def_types
            .values()
            .flat_map(|s| ft_effs(&s.ty))
            .collect();
        let caps: BTreeSet<String> = module.caps.iter().cloned().collect();
        let missing: Vec<String> = used.difference(&caps).cloned().collect();
        if !missing.is_empty() {
            return Err(format!(
                "[missing_capability] efectos sin capacidad declarada: {:?}",
                missing
            ));
        }
        let mut checker = Checker {
            subst: BTreeMap::new(),
            counter: 0,
            ctx,
        };
        for d in &module.defs {
            let tf = def_types[&d.name].clone();
            let (params, ret, _) = match &tf.ty {
                RTy::Fun(ps, r, e) => (ps.clone(), (**r).clone(), e.clone()),
                _ => unreachable!(),
            };
            let mut env = Env::new();
            for (i, p) in params.iter().enumerate() {
                env.pos.insert((i + 1) as u32, p.clone());
            }
            let (bt, be) = checker.infer(&d.body, &env)?;
            unify(&mut checker.subst, &bt, &ret)?;
            let bt = prune(&checker.subst, &bt);
            let declared: BTreeSet<String> = d.ttype.fun_effs().iter().cloned().collect();
            let missing_e: Vec<String> = be.difference(&declared).cloned().collect();
            let unused_e: Vec<String> = declared.difference(&be).cloned().collect();
            if !missing_e.is_empty() {
                return Err(format!(
                    "[effect_missing] {}/{}: el cuerpo usa efectos no declarados {:?}",
                    module.name, d.name, missing_e
                ));
            }
            if !unused_e.is_empty() {
                return Err(format!(
                    "[effect_unused] {}/{}: efectos declarados sin uso {:?}",
                    module.name, d.name, unused_e
                ));
            }
            let _ = bt;
        }
        // hash del módulo (reusa el camino del canónico)
        let hash = module_hash(&module);
        self.stores.insert(
            name.to_string(),
            ModStore {
                module,
                caps,
                def_types,
                ctors: checker.ctx.ctors.clone(),
                adts: checker.ctx.adts.clone(),
                hash,
            },
        );
        Ok(())
    }
}

fn resolve_tp(t: &Ty, tp: &BTreeSet<String>) -> Result<RTy, String> {
    match t {
        Ty::Var(n) => Ok(RTy::Var(n.clone())),
        Ty::Adt(n, args) if args.is_empty() && tp.contains(n) => Ok(RTy::Var(n.clone())),
        Ty::List(e) => Ok(RTy::List(Rc::new(resolve_tp(e, tp)?))),
        Ty::Tuple(items) => Ok(RTy::Tuple(
            items.iter().map(|x| resolve_tp(x, tp)).collect::<Result<Vec<_>, _>>()?,
        )),
        Ty::Adt(n, args) => Ok(RTy::Adt(
            n.clone(),
            args.iter().map(|x| resolve_tp(x, tp)).collect::<Result<Vec<_>, _>>()?,
        )),
        Ty::Fun(ps, r, e) => Ok(RTy::Fun(
            ps.iter().map(|x| resolve_tp(x, tp)).collect::<Result<Vec<_>, _>>()?,
            Rc::new(resolve_tp(r, tp)?),
            e.iter().cloned().collect(),
        )),
        other => Ok(match other {
            Ty::Int => RTy::Int,
            Ty::Float => RTy::Float,
            Ty::Bool => RTy::Bool,
            Ty::Str => RTy::Str,
            Ty::Unit => RTy::Unit,
            _ => unreachable!(),
        }),
    }
}

// ---------------------------------------------------------------- intérprete

#[derive(Clone)]
pub enum RValue {
    Int(i64),
    Float(f64),
    Str(String),
    Bool(bool),
    Unit,
    Tuple(Vec<RValue>),
    List(Vec<RValue>),
    Adt(String, Vec<RValue>),
    Closure(Vec<String>, Rc<Term>, Rc<InterpEnv>, Rc<ModStoreName>),
    DefRef(Rc<ModStoreName>, String),
}

pub type ModStoreName = String;

pub struct InterpEnv {
    pub vars: HashMap<String, RValue>,
    pub parent: Option<Rc<InterpEnv>>,
}

impl InterpEnv {
    fn lookup(&self, name: &str) -> Option<RValue> {
        let mut e = Some(self);
        while let Some(cur) = e {
            if let Some(v) = cur.vars.get(name) {
                return Some(v.clone());
            }
            e = cur.parent.as_deref();
        }
        None
    }
}

pub struct Evaluator {
    pub program: Rc<std::cell::RefCell<Program>>,
    pub store_name: String,
    pub steps: u64,
    pub limit: u64,
    pub caps: BTreeSet<String>,
    pub output: Vec<String>,
}

pub struct AionTrap(pub String);

impl Evaluator {
    fn tick(&mut self) -> Result<(), AionTrap> {
        self.steps += 1;
        if self.steps > self.limit {
            Err(AionTrap("__budget__".into()))
        } else {
            Ok(())
        }
    }

    fn chk(&self, v: i64) -> Result<i64, AionTrap> {
        if !(-(2i64).pow(63)..=(2i64).pow(63) - 1).contains(&v) {
            Err(AionTrap("int_overflow".into()))
        } else {
            Ok(v)
        }
    }

    pub fn values_eq(&self, a: &RValue, b: &RValue) -> bool {
        match (a, b) {
            (RValue::Bool(x), RValue::Bool(y)) => x == y,
            (RValue::Int(x), RValue::Int(y)) => x == y,
            (RValue::Float(x), RValue::Float(y)) => x == y,
            (RValue::Str(x), RValue::Str(y)) => x == y,
            (RValue::Unit, RValue::Unit) => true,
            (RValue::Tuple(xs), RValue::Tuple(ys)) => {
                xs.len() == ys.len() && xs.iter().zip(ys.iter()).all(|(x, y)| self.values_eq(x, y))
            }
            (RValue::List(xs), RValue::List(ys)) => {
                xs.len() == ys.len() && xs.iter().zip(ys.iter()).all(|(x, y)| self.values_eq(x, y))
            }
            (RValue::Adt(t1, f1), RValue::Adt(t2, f2)) => {
                t1 == t2
                    && f1.len() == f2.len()
                    && f1.iter().zip(f2.iter()).all(|(x, y)| self.values_eq(x, y))
            }
            _ => false,
        }
    }

    pub fn run_def(&mut self, store_name: &str, def: &str, args: Vec<RValue>) -> Result<RValue, AionTrap> {
        let (body, np) = {
            let prog = self.program.borrow();
            let st = prog.stores.get(store_name).ok_or(AionTrap("unknown_def".into()))?;
            let d = st
                .module
                .defs
                .iter()
                .find(|d| d.name == def)
                .ok_or(AionTrap("unknown_def".into()))?;
            let np = d.ttype.fun_params().len();
            (d.body.clone(), np)
        };
        let _ = np;
        let mut pos = HashMap::new();
        for (i, v) in args.iter().enumerate() {
            pos.insert((i + 1) as u32, v.clone());
        }
        self.eval(
            &body,
            Rc::new(InterpEnv {
                vars: HashMap::new(),
                parent: None,
            }),
            &pos,
            store_name,
        )
    }

    pub fn call_value(&mut self, f: &RValue, args: Vec<RValue>) -> Result<RValue, AionTrap> {
        self.tick()?;
        match f {
            RValue::Closure(params, body, env, store) => {
                let mut vars = HashMap::new();
                for (p, v) in params.iter().zip(args.iter()) {
                    vars.insert(p.clone(), v.clone());
                }
                let mut pos = HashMap::new();
                for (i, v) in args.iter().enumerate() {
                    pos.insert((i + 1) as u32, v.clone());
                }
                let env2 = Rc::new(InterpEnv {
                    vars,
                    parent: Some(env.clone()),
                });
                self.eval(body, env2, &pos, store)
            }
            RValue::DefRef(store, name) => self.run_def(store, name, args),
            _ => Err(AionTrap("not_callable".into())),
        }
    }

    pub fn eval(
        &mut self,
        t: &Term,
        env: Rc<InterpEnv>,
        pos: &HashMap<u32, RValue>,
        store_name: &str,
    ) -> Result<RValue, AionTrap> {
        self.tick()?;
        match t {
            Term::Int(v) => Ok(RValue::Int(*v)),
            Term::Float(v) => Ok(RValue::Float(*v)),
            Term::Str(s) => Ok(RValue::Str(s.clone())),
            Term::Bool(b) => Ok(RValue::Bool(*b)),
            Term::Unit => Ok(RValue::Unit),
            Term::Pos(n) => pos
                .get(n)
                .cloned()
                .ok_or_else(|| AionTrap(format!("pos_out_of_range ${}", n))),
            Term::Var(name) => {
                if let Some(v) = env.lookup(name) {
                    Ok(v)
                } else {
                    Ok(RValue::Adt(name.clone(), vec![]))
                }
            }
            Term::Hash(h) => Err(AionTrap(format!("hash refs no soportadas en Rust v0.4: #{}", h))),
            Term::Tuple(items) => Ok(RValue::Tuple(
                items.iter().map(|x| self.eval(x, env.clone(), pos, store_name)).collect::<Result<Vec<_>, _>>()?,
            )),
            Term::List(items) => Ok(RValue::List(
                items.iter().map(|x| self.eval(x, env.clone(), pos, store_name)).collect::<Result<Vec<_>, _>>()?,
            )),
            Term::Call(f, args) => {
                let mut vals = Vec::new();
                for a in args {
                    vals.push(self.eval(a, env.clone(), pos, store_name)?);
                }
                if let Term::Var(name) = &**f {
                    if let Some(v) = env.lookup(name) {
                        return self.call_value(&v, vals);
                    }
                    // ctor propio
                    let is_ctor = {
                        let prog = self.program.borrow();
                        prog.stores.get(store_name).map(|st| st.ctors.contains_key(name)).unwrap_or(false)
                            || prog.stores.iter().any(|(_, st)| st.ctors.contains_key(name))
                    };
                    if is_ctor {
                        return Ok(RValue::Adt(name.clone(), vals));
                    }
                    // def propia
                    let has_def = {
                        let prog = self.program.borrow();
                        prog.stores.get(store_name).map(|st| st.module.defs.iter().any(|d| &d.name == name)).unwrap_or(false)
                    };
                    if has_def {
                        return self.run_def(store_name, name, vals);
                    }
                    // importada: def → builtin(std/core) → constructor
                    let target = {
                        let prog = self.program.borrow();
                        let st = prog.stores.get(store_name).unwrap();
                        st.module
                            .imports
                            .iter()
                            .find(|im| im.names.contains(name))
                            .map(|im| im.module.clone())
                    };
                    if let Some(tname) = target {
                        let (has_def, has_ctor) = {
                            let prog = self.program.borrow();
                            let s2 = prog.stores.get(&tname).unwrap();
                            (
                                s2.module.defs.iter().any(|d| &d.name == name),
                                s2.ctors.contains_key(name),
                            )
                        };
                        if has_def {
                            return self.run_def(&tname, name, vals);
                        }
                        if tname == "std/core" {
                            return self.builtin(name, vals, store_name);
                        }
                        if has_ctor {
                            return Ok(RValue::Adt(name.clone(), vals));
                        }
                    }
                    Err(AionTrap(format!("unbound_var {}", name)))
                } else {
                    let v = self.eval(f, env.clone(), pos, store_name)?;
                    self.call_value(&v, vals)
                }
            }
            Term::Let(n, i, b) => {
                let v = self.eval(i, env.clone(), pos, store_name)?;
                let env2 = Rc::new(InterpEnv {
                    vars: HashMap::from([(n.clone(), v)]),
                    parent: Some(env),
                });
                self.eval(b, env2, pos, store_name)
            }
            Term::If(c, a, b) => {
                let cv = self.eval(c, env.clone(), pos, store_name)?;
                if let RValue::Bool(true) = cv {
                    self.eval(a, env, pos, store_name)
                } else {
                    self.eval(b, env, pos, store_name)
                }
            }
            Term::Match(scrut, cases) => {
                let v = self.eval(scrut, env.clone(), pos, store_name)?;
                for (p, body) in cases {
                    let mut binds = HashMap::new();
                    if self.match_pat(p, &v, &mut binds)? {
                        let env2 = Rc::new(InterpEnv {
                            vars: binds,
                            parent: Some(env),
                        });
                        return self.eval(body, env2, pos, store_name);
                    }
                }
                Err(AionTrap("match_failure".into()))
            }
            Term::Bin(op, l, r) => {
                let lv = self.eval(l, env.clone(), pos, store_name)?;
                let rv = self.eval(r, env, pos, store_name)?;
                match op.as_str() {
                    "+" => self.chk(lv.as_int()? + rv.as_int()?).map(RValue::Int),
                    "-" => self.chk(lv.as_int()? - rv.as_int()?).map(RValue::Int),
                    "*" => self.chk(lv.as_int()? * rv.as_int()?).map(RValue::Int),
                    "/" => {
                        if rv.as_int()? == 0 {
                            Err(AionTrap("div_by_zero".into()))
                        } else {
                            let a = lv.as_int()?;
                            let b = rv.as_int()?;
                            let q = a.abs() / b.abs();
                            self.chk(if (a < 0) != (b < 0) { -q } else { q }).map(RValue::Int)
                        }
                    }
                    "==" => Ok(RValue::Bool(self.values_eq(&lv, &rv))),
                    "!=" => Ok(RValue::Bool(!self.values_eq(&lv, &rv))),
                    "<" => Ok(RValue::Bool(lv.as_int()? < rv.as_int()?)),
                    ">" => Ok(RValue::Bool(lv.as_int()? > rv.as_int()?)),
                    "<=" => Ok(RValue::Bool(lv.as_int()? <= rv.as_int()?)),
                    ">=" => Ok(RValue::Bool(lv.as_int()? >= rv.as_int()?)),
                    "&&" => Ok(RValue::Bool(lv.as_bool()? && rv.as_bool()?)),
                    "||" => Ok(RValue::Bool(lv.as_bool()? || rv.as_bool()?)),
                    o => Err(AionTrap(format!("op_unknown {}", o))),
                }
            }
            Term::Un(_, e) => {
                let v = self.eval(e, env, pos, store_name)?;
                self.chk(-v.as_int()?).map(RValue::Int)
            }
            Term::Lambda(ps, b) => Ok(RValue::Closure(
                ps.clone(),
                Rc::new((**b).clone()),
                env,
                Rc::new(store_name.to_string()),
            )),
            Term::Hash(h) => Err(AionTrap(format!("hash_refs_no_soportadas #{}", h))),
        }
    }

    fn builtin(&mut self, name: &str, args: Vec<RValue>, store: &str) -> Result<RValue, AionTrap> {
        // gates de capacidad vía la schema declarada en std/core
        let eff: BTreeSet<String> = {
            let prog = self.program.borrow();
            prog.stores["std/core"]
                .def_types
                .get(name)
                .map(|s| ft_effs(&s.ty))
                .unwrap_or_default()
        };
        if !eff.is_subset(&self.caps) {
            return Err(AionTrap(format!(
                "capability_denied: efecto {:?} sin capacidad en {}",
                eff, store
            )));
        }
        if name == "agent_eval" {
            return self.bi_agent_eval(store, args);
        }
        self.tick()?;
        match name {
            "add" | "sub" | "mul" | "div" | "rem" | "lt" | "lte" | "gt" | "gte" => {
                let (a, b) = (args[0].as_int()?, args[1].as_int()?);
                match name {
                    "add" => self.chk(a + b).map(RValue::Int),
                    "sub" => self.chk(a - b).map(RValue::Int),
                    "mul" => self.chk(a * b).map(RValue::Int),
                    "div" => {
                        if b == 0 {
                            Err(AionTrap("div_by_zero".into()))
                        } else {
                            let q = a.abs() / b.abs();
                            self.chk(if (a < 0) != (b < 0) { -q } else { q }).map(RValue::Int)
                        }
                    }
                    "rem" => {
                        if b == 0 {
                            Err(AionTrap("div_by_zero".into()))
                        } else {
                            let q = a.abs() / b.abs();
                            let q = if (a < 0) != (b < 0) { -q } else { q };
                            self.chk(a - q * b).map(RValue::Int)
                        }
                    }
                    "lt" => Ok(RValue::Bool(a < b)),
                    "lte" => Ok(RValue::Bool(a <= b)),
                    "gt" => Ok(RValue::Bool(a > b)),
                    _ => Ok(RValue::Bool(a >= b)),
                }
            }
            "neg" => self.chk(-args[0].as_int()?).map(RValue::Int),
            "fadd" => Ok(RValue::Float(args[0].as_float()? + args[1].as_float()?)),
            "fsub" => Ok(RValue::Float(args[0].as_float()? - args[1].as_float()?)),
            "fmul" => Ok(RValue::Float(args[0].as_float()? * args[1].as_float()?)),
            "fdiv" => Ok(RValue::Float(args[0].as_float()? / args[1].as_float()?)),
            "not" => Ok(RValue::Bool(!args[0].as_bool()?)),
            "b_and" => Ok(RValue::Bool(args[0].as_bool()? && args[1].as_bool()?)),
            "b_or" => Ok(RValue::Bool(args[0].as_bool()? || args[1].as_bool()?)),
            "eq" => Ok(RValue::Bool(self.values_eq(&args[0], &args[1]))),
            "neq" => Ok(RValue::Bool(!self.values_eq(&args[0], &args[1]))),
            "len" => Ok(RValue::Int(args[0].as_list()?.len() as i64)),
            "concat" => {
                let mut out = args[0].as_list()?.clone();
                out.extend(args[1].as_list()?.clone());
                Ok(RValue::List(out))
            }
            "map" => {
                let lst = args[0].as_list()?.clone();
                let cb = args[1].clone();
                let mut out = Vec::new();
                for x in lst {
                    out.push(self.call_value(&cb, vec![x])?);
                }
                Ok(RValue::List(out))
            }
            "filter" => {
                let lst = args[0].as_list()?.clone();
                let cb = args[1].clone();
                let mut out = Vec::new();
                for x in lst {
                    if self.call_value(&cb, vec![x.clone()])?.as_bool()? {
                        out.push(x);
                    }
                }
                Ok(RValue::List(out))
            }
            "fold" => {
                let lst = args[0].as_list()?.clone();
                let mut acc = args[1].clone();
                let cb = args[2].clone();
                for x in lst {
                    acc = self.call_value(&cb, vec![acc, x])?;
                }
                Ok(acc)
            }
            "range" => {
                let (s, e) = (args[0].as_int()?, args[1].as_int()?);
                if e - s > 10_000_000 {
                    return Err(AionTrap("resource_limit".into()));
                }
                Ok(RValue::List((s..e).map(RValue::Int).collect()))
            }
            "nth" => {
                let lst = args[0].as_list()?;
                let i = args[1].as_int()?;
                if i < 0 || i >= lst.len() as i64 {
                    Ok(RValue::Adt("Err".into(), vec![RValue::Str("out_of_range".into())]))
                } else {
                    Ok(RValue::Adt("Ok".into(), vec![lst[i as usize].clone()]))
                }
            }
            "tail" => Ok(RValue::List(args[0].as_list()?.iter().skip(1).cloned().collect())),
            "itos" => Ok(RValue::Str(args[0].as_int()?.to_string())),
            "cat" => Ok(RValue::Str(format!(
                "{}{}",
                args[0].as_str()?,
                args[1].as_str()?
            ))),
            "print" => {
                self.output.push(args[0].as_str()?.to_string());
                Ok(RValue::Unit)
            }
            "now" => Ok(RValue::Int(
                std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .unwrap()
                    .as_millis() as i64,
            )),
            "rand" => Ok(RValue::Int(
                (args[0]
                    .as_int()?
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407))
                & (i64::MAX >> 1),
            )),
            n => Err(AionTrap(format!("unknown_builtin {}", n))),
        }
    }

    fn bi_agent_eval(&mut self, store: &str, args: Vec<RValue>) -> Result<RValue, AionTrap> {
        let name = args[0].as_str()?.clone();
        let argvals = args[1].as_list()?.clone();
        let budget = args[2].as_int()?;
        let child_pure = {
            let prog = self.program.borrow();
            let st = prog.stores.get(store).unwrap();
            if !st.module.defs.iter().any(|d| d.name == name) {
                return Err(AionTrap(format!("unknown_child {}", name)));
            }
            match &st.def_types[&name].ty {
                RTy::Fun(_, _, e) => e.is_empty(),
                _ => true,
            }
        };
        if !child_pure {
            return Err(AionTrap(format!("child_not_pure {}", name)));
        }
        let mut child = Evaluator {
            program: self.program.clone(),
            store_name: store.to_string(),
            steps: 0,
            limit: budget as u64,
            caps: BTreeSet::new(),
            output: Vec::new(),
        };
        match child.run_def(store, &name, argvals) {
            Ok(v) => Ok(RValue::Adt("Ok".into(), vec![v])),
            Err(AionTrap(e)) if e == "__budget__" => {
                Ok(RValue::Adt("Err".into(), vec![RValue::Str("budget_exceeded".into())]))
            }
            Err(AionTrap(e)) => Ok(RValue::Adt("Err".into(), vec![RValue::Str(format!("trap:{}", e))])),
        }
    }

    fn match_pat(&mut self, p: &Pat, v: &RValue, b: &mut HashMap<String, RValue>) -> Result<bool, AionTrap> {
        Ok(match (p, v) {
            (Pat::Int(k), RValue::Int(x)) => k == x,
            (Pat::Float(k), RValue::Float(x)) => k == x,
            (Pat::Str(k), RValue::Str(x)) => k == x,
            (Pat::Bool(k), RValue::Bool(x)) => k == x,
            (Pat::Wild, _) => true,
            (Pat::Var(n), _) => {
                b.insert(n.clone(), v.clone());
                true
            }
            (Pat::Tuple(ps), RValue::Tuple(vs)) => {
                ps.len() == vs.len()
                    && ps
                        .iter()
                        .zip(vs.iter())
                        .all(|(sp, sv)| self.match_pat(sp, sv, b).unwrap_or(false))
            }
            (Pat::Constr(c, ps), RValue::Adt(tag, fs)) => {
                c == tag
                    && ps.len() == fs.len()
                    && ps
                        .iter()
                        .zip(fs.iter())
                        .all(|(sp, sv)| self.match_pat(sp, sv, b).unwrap_or(false))
            }
            _ => false,
        })
    }
}

trait AsInt {
    fn as_int(&self) -> Result<i64, AionTrap>;
    fn as_float(&self) -> Result<f64, AionTrap>;
    fn as_bool(&self) -> Result<bool, AionTrap>;
    fn as_str(&self) -> Result<String, AionTrap>;
    fn as_list(&self) -> Result<&Vec<RValue>, AionTrap>;
}

impl AsInt for RValue {
    fn as_int(&self) -> Result<i64, AionTrap> {
        if let RValue::Int(v) = self {
            Ok(*v)
        } else {
            Err(AionTrap("type_error".into()))
        }
    }
    fn as_float(&self) -> Result<f64, AionTrap> {
        if let RValue::Float(v) = self {
            Ok(*v)
        } else {
            Err(AionTrap("type_error".into()))
        }
    }
    fn as_bool(&self) -> Result<bool, AionTrap> {
        if let RValue::Bool(v) = self {
            Ok(*v)
        } else {
            Err(AionTrap("type_error".into()))
        }
    }
    fn as_str(&self) -> Result<String, AionTrap> {
        if let RValue::Str(v) = self {
            Ok(v.clone())
        } else {
            Err(AionTrap("type_error".into()))
        }
    }
    fn as_list(&self) -> Result<&Vec<RValue>, AionTrap> {
        if let RValue::List(v) = self {
            Ok(v)
        } else {
            Err(AionTrap("type_error".into()))
        }
    }
}
