// check.rs — typechecker HM + efectos≡capacidades (puerto fiel de typesys.py)
// Alcance v0.4-checker: módulos con anotaciones completas (los 29 del corpus);
// inferencia de defs sin anotación no portada (error estructurado).
use crate::*;
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::rc::Rc;

// ---------------------------------------------------------------- tipos con variables

#[derive(Clone, Debug, PartialEq)]
pub enum RTy {
    Int,
    Float,
    Bool,
    Str,
    Unit,
    Var(String),
    List(Rc<RTy>),
    Tuple(Vec<RTy>),
    Adt(String, Vec<RTy>),
    Fun(Vec<RTy>, Rc<RTy>, BTreeSet<String>),
}

pub type Subst = BTreeMap<String, RTy>;

pub fn prune(s: &Subst, t: &RTy) -> RTy {
    match t {
        RTy::Var(n) => {
            let mut cur = n.clone();
            let mut seen = std::collections::BTreeSet::new();
            loop {
                if seen.contains(&cur) {
                    panic!("ciclo de tipos");
                }
                seen.insert(cur.clone());
                match s.get(&cur) {
                    Some(RTy::Var(nx)) => cur = nx.clone(),
                    Some(other) => return prune(s, other),
                    None => return RTy::Var(cur),
                }
            }
        }
        RTy::List(e) => RTy::List(Rc::new(prune(s, e))),
        RTy::Tuple(items) => RTy::Tuple(items.iter().map(|x| prune(s, x)).collect()),
        RTy::Adt(n, args) => RTy::Adt(n.clone(), args.iter().map(|x| prune(s, x)).collect()),
        RTy::Fun(ps, r, e) => RTy::Fun(
            ps.iter().map(|x| prune(s, x)).collect(),
            Rc::new(prune(s, r)),
            e.clone(),
        ),
        other => other.clone(),
    }
}

pub fn show(t: &RTy) -> String {
    match t {
        RTy::Int => "i64".into(),
        RTy::Float => "f64".into(),
        RTy::Bool => "bool".into(),
        RTy::Str => "str".into(),
        RTy::Unit => "unit".into(),
        RTy::Var(n) => n.clone(),
        RTy::List(e) => format!("[{}]", show(e)),
        RTy::Tuple(items) => format!(
            "({})",
            items.iter().map(show).collect::<Vec<_>>().join(", ")
        ),
        RTy::Adt(n, args) => {
            if args.is_empty() {
                n.clone()
            } else {
                format!(
                    "{}<{}>",
                    n,
                    args.iter().map(show).collect::<Vec<_>>().join(", ")
                )
            }
        }
        RTy::Fun(ps, r, effs) => format!(
            "({}) -> {} &{{{}}}",
            ps.iter().map(show).collect::<Vec<_>>().join(", "),
            show(r),
            effs.iter().cloned().collect::<Vec<_>>().join(", ")
        ),
    }
}

pub fn unify(s: &mut Subst, a: &RTy, b: &RTy) -> Result<(), String> {
    let a = prune(s, a);
    let b = prune(s, b);
    if a == b {
        return Ok(());
    }
    match (a, b) {
        (RTy::Var(n), t) | (t, RTy::Var(n)) => {
            s.insert(n, t);
            Ok(())
        }
        (RTy::List(x), RTy::List(y)) => unify(s, &x, &y),
        (RTy::Tuple(xs), RTy::Tuple(ys)) if xs.len() == ys.len() => {
            for (x, y) in xs.iter().zip(ys.iter()) {
                unify(s, x, y)?;
            }
            Ok(())
        }
        (RTy::Adt(n1, xs), RTy::Adt(n2, ys)) if n1 == n2 && xs.len() == ys.len() => {
            for (x, y) in xs.iter().zip(ys.iter()) {
                unify(s, x, y)?;
            }
            Ok(())
        }
        (RTy::Fun(p1, r1, e1), RTy::Fun(p2, r2, e2))
            if p1.len() == p2.len() && e1 == e2 =>
        {
            for (x, y) in p1.iter().zip(p2.iter()) {
                unify(s, x, y)?;
            }
            unify(s, &r1, &r2)
        }
        (x, y) => Err(format!("los tipos no unifican: {} ~ {}", show(&x), show(&y))),
    }
}

#[derive(Clone, Debug)]
pub struct Scheme {
    pub qvars: BTreeSet<String>,
    pub ty: RTy,
}

pub fn instantiate(s: &mut Subst, sch: &Scheme, counter: &mut u32) -> RTy {
    if sch.qvars.is_empty() {
        return sch.ty.clone();
    }
    let m: BTreeMap<String, RTy> = sch
        .qvars
        .iter()
        .map(|q| {
            *counter += 1;
            (q.clone(), RTy::Var(format!("t{}", counter)))
        })
        .collect();
    fn go(t: &RTy, m: &BTreeMap<String, RTy>) -> RTy {
        match t {
            RTy::Var(n) => m.get(n).cloned().unwrap_or_else(|| t.clone()),
            RTy::List(e) => RTy::List(Rc::new(go(e, m))),
            RTy::Tuple(items) => RTy::Tuple(items.iter().map(|x| go(x, m)).collect()),
            RTy::Adt(n, args) => RTy::Adt(n.clone(), args.iter().map(|x| go(x, m)).collect()),
            RTy::Fun(ps, r, e) => RTy::Fun(
                ps.iter().map(|x| go(x, m)).collect(),
                Rc::new(go(r, m)),
                e.clone(),
            ),
            other => other.clone(),
        }
    }
    go(&sch.ty, &m)
}

pub fn ty_b(t: &RTy, ren: &mut BTreeMap<String, String>) -> Cbor {
    match t {
        RTy::Int => Cbor::Array(vec![Cbor::Int(0)]),
        RTy::Float => Cbor::Array(vec![Cbor::Int(1)]),
        RTy::Bool => Cbor::Array(vec![Cbor::Int(2)]),
        RTy::Str => Cbor::Array(vec![Cbor::Int(3)]),
        RTy::Unit => Cbor::Array(vec![Cbor::Int(4)]),
        RTy::Var(n) => {
            let idx = ren.len();
            let canon = ren
                .entry(n.clone())
                .or_insert_with(|| ((b'a' + idx as u8) as char).to_string());
            Cbor::Array(vec![Cbor::Int(5), Cbor::Str(canon.clone())])
        }
        RTy::List(e) => Cbor::Array(vec![Cbor::Int(6), ty_b(e, ren)]),
        RTy::Tuple(items) => Cbor::Array(vec![
            Cbor::Int(7),
            Cbor::Array(items.iter().map(|x| ty_b(x, ren)).collect()),
        ]),
        RTy::Adt(n, args) => Cbor::Array(vec![
            Cbor::Int(8),
            Cbor::Str(n.clone()),
            Cbor::Array(args.iter().map(|x| ty_b(x, ren)).collect()),
        ]),
        RTy::Fun(ps, ret, effs) => Cbor::Array(vec![
            Cbor::Int(9),
            Cbor::Array(ps.iter().map(|x| ty_b(x, ren)).collect()),
            ty_b(ret, ren),
            Cbor::Array(effs.iter().map(|e| Cbor::Str(e.clone())).collect()),
        ]),
    }
}

pub fn free_tvars(t: &RTy) -> BTreeSet<String> {
    match t {
        RTy::Var(n) => BTreeSet::from([n.clone()]),
        RTy::List(e) => free_tvars(e),
        RTy::Tuple(items) | RTy::Adt(_, items) => {
            let mut out = BTreeSet::new();
            for x in items {
                out.extend(free_tvars(x));
            }
            out
        }
        RTy::Fun(ps, r, _) => {
            let mut out = BTreeSet::new();
            for x in ps {
                out.extend(free_tvars(x));
            }
            out.extend(free_tvars(r));
            out
        }
        _ => BTreeSet::new(),
    }
}

// ---------------------------------------------------------------- contexto

#[derive(Clone, Debug)]
pub struct CtorSig {
    pub qvars: BTreeSet<String>,
    pub args: Vec<RTy>,
    pub ret: RTy,
}

pub struct Ctx {
    pub modname: String,
    pub ctors: HashMap<String, CtorSig>,
    pub adts: HashMap<String, usize>,
    pub def_types: HashMap<String, Scheme>,
}

static NOEFF: &[&str] = &[];

fn is_value(t: &Term) -> bool {
    match t {
        Term::Int(_) | Term::Float(_) | Term::Str(_) | Term::Bool(_) | Term::Unit
        | Term::Var(_) | Term::Lambda(_, _) | Term::Pos(_) | Term::Hash(_) => true,
        Term::Tuple(xs) | Term::List(xs) => xs.iter().all(is_value),
        _ => false,
    }
}

// ámbitos: lista inmutable de mapas (compartida con Rc)
#[derive(Clone)]
pub struct Env {
    pub scopes: Vec<Rc<HashMap<String, Scheme>>>,
    pub pos: HashMap<u32, RTy>,
}

impl Env {
    pub fn new() -> Self {
        Env {
            scopes: vec![Rc::new(HashMap::new())],
            pos: HashMap::new(),
        }
    }
    fn child(&self) -> Self {
        let mut sc = self.scopes.clone();
        sc.push(Rc::new(HashMap::new()));
        Env {
            scopes: sc,
            pos: self.pos.clone(),
        }
    }
    fn bind(&mut self, name: &str, sch: Scheme) {
        let last = self.scopes.last().unwrap();
        let mut m: HashMap<String, Scheme> = (**last).clone();
        m.insert(name.to_string(), sch);
        *self.scopes.last_mut().unwrap() = Rc::new(m);
    }
    fn lookup(&self, name: &str) -> Option<Scheme> {
        for sc in self.scopes.iter().rev() {
            if let Some(s) = sc.get(name) {
                return Some(s.clone());
            }
        }
        None
    }
    fn ftv(&self, s: &Subst) -> BTreeSet<String> {
        let mut out = BTreeSet::new();
        for sc in &self.scopes {
            for sch in sc.values() {
                out.extend(free_tvars(&prune(s, &sch.ty)));
            }
        }
        for v in self.pos.values() {
            out.extend(free_tvars(&prune(s, v)));
        }
        out
    }
}

fn counter_fresh(counter: &mut u32) -> RTy {
    *counter += 1;
    RTy::Var(format!("t{}", counter))
}

// ---------------------------------------------------------------- inferencia

pub struct Checker {
    pub subst: Subst,
    pub ctx: Ctx,
    pub counter: u32,
}

impl Checker {
    fn fresh(&mut self) -> RTy {
        counter_fresh(&mut self.counter)
    }

    pub fn infer(&mut self, t: &Term, env: &Env) -> Result<(RTy, BTreeSet<String>), String> {
        match t {
            Term::Int(_) => Ok((RTy::Int, BTreeSet::new())),
            Term::Float(_) => Ok((RTy::Float, BTreeSet::new())),
            Term::Str(_) => Ok((RTy::Str, BTreeSet::new())),
            Term::Bool(_) => Ok((RTy::Bool, BTreeSet::new())),
            Term::Unit => Ok((RTy::Unit, BTreeSet::new())),
            Term::Pos(n) => env
                .pos
                .get(n)
                .cloned()
                .map(|ty| (ty, BTreeSet::new()))
                .ok_or_else(|| format!("${} fuera de rango", n)),
            Term::Hash(_) => Err("hash refs no soportadas en el checker Rust v0.4".into()),
            Term::Var(name) => {
                if let Some(sch) = env.lookup(name) {
                    let ty = instantiate(&mut self.subst, &sch, &mut self.counter);
                    Ok((ty, BTreeSet::new()))
                } else if let Some(c) = self.ctx.ctors.get(name) {
                    if !c.args.is_empty() {
                        return Err(format!("el constructor {} requiere argumentos", name));
                    }
                    let ty = instantiate(
                        &mut self.subst,
                        &Scheme {
                            qvars: c.qvars.clone(),
                            ty: c.ret.clone(),
                        },
                        &mut self.counter,
                    );
                    Ok((ty, BTreeSet::new()))
                } else if self.ctx.def_types.contains_key(name) {
                    Err(format!("la función {} no es un valor en v0.1", name))
                } else {
                    Err(format!("identificador desconocido: {}", name))
                }
            }
            Term::Tuple(items) => {
                let mut ts = Vec::new();
                let mut efs = BTreeSet::new();
                for x in items {
                    let (tx, ex) = self.infer(x, env)?;
                    ts.push(tx);
                    efs.extend(ex);
                }
                Ok((RTy::Tuple(ts), efs))
            }
            Term::List(items) => {
                let elem = self.fresh();
                let mut efs = BTreeSet::new();
                for x in items {
                    let (tx, ex) = self.infer(x, env)?;
                    unify(&mut self.subst, &elem, &tx)?;
                    efs.extend(ex);
                }
                Ok((RTy::List(Rc::new(prune(&self.subst, &elem))), efs))
            }
            Term::Call(f, args) => self.infer_call(t, env),
            Term::Lambda(ps, body) => {
                let mut env2 = env.child();
                env2.pos = HashMap::new();
                let mut ptys = Vec::new();
                for p in ps {
                    let tv = self.fresh();
                    env2.bind(p, Scheme {
                        qvars: BTreeSet::new(),
                        ty: tv.clone(),
                    });
                    env2.pos.insert((ptys.len() + 1) as u32, tv.clone());
                    ptys.push(tv);
                }
                let (bt, be) = self.infer(body, &env2)?;
                let params = ptys.iter().map(|x| prune(&self.subst, x)).collect();
                Ok((
                    RTy::Fun(params, Rc::new(prune(&self.subst, &bt)), be),
                    BTreeSet::new(),
                ))
            }
            Term::Let(n, init, body) => {
                let (it, ie) = self.infer(init, env)?;
                let it = prune(&self.subst, &it);
                let mut env2 = env.child();
                if is_value(init) {
                    let qv: BTreeSet<String> = free_tvars(&it)
                        .difference(&env2.ftv(&self.subst))
                        .cloned()
                        .collect();
                    env2.bind(n, Scheme { qvars: qv, ty: it });
                } else {
                    env2.bind(n, Scheme {
                        qvars: BTreeSet::new(),
                        ty: it,
                    });
                }
                let (bt, be) = self.infer(body, &env2)?;
                let mut efs = ie;
                efs.extend(be);
                Ok((prune(&self.subst, &bt), efs))
            }
            Term::If(c, a, b) => {
                let (ct, ce) = self.infer(c, env)?;
                unify(&mut self.subst, &RTy::Bool, &ct)?;
                let (tt, te) = self.infer(a, env)?;
                let (et, ee) = self.infer(b, env)?;
                unify(&mut self.subst, &tt, &et)?;
                let mut efs = ce;
                efs.extend(te);
                efs.extend(ee);
                Ok((prune(&self.subst, &tt), efs))
            }
            Term::Match(scrut, cases) => {
                let (st, se) = self.infer(scrut, env)?;
                let res = self.fresh();
                let mut efs = se;
                for (p, body) in cases {
                    let mut env2 = env.child();
                    self.infer_pat(p, &st, &mut env2)?;
                    let (bt, be) = self.infer(body, &env2)?;
                    unify(&mut self.subst, &res, &bt)?;
                    efs.extend(be);
                }
                Ok((prune(&self.subst, &res), efs))
            }
            Term::Bin(op, l, r) => {
                let (lt, le) = self.infer(l, env)?;
                let (rt, re) = self.infer(r, env)?;
                let mut efs = le;
                efs.extend(re);
                match op.as_str() {
                    "+" | "-" | "*" | "/" => {
                        unify(&mut self.subst, &RTy::Int, &lt)?;
                        unify(&mut self.subst, &RTy::Int, &rt)?;
                        Ok((RTy::Int, efs))
                    }
                    "<" | ">" | "<=" | ">=" => {
                        unify(&mut self.subst, &RTy::Int, &lt)?;
                        unify(&mut self.subst, &RTy::Int, &rt)?;
                        Ok((RTy::Bool, efs))
                    }
                    "==" | "!=" => {
                        unify(&mut self.subst, &lt, &rt)?;
                        Ok((RTy::Bool, efs))
                    }
                    "&&" | "||" => {
                        unify(&mut self.subst, &RTy::Bool, &lt)?;
                        unify(&mut self.subst, &RTy::Bool, &rt)?;
                        Ok((RTy::Bool, efs))
                    }
                    o => Err(format!("operador desconocido {}", o)),
                }
            }
            Term::Un(_, e) => {
                let (et, ee) = self.infer(e, env)?;
                unify(&mut self.subst, &RTy::Int, &et)?;
                Ok((RTy::Int, ee))
            }
        }
    }

    fn infer_call(&mut self, t: &Term, env: &Env) -> Result<(RTy, BTreeSet<String>), String> {
        let (f, args) = match t {
            Term::Call(f, args) => (f, args),
            _ => unreachable!(),
        };
        let mut argts = Vec::new();
        let mut efs = BTreeSet::new();
        for a in args {
            let (at, ae) = self.infer(a, env)?;
            argts.push(at);
            efs.extend(ae);
        }
        let (ft, ce) = match &**f {
            Term::Var(name) => {
                if let Some(sch) = env.lookup(name) {
                    (
                        instantiate(&mut self.subst, &sch, &mut self.counter),
                        BTreeSet::new(),
                    )
                } else if let Some(c) = self.ctx.ctors.get(name) {
                    if c.args.len() != argts.len() {
                        return Err(format!(
                            "{} espera {} argumentos, recibió {}",
                            name,
                            c.args.len(),
                            argts.len()
                        ));
                    }
                    let ft = instantiate(
                        &mut self.subst,
                        &Scheme {
                            qvars: c.qvars.clone(),
                            ty: RTy::Fun(
                                c.args.clone(),
                                Rc::new(c.ret.clone()),
                                BTreeSet::new(),
                            ),
                        },
                        &mut self.counter,
                    );
                    (ft, BTreeSet::new())
                } else if let Some(sch) = self.ctx.def_types.get(name) {
                    let ft = instantiate(&mut self.subst, sch, &mut self.counter);
                    let ce = ft_effs(&ft);
                    (ft, ce)
                } else {
                    return Err(format!("función desconocida en llamada: {}", name));
                }
            }
            Term::Hash(_) => {
                return Err("hash refs no soportadas en el checker Rust v0.4".into())
            }
            other => {
                let (ft, _ce) = self.infer(other, env)?;
                (ft, BTreeSet::new())
            }
        };
        let ft = prune(&self.subst, &ft);
        let (params, ret, ce2) = match &ft {
            RTy::Fun(ps, r, e) => (ps.clone(), (**r).clone(), e.clone()),
            _ => return Err("el objetivo no es una función".into()),
        };
        if params.len() != argts.len() {
            return Err(format!(
                "espera {} argumentos, recibió {}",
                params.len(),
                argts.len()
            ));
        }
        for (pt, at) in params.iter().zip(argts.iter()) {
            unify(&mut self.subst, pt, at)?;
        }
        let mut efs = efs;
        efs.extend(ce);
        efs.extend(ce2);
        Ok((ret, efs))
    }

    fn infer_pat(&mut self, p: &Pat, scrut: &RTy, env: &mut Env) -> Result<(), String> {
        match p {
            Pat::Int(_) => {
                unify(&mut self.subst, &RTy::Int, scrut)
            }
            Pat::Float(_) => unify(&mut self.subst, &RTy::Float, scrut),
            Pat::Str(_) => unify(&mut self.subst, &RTy::Str, scrut),
            Pat::Bool(_) => unify(&mut self.subst, &RTy::Bool, scrut),
            Pat::Wild => Ok(()),
            Pat::Var(n) => {
                let t = prune(&self.subst, scrut);
                env.bind(n, Scheme {
                    qvars: BTreeSet::new(),
                    ty: t,
                });
                Ok(())
            }
            Pat::Tuple(ps) => {
                let elems: Vec<RTy> = (0..ps.len()).map(|_| self.fresh()).collect();
                unify(&mut self.subst, scrut, &RTy::Tuple(elems.clone()))?;
                for (sub, e) in ps.iter().zip(elems.iter()) {
                    self.infer_pat(sub, e, env)?;
                }
                Ok(())
            }
            Pat::Constr(cname, ps) => {
                let sig = self
                    .ctx
                    .ctors
                    .get(cname)
                    .ok_or_else(|| format!("constructor desconocido en patrón: {}", cname))?
                    .clone();
                if sig.args.len() != ps.len() {
                    return Err(format!(
                        "el patrón {} espera {} componentes",
                        cname,
                        sig.args.len()
                    ));
                }
                let ft = instantiate(
                    &mut self.subst,
                    &Scheme {
                        qvars: sig.qvars.clone(),
                        ty: RTy::Fun(sig.args.clone(), Rc::new(sig.ret.clone()), BTreeSet::new()),
                    },
                    &mut self.counter,
                );
                let ft = prune(&self.subst, &ft);
                let (params, ret, _) = match &ft {
                    RTy::Fun(ps, r, e) => (ps.clone(), (**r).clone(), e.clone()),
                    _ => unreachable!(),
                };
                unify(&mut self.subst, &ret, scrut)?;
                for (sub, at) in ps.iter().zip(params.iter()) {
                    self.infer_pat(sub, at, env)?;
                }
                Ok(())
            }
        }
    }
}

pub fn ft_effs(ft: &RTy) -> BTreeSet<String> {
    match ft {
        RTy::Fun(_, _, e) => e.clone(),
        _ => BTreeSet::new(),
    }
}
