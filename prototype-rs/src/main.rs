// proto-rs v0.4 — segunda implementación independiente del núcleo AION
// (CBOR canónico + lexer + parser + impresor canónico + hashes).
//
// Verificación diferencial contra la implementación de referencia (Python):
// mismo T canónico byte-a-byte y mismos hashes SHA-256 sobre todo el corpus.
// Es el ensayo del criterio de conformance de FASE 8 (implementaciones
// independientes que acuerdan sin compartir código).

use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::fmt::Write as _;
use std::path::Path;
use std::rc::Rc;

mod check;
mod interp;
use check::Checker;
use interp::{Evaluator, Program, RValue};

impl Ty {
    pub fn fun_params(&self) -> &[Ty] {
        match self {
            Ty::Fun(ps, _, _) => ps,
            _ => panic!("no es función"),
        }
    }
    pub fn fun_ret(&self) -> &Ty {
        match self {
            Ty::Fun(_, r, _) => r,
            _ => panic!("no es función"),
        }
    }
    pub fn fun_effs(&self) -> &[String] {
        match self {
            Ty::Fun(_, _, e) => e,
            _ => panic!("no es función"),
        }
    }
}

// ============================================================ CBOR canónico

#[derive(Clone, Debug)]
pub enum Cbor {
    Bool(bool),
    Null,
    Int(i64),
    Float(f64),
    Bytes(Vec<u8>),
    Str(String),
    Array(Vec<Cbor>),
    Map(Vec<(Cbor, Cbor)>),
}

fn head(major: u8, val: u64) -> Vec<u8> {
    if val < 24 {
        vec![(major << 5) | val as u8]
    } else if val < 0x100 {
        vec![(major << 5) | 24, val as u8]
    } else if val < 0x10000 {
        vec![(major << 5) | 25]
            .into_iter()
            .chain((val as u16).to_be_bytes())
            .collect()
    } else if val < 0x1_0000_0000 {
        vec![(major << 5) | 26]
            .into_iter()
            .chain((val as u32).to_be_bytes())
            .collect()
    } else {
        vec![(major << 5) | 27]
            .into_iter()
            .chain(val.to_be_bytes())
            .collect()
    }
}

pub fn encode(o: &Cbor) -> Vec<u8> {
    match o {
        Cbor::Bool(true) => vec![0xf5],
        Cbor::Bool(false) => vec![0xf4],
        Cbor::Null => vec![0xf6],
        Cbor::Int(i) => {
            if *i >= 0 {
                head(0, *i as u64)
            } else {
                head(1, (-i - 1) as u64)
            }
        }
        Cbor::Float(f) => {
            if f.is_nan() {
                panic!("NaN prohibido en AION-B canónico");
            }
            let mut out = vec![0xfb];
            out.extend_from_slice(&f.to_be_bytes());
            out
        }
        Cbor::Bytes(b) => {
            let mut out = head(2, b.len() as u64);
            out.extend_from_slice(b);
            out
        }
        Cbor::Str(s) => {
            let b = s.as_bytes();
            let mut out = head(3, b.len() as u64);
            out.extend_from_slice(b);
            out
        }
        Cbor::Array(items) => {
            let mut out = head(4, items.len() as u64);
            for it in items {
                out.extend(encode(it));
            }
            out
        }
        Cbor::Map(pairs) => {
            let mut enc: Vec<(Vec<u8>, Vec<u8>)> =
                pairs.iter().map(|(k, v)| (encode(k), encode(v))).collect();
            enc.sort();
            let mut out = head(5, enc.len() as u64);
            for (k, v) in enc {
                out.extend(k);
                out.extend(v);
            }
            out
        }
    }
}

// ============================================================ AST (S)

#[derive(Clone, Debug, PartialEq)]
pub enum Ty {
    Int,
    Float,
    Bool,
    Str,
    Unit,
    Var(String),
    List(Box<Ty>),
    Tuple(Vec<Ty>),
    Adt(String, Vec<Ty>),
    Fun(Vec<Ty>, Box<Ty>, Vec<String>), // params, ret, efectos (orden canónico: sorted)
}

#[derive(Clone, Debug, PartialEq)]
pub enum Term {
    Int(i64),
    Float(f64),
    Str(String),
    Bool(bool),
    Unit,
    Var(String),
    Tuple(Vec<Term>),
    List(Vec<Term>),
    Call(Box<Term>, Vec<Term>),
    Lambda(Vec<String>, Box<Term>),
    Let(String, Box<Term>, Box<Term>),
    If(Box<Term>, Box<Term>, Box<Term>),
    Match(Box<Term>, Vec<(Pat, Term)>),
    Bin(String, Box<Term>, Box<Term>),
    Un(String, Box<Term>),
    Pos(u32),
    Hash(String),
}

#[derive(Clone, Debug, PartialEq)]
pub enum Pat {
    Int(i64),
    Float(f64),
    Str(String),
    Bool(bool),
    Wild,
    Var(String),
    Constr(String, Vec<Pat>),
    Tuple(Vec<Pat>),
}

#[derive(Clone, Debug, PartialEq)]
pub struct Import {
    pub module: String,
    pub ver: Option<i64>,
    pub names: Vec<String>,
    pub hash: Option<String>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct TypeDecl {
    pub name: String,
    pub tparams: Vec<String>,
    pub variants: Vec<(String, Vec<Ty>)>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Def {
    pub name: String,
    pub ttype: Ty, // TFun resuelto (anotado); el canónico siempre imprime anotación
    pub body: Term,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Module {
    pub lang: i64,
    pub name: String,
    pub ver: Option<i64>,
    pub imports: Vec<Import>,
    pub caps: Vec<String>,
    pub meta: Vec<MetaVal>,
    pub types: Vec<TypeDecl>,
    pub defs: Vec<Def>,
}

#[derive(Clone, Debug, PartialEq)]
pub enum MetaVal {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(String),
    List(Vec<MetaVal>),
    Dict(Vec<(String, MetaVal)>),
}

// ============================================================ Lexer

#[derive(Clone, Debug, PartialEq)]
pub enum Tok {
    Header,
    Int(i64),
    Float(f64),
    Str(String),
    Name(String),
    At(String),
    HashRef(String),
    PosRef(u32),
    Dedup(String),
    Kw(String),
    Op(String),
    Eof,
}

fn lex(src: &str) -> Result<Vec<Tok>, String> {
    let b: Vec<char> = src.chars().collect();
    let mut i = 0;
    let n = b.len();
    let mut out = Vec::new();
    let is_name_start = |c: char| c.is_ascii_alphabetic() || c == '_';
    let is_name = |c: char| c.is_ascii_alphanumeric() || c == '_' || c == '/';
    while i < n {
        let c = b[i];
        if c.is_whitespace() {
            i += 1;
            continue;
        }
        if c == '#' {
            let rest: String = b[i + 1..].iter().take_while(|c| c.is_ascii_hexdigit()).collect();
            if b[i..].starts_with(&['#', 'a', 'i', 'o', 'n']) {
                out.push(Tok::Header);
                i += 5;
                continue;
            }
            if rest.len() >= 8 && rest.len() <= 64 {
                i += 1 + rest.len();
                out.push(Tok::HashRef(rest));
                continue;
            }
            return Err(format!("hash inválido en offset {}", i));
        }
        if c == '$' {
            let digits: String = b[i + 1..].iter().take_while(|c| c.is_ascii_digit()).collect();
            if digits.is_empty() {
                return Err(format!("$ sin número en {}", i));
            }
            i += 1 + digits.len();
            out.push(Tok::PosRef(digits.parse().unwrap()));
            continue;
        }
        if c == '%' {
            let digits: String = b[i + 1..].iter().take_while(|c| c.is_ascii_digit()).collect();
            if digits.is_empty() {
                return Err(format!("% sin número en {}", i));
            }
            i += 1 + digits.len();
            out.push(Tok::Dedup(format!("%{}", digits)));
            continue;
        }
        if c == '@' {
            let w: String = b[i + 1..].iter().take_while(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || **c == '_').collect();
            if w.is_empty() {
                return Err(format!("@ vacío en {}", i));
            }
            i += 1 + w.len();
            out.push(Tok::At(w));
            continue;
        }
        if c.is_ascii_digit() {
            let digits: String = b[i..].iter().take_while(|c| c.is_ascii_digit()).collect();
            // FLOAT: \d+\.\d+
            if i + digits.len() < n && b[i + digits.len()] == '.' {
                let after: String = b[i + digits.len() + 1..]
                    .iter()
                    .take_while(|c| c.is_ascii_digit())
                    .collect();
                if !after.is_empty() {
                    let text: String = format!("{}.{}", digits, after);
                    out.push(Tok::Float(text.parse().unwrap()));
                    i += digits.len() + 1 + after.len();
                    continue;
                }
            }
            out.push(Tok::Int(digits.parse().unwrap()));
            i += digits.len();
            continue;
        }
        if c == '"' {
            let mut j = i + 1;
            let mut val = String::new();
            loop {
                if j >= n {
                    return Err("string sin cerrar".into());
                }
                if b[j] == '"' {
                    break;
                }
                if b[j] == '\\' {
                    if j + 1 >= n {
                        return Err("escape incompleto".into());
                    }
                    match b[j + 1] {
                        'n' => val.push('\n'),
                        't' => val.push('\t'),
                        '"' => val.push('"'),
                        '\\' => val.push('\\'),
                        other => val.push(other),
                    }
                    j += 2;
                } else {
                    val.push(b[j]);
                    j += 1;
                }
            }
            out.push(Tok::Str(val));
            i = j + 1;
            continue;
        }
        if is_name_start(c) {
            let w: String = b[i..].iter().take_while(|c| is_name(**c)).collect();
            i += w.len();
            const KW: &[&str] = &[
                "fn", "typ", "let", "in", "if", "then", "else", "match", "case", "true", "false",
            ];
            if KW.contains(&w.as_str()) {
                out.push(Tok::Kw(w));
            } else {
                out.push(Tok::Name(w));
            }
            continue;
        }
        // operadores (los largos primero)
        let two: String = b[i..].iter().take(2).collect();
        let two_op = [
            "->", "&&", "||", "==", "!=", "<=", ">=",
        ]
        .iter()
        .find(|o| **o == two);
        if let Some(op) = two_op {
            out.push(Tok::Op(op.to_string()));
            i += 2;
            continue;
        }
        let one = c.to_string();
        if ["<", ">", "+", "-", "*", "/", "&", "|", "=", ",", ":", "(", ")", "[", "]", "{", "}"]
            .contains(&one.as_str())
        {
            out.push(Tok::Op(one));
            i += 1;
            continue;
        }
        return Err(format!("carácter ilegal {:?} en offset {}", c, i));
    }
    out.push(Tok::Eof);
    Ok(out)
}

// ============================================================ Parser

struct P {
    toks: Vec<Tok>,
    i: usize,
}

impl P {
    fn peek(&self) -> &Tok {
        &self.toks[self.i.min(self.toks.len() - 1)]
    }
    fn next(&mut self) -> Tok {
        let t = self.toks[self.i.min(self.toks.len() - 1)].clone();
        self.i += 1;
        t
    }
    fn expect_op(&mut self, val: &str) -> Result<(), String> {
        match self.next() {
            Tok::Op(v) if v == val => Ok(()),
            t => Err(format!("se esperaba {:?}, llegó {:?}", val, t)),
        }
    }
    fn expect_kw(&mut self, val: &str) -> Result<(), String> {
        match self.next() {
            Tok::Kw(v) if v == val => Ok(()),
            t => Err(format!("se esperaba kw {:?}, llegó {:?}", val, t)),
        }
    }
    fn accept_op(&mut self, val: &str) -> bool {
        if let Tok::Op(v) = self.peek() {
            if v == val {
                self.next();
                return true;
            }
        }
        false
    }
    fn op_prec(op: &str) -> Option<u8> {
        Some(match op {
            "||" => 1,
            "&&" => 2,
            "==" | "!=" => 3,
            "<" | ">" | "<=" | ">=" => 4,
            "+" | "-" => 5,
            "*" | "/" => 6,
            _ => return None,
        })
    }

    fn type_(&mut self, paren: bool) -> Result<Ty, String> {
        let t = self.peek().clone();
        if let Tok::Op(v) = &t {
            if v == "(" {
                self.next();
                if self.accept_op(")") {
                    // "()" → unit; si viene "->" es función de 0 params
                    if self.accept_op("->") {
                        let ret = self.type_(true)?;
                        let effs = if matches!(self.peek(), Tok::Op(v) if v == "&") {
                            self.eff_set()?
                        } else {
                            Vec::new()
                        };
                        return Ok(Ty::Fun(vec![], Box::new(ret), effs));
                    }
                    return Ok(Ty::Unit);
                }
                let mut items = vec![self.type_(false)?];
                while self.accept_op(",") {
                    items.push(self.type_(false)?);
                }
                self.expect_op(")")?;
                if self.accept_op("->") {
                    let ret = self.type_(true)?;
                    let effs = if matches!(self.peek(), Tok::Op(v) if v == "&") {
                        self.eff_set()?
                    } else {
                        Vec::new()
                    };
                    return Ok(Ty::Fun(items, Box::new(ret), effs));
                }
                return Ok(if items.len() == 1 {
                    items.pop().unwrap()
                } else {
                    Ty::Tuple(items)
                });
            }
            if v == "[" {
                self.next();
                let e = self.type_(false)?;
                self.expect_op("]")?;
                return Ok(Ty::List(Box::new(e)));
            }
        }
        let name = match self.next() {
            Tok::Name(n) => n,
            t => return Err(format!("tipo inesperado: {:?}", t)),
        };
        if name.contains('/') {
            return Err(format!("tipo con '/' no válido: {:?}", name));
        }
        let mut args = Vec::new();
        if self.accept_op("<") {
            args.push(self.type_(false)?);
            while self.accept_op(",") {
                args.push(self.type_(false)?);
            }
            self.expect_op(">")?;
        }
        Ok(match (&name[..], args.is_empty()) {
            ("i64", true) => Ty::Int,
            ("f64", true) => Ty::Float,
            ("bool", true) => Ty::Bool,
            ("str", true) => Ty::Str,
            ("unit", true) => Ty::Unit,
            _ => Ty::Adt(name, args),
        })
    }

    fn eff_set(&mut self) -> Result<Vec<String>, String> {
        self.expect_op("&")?;
        self.expect_op("{")?;
        let mut effs = Vec::new();
        while !self.accept_op("}") {
            match self.next() {
                Tok::Name(n) => effs.push(n),
                t => return Err(format!("efecto inesperado: {:?}", t)),
            }
            self.accept_op(",");
        }
        effs.sort();
        Ok(effs)
    }

    fn fn_type(&mut self) -> Result<Ty, String> {
        let t = self.type_(false)?;
        match t {
            Ty::Fun(_, _, _) => Ok(t),
            _ => Err("la anotación de fn debe ser un tipo función".into()),
        }
    }

    // ---- expresiones
    fn expr(&mut self) -> Result<Term, String> {
        let t = self.peek().clone();
        if let Tok::Kw(k) = &t {
            match k.as_str() {
                "let" => {
                    self.next();
                    let name = match self.next() {
                        Tok::Name(s) => s,
                        Tok::Dedup(s) => s,
                        t => return Err(format!("ligadura inválida: {:?}", t)),
                    };
                    self.expect_op("=")?;
                    let init = self.expr()?;
                    self.expect_kw("in")?;
                    let body = self.expr()?;
                    return Ok(Term::Let(name, Box::new(init), Box::new(body)));
                }
                "if" => {
                    self.next();
                    let c = self.expr()?;
                    self.expect_op("{")?;
                    let th = self.expr()?;
                    self.expect_op("}")?;
                    self.expect_kw("else")?;
                    self.expect_op("{")?;
                    let e = self.expr()?;
                    self.expect_op("}")?;
                    return Ok(Term::If(Box::new(c), Box::new(th), Box::new(e)));
                }
                "match" => {
                    self.next();
                    let scrut = self.expr()?;
                    self.expect_op("{")?;
                    let mut cases = Vec::new();
                    loop {
                        self.expect_kw("case")?;
                        let p = self.pat()?;
                        self.expect_op("->")?;
                        let e = self.expr()?;
                        cases.push((p, e));
                        if !self.accept_op(",") {
                            break;
                        }
                    }
                    self.expect_op("}")?;
                    return Ok(Term::Match(Box::new(scrut), cases));
                }
                _ => {}
            }
        }
        self.expr_bin(1)
    }

    fn expr_unary(&mut self) -> Result<Term, String> {
        if let Tok::Op(v) = self.peek() {
            if v == "-" {
                self.next();
                let operand = self.expr_unary()?;
                return Ok(match operand {
                    Term::Int(k) => Term::Int(-k),
                    Term::Float(k) => Term::Float(-k),
                    other => Term::Un("-".into(), Box::new(other)),
                });
            }
        }
        self.postfix()
    }

    fn expr_bin(&mut self, minp: u8) -> Result<Term, String> {
        let mut l = self.expr_unary()?;
        loop {
            let (op, p) = match self.peek() {
                Tok::Op(v) => match Self::op_prec(v) {
                    Some(p) if p >= minp => (v.clone(), p),
                    _ => return Ok(l),
                },
                Tok::Kw(k) if k == "and" || k == "or" => {
                    let op = if k == "and" { "&&" } else { "||" };
                    (op.to_string(), 2u8)
                }
                _ => return Ok(l),
            };
            if p < minp {
                return Ok(l);
            }
            self.next();
            let r = self.expr_bin(p + 1)?;
            l = Term::Bin(op, Box::new(l), Box::new(r));
        }
    }

    fn postfix(&mut self) -> Result<Term, String> {
        let mut e = self.atom()?;
        while let Tok::Op(v) = self.peek() {
            if v != "(" {
                break;
            }
            self.next();
            let mut args = Vec::new();
            if !self.accept_op(")") {
                args.push(self.expr()?);
                while self.accept_op(",") {
                    args.push(self.expr()?);
                }
                self.expect_op(")")?;
            }
            e = Term::Call(Box::new(e), args);
        }
        Ok(e)
    }

    fn try_lambda(&mut self) -> Option<Term> {
        let save = self.i;
        let mut params = Vec::new();
        let ok = matches!(self.peek(), Tok::Name(_));
        let mut ok = ok;
        if ok {
            if let Tok::Name(n) = self.next() {
                params.push(n);
            }
            while self.accept_op(",") {
                match self.peek() {
                    Tok::Name(n) => {
                        params.push(n.clone());
                        self.next();
                    }
                    _ => {
                        ok = false;
                        break;
                    }
                }
            }
            if ok && self.accept_op(")") && self.accept_op("->") {
                if let Ok(body) = self.expr() {
                    return Some(Term::Lambda(params, Box::new(body)));
                }
            }
        }
        self.i = save;
        None
    }

    fn atom(&mut self) -> Result<Term, String> {
        let t = self.next();
        match t {
            Tok::Int(v) => Ok(Term::Int(v)),
            Tok::Float(v) => Ok(Term::Float(v)),
            Tok::Str(s) => Ok(Term::Str(s)),
            Tok::HashRef(h) => Ok(Term::Hash(h)),
            Tok::PosRef(n) => Ok(Term::Pos(n)),
            Tok::Dedup(s) => Ok(Term::Var(s)),
            Tok::Kw(k) if k == "true" => Ok(Term::Bool(true)),
            Tok::Kw(k) if k == "false" => Ok(Term::Bool(false)),
            Tok::Name(n) => Ok(Term::Var(n)),
            Tok::Op(v) if v == "(" => {
                if let Some(lam) = self.try_lambda() {
                    return Ok(lam);
                }
                if self.accept_op(")") {
                    return Ok(Term::Unit);
                }
                let mut items = vec![self.expr()?];
                while self.accept_op(",") {
                    items.push(self.expr()?);
                }
                self.expect_op(")")?;
                Ok(if items.len() == 1 {
                    items.pop().unwrap()
                } else {
                    Term::Tuple(items)
                })
            }
            Tok::Op(v) if v == "[" => {
                let mut items = Vec::new();
                if !self.accept_op("]") {
                    items.push(self.expr()?);
                    while self.accept_op(",") {
                        items.push(self.expr()?);
                    }
                    self.expect_op("]")?;
                }
                Ok(Term::List(items))
            }
            t => Err(format!("expresión inesperada: {:?}", t)),
        }
    }

    fn pat(&mut self) -> Result<Pat, String> {
        if let Tok::Op(v) = self.peek() {
            if v == "-" {
                self.next();
                match self.next() {
                    Tok::Int(k) => return Ok(Pat::Int(-k)),
                    Tok::Float(k) => return Ok(Pat::Float(-k)),
                    t => return Err(format!("patrón negativo inválido: {:?}", t)),
                }
            }
        }
        let t = self.next();
        match t {
            Tok::Int(k) => Ok(Pat::Int(k)),
            Tok::Float(k) => Ok(Pat::Float(k)),
            Tok::Str(s) => Ok(Pat::Str(s)),
            Tok::Kw(k) if k == "true" => Ok(Pat::Bool(true)),
            Tok::Kw(k) if k == "false" => Ok(Pat::Bool(false)),
            Tok::Name(n) if n == "_" => Ok(Pat::Wild),
            Tok::Name(n) => {
                if let Tok::Op(v) = self.peek() {
                    if v == "(" {
                        self.next();
                        let mut pats = Vec::new();
                        if !self.accept_op(")") {
                            pats.push(self.pat()?);
                            while self.accept_op(",") {
                                pats.push(self.pat()?);
                            }
                            self.expect_op(")")?;
                        }
                        return Ok(Pat::Constr(n, pats));
                    }
                }
                Ok(Pat::Var(n))
            }
            Tok::Op(v) if v == "(" => {
                let mut pats = vec![self.pat()?];
                while self.accept_op(",") {
                    pats.push(self.pat()?);
                }
                self.expect_op(")")?;
                Ok(if pats.len() == 1 {
                    pats.pop().unwrap()
                } else {
                    Pat::Tuple(pats)
                })
            }
            t => Err(format!("patrón inesperado: {:?}", t)),
        }
    }

    // ---- meta
    fn meta_value(&mut self) -> Result<MetaVal, String> {
        if let Tok::Op(v) = self.peek() {
            if v == "-" {
                self.next();
                match self.next() {
                    Tok::Int(k) => return Ok(MetaVal::Int(-k)),
                    Tok::Float(k) => return Ok(MetaVal::Float(-k)),
                    t => return Err(format!("número negativo inválido: {:?}", t)),
                }
            }
        }
        let t = self.next();
        match t {
            Tok::Str(s) => Ok(MetaVal::Str(s)),
            Tok::Int(k) => Ok(MetaVal::Int(k)),
            Tok::Float(k) => Ok(MetaVal::Float(k)),
            Tok::Kw(k) if k == "true" => Ok(MetaVal::Bool(true)),
            Tok::Kw(k) if k == "false" => Ok(MetaVal::Bool(false)),
            Tok::Name(n) if n == "null" => Ok(MetaVal::Null),
            Tok::Op(v) if v == "[" => {
                let mut out = Vec::new();
                if !self.accept_op("]") {
                    out.push(self.meta_value()?);
                    while self.accept_op(",") {
                        out.push(self.meta_value()?);
                    }
                    self.expect_op("]")?;
                }
                Ok(MetaVal::List(out))
            }
            Tok::Op(v) if v == "{" => {
                let mut out = Vec::new();
                if !self.accept_op("}") {
                    loop {
                        let k = match self.next() {
                            Tok::Str(s) => s,
                            t => return Err(format!("clave @meta inválida: {:?}", t)),
                        };
                        self.expect_op(":")?;
                        let v = self.meta_value()?;
                        out.push((k, v));
                        if !self.accept_op(",") {
                            break;
                        }
                    }
                    self.expect_op("}")?;
                }
                Ok(MetaVal::Dict(out))
            }
            t => Err(format!("literal @meta inválido: {:?}", t)),
        }
    }
}

// ============================================================ Documento

fn parse_module(src: &str) -> Result<Module, String> {
    let mut p = P { toks: lex(src)?, i: 0 };
    match p.next() {
        Tok::Header => {}
        t => return Err(format!("se esperaba #aion, llegó {:?}", t)),
    }
    let lang = match p.next() {
        Tok::Int(v) => v,
        t => return Err(format!("versión inválida: {:?}", t)),
    };
    let mut name = None;
    let mut ver = None;
    let mut imports = Vec::new();
    let mut caps: Vec<String> = Vec::new();
    let mut meta = Vec::new();
    let mut types = Vec::new();
    let mut defs = Vec::new();
    loop {
        match p.peek().clone() {
            Tok::Eof => break,
            Tok::At(w) if w == "mod" => {
                p.next();
                let m = match p.next() {
                    Tok::Name(n) => n,
                    t => return Err(format!("@mod inválido: {:?}", t)),
                };
                if !m.contains('/') {
                    return Err(format!("@mod requiere '/': {:?}", m));
                }
                if let Tok::At(v) = p.peek() {
                    if v.chars().all(|c| c.is_ascii_digit()) {
                        if let Tok::At(v) = p.next() {
                            ver = Some(v.parse().unwrap());
                        }
                    }
                }
                name = Some(m);
            }
            Tok::At(w) if w == "use" => {
                p.next();
                let m = match p.next() {
                    Tok::Name(n) => n,
                    t => return Err(format!("@use inválido: {:?}", t)),
                };
                let mut v = None;
                if let Tok::At(x) = p.peek() {
                    if x.chars().all(|c| c.is_ascii_digit()) {
                        if let Tok::At(x) = p.next() {
                            v = Some(x.parse().unwrap());
                        }
                    }
                }
                let h = if let Tok::HashRef(h) = p.peek() {
                    Some(h.clone())
                } else {
                    None
                };
                if h.is_some() {
                    p.next();
                }
                p.expect_op("(")?;
                let mut names = Vec::new();
                loop {
                    match p.next() {
                        Tok::Name(n) => names.push(n),
                        t => return Err(format!("nombre de import inválido: {:?}", t)),
                    }
                    if !p.accept_op(",") {
                        break;
                    }
                }
                p.expect_op(")")?;
                imports.push(Import {
                    module: m,
                    ver: v,
                    names,
                    hash: h,
                });
            }
            Tok::At(w) if w == "cap" => {
                p.next();
                p.expect_op("{")?;
                while !p.accept_op("}") {
                    match p.next() {
                        Tok::Name(n) => caps.push(n),
                        t => return Err(format!("capacidad inválida: {:?}", t)),
                    }
                    p.accept_op(",");
                }
            }
            Tok::At(w) if w == "meta" => {
                p.next();
                meta.push(p.meta_value()?);
            }
            Tok::Kw(k) if k == "typ" => {
                p.next();
                let tname = match p.next() {
                    Tok::Name(n) => n,
                    t => return Err(format!("typ inválido: {:?}", t)),
                };
                let mut tparams = Vec::new();
                if p.accept_op("<") {
                    loop {
                        match p.next() {
                            Tok::Name(n) => tparams.push(n),
                            t => return Err(format!("tparam inválido: {:?}", t)),
                        }
                        if !p.accept_op(",") {
                            break;
                        }
                    }
                    p.expect_op(">")?;
                }
                p.expect_op("=")?;
                let mut variants = Vec::new();
                loop {
                    let c = match p.next() {
                        Tok::Name(n) => n,
                        t => return Err(format!("variante inválida: {:?}", t)),
                    };
                    let mut args = Vec::new();
                    if p.accept_op("(") {
                        if !p.accept_op(")") {
                            args.push(p.type_(false)?);
                            while p.accept_op(",") {
                                args.push(p.type_(false)?);
                            }
                            p.expect_op(")")?;
                        }
                    }
                    variants.push((c, args));
                    if !p.accept_op("|") {
                        break;
                    }
                }
                variants.sort_by(|a, b| a.0.cmp(&b.0));
                types.push(TypeDecl {
                    name: tname,
                    tparams,
                    variants,
                });
            }
            Tok::Kw(k) if k == "fn" => {
                p.next();
                let fname = match p.next() {
                    Tok::Name(n) => n,
                    t => return Err(format!("fn inválido: {:?}", t)),
                };
                if fname.contains('/') || fname.contains('@') {
                    return Err(format!("nombre de def inválido: {:?}", fname));
                }
                let ttype = if p.accept_op(":") {
                    p.fn_type()?
                } else {
                    // v0.4 permite omitir anotación; el canónico la imprime resuelta,
                    // por lo que el puerto Rust v0 solo procesa módulos ANOTADOS.
                    return Err("puerto Rust v0: requiere módulos con anotaciones completas".into());
                };
                p.expect_op("=")?;
                let body = p.expr()?;
                defs.push(Def {
                    name: fname,
                    ttype,
                    body,
                });
            }
            t => return Err(format!("declaración inesperada: {:?}", t)),
        }
    }
    let name = name.ok_or("falta @mod")?;
    imports.sort_by(|a, b| (&a.module, a.ver.unwrap_or(0)).cmp(&(&b.module, b.ver.unwrap_or(0))));
    types.sort_by(|a, b| a.name.cmp(&b.name));
    defs.sort_by(|a, b| a.name.cmp(&b.name));
    caps.sort();
    Ok(Module {
        lang,
        name,
        ver,
        imports,
        caps,
        meta,
        types,
        defs,
    })
}

// ============================================================ Impresor canónico

pub fn esc(s: &str) -> String {
    let mut out = String::new();
    out.push('"');
    for c in s.chars() {
        match c {
            '\\' => out.push_str("\\\\"),
            '"' => out.push_str("\\\""),
            '\n' => out.push_str("\\n"),
            '\t' => out.push_str("\\t"),
            other => out.push(other),
        }
    }
    out.push('"');
    out
}

pub fn frepr(f: f64) -> String {
    // Python repr para los casos del corpus (sin exponente); falla ruidosamente si hay 'e'
    let s = format!("{:?}", f);
    if s.contains('e') {
        panic!("float con exponente fuera del perfil T v0.4: {}", s);
    }
    s
}

fn is_nonatomic(t: &Term) -> bool {
    matches!(
        t,
        Term::Let(_, _, _) | Term::If(_, _, _) | Term::Match(_, _) | Term::Lambda(_, _)
    )
}

fn atom(t: &Term) -> String {
    if is_nonatomic(t) {
        format!("({})", expr(t))
    } else {
        expr(t)
    }
}

fn bin(t: &Term, minp: u8) -> String {
    let s = atom(t);
    if let Term::Bin(op, _, _) = t {
        if prec(op) < minp {
            return format!("({})", s);
        }
    }
    s
}

fn prec(op: &str) -> u8 {
    match op {
        "||" => 1,
        "&&" => 2,
        "==" | "!=" => 3,
        "<" | ">" | "<=" | ">=" => 4,
        "+" | "-" => 5,
        "*" | "/" => 6,
        _ => 0,
    }
}

fn expr(t: &Term) -> String {
    match t {
        Term::Int(v) => v.to_string(),
        Term::Float(v) => frepr(*v),
        Term::Str(s) => esc(s),
        Term::Bool(b) => if *b { "true".into() } else { "false".into() },
        Term::Unit => "()".into(),
        Term::Var(n) => n.clone(),
        Term::Tuple(items) => format!(
            "({})",
            items.iter().map(expr).collect::<Vec<_>>().join(", ")
        ),
        Term::List(items) => format!(
            "[{}]",
            items.iter().map(expr).collect::<Vec<_>>().join(", ")
        ),
        Term::Call(f, args) => format!(
            "{}({})",
            atom(f),
            args.iter().map(expr).collect::<Vec<_>>().join(", ")
        ),
        Term::Lambda(ps, b) => format!(
            "({}) -> {}",
            ps.join(", "),
            expr(b)
        ),
        Term::Let(n, i, b) => format!("let {} = {} in {}", n, atom(i), expr(b)),
        Term::If(c, a, b) => format!(
            "if {} {{{}}} else {{{}}}",
            expr(c),
            expr(a),
            expr(b)
        ),
        Term::Match(s, cases) => format!(
            "match {} {{{}}}",
            expr(s),
            cases
                .iter()
                .map(|(p, e)| format!("case {} -> {}", pat(p), expr(e)))
                .collect::<Vec<_>>()
                .join(", ")
        ),
        Term::Bin(op, l, r) => {
            let p = prec(op);
            format!("{} {} {}", bin(l, p), op, bin(r, p + 1))
        }
        Term::Un(op, e) => {
            if matches!(
                &**e,
                Term::Bin(_, _, _) | Term::Un(_, _) | Term::Let(_, _, _) | Term::If(_, _, _) | Term::Match(_, _) | Term::Lambda(_, _)
            ) {
                format!("-({})", expr(e))
            } else {
                format!("-{}", expr(e))
            }
        }
        Term::Pos(n) => format!("${}", n),
        Term::Hash(h) => format!("#{}", h),
    }
}

fn pat(p: &Pat) -> String {
    match p {
        Pat::Int(v) => v.to_string(),
        Pat::Float(v) => frepr(*v),
        Pat::Str(s) => esc(s),
        Pat::Bool(b) => if *b { "true".into() } else { "false".into() },
        Pat::Wild => "_".into(),
        Pat::Var(n) => n.clone(),
        Pat::Constr(c, ps) => format!(
            "{}({})",
            c,
            ps.iter().map(pat).collect::<Vec<_>>().join(", ")
        ),
        Pat::Tuple(ps) => format!(
            "({})",
            ps.iter().map(pat).collect::<Vec<_>>().join(", ")
        ),
    }
}

fn ty(t: &Ty, paren: bool) -> String {
    match t {
        Ty::Int => "i64".into(),
        Ty::Float => "f64".into(),
        Ty::Bool => "bool".into(),
        Ty::Str => "str".into(),
        Ty::Unit => "unit".into(),
        Ty::Var(n) => n.clone(),
        Ty::List(e) => format!("[{}]", ty(e, false)),
        Ty::Tuple(items) => format!(
            "({})",
            items.iter().map(|x| ty(x, false)).collect::<Vec<_>>().join(", ")
        ),
        Ty::Adt(n, args) => {
            if args.is_empty() {
                n.clone()
            } else {
                format!(
                    "{}<{}>",
                    n,
                    args.iter().map(|x| ty(x, false)).collect::<Vec<_>>().join(", ")
                )
            }
        }
        Ty::Fun(ps, ret, effs) => {
            let s = format!(
                "({}) -> {}{}",
                ps.iter().map(|x| ty(x, true)).collect::<Vec<_>>().join(", "),
                ty(ret, true),
                if effs.is_empty() {
                    "".to_string() // ADR-011: efectos vacíos omitidos
                } else {
                    format!(" &{{{}}}", effs.join(", "))
                }
            );
            if paren {
                format!("({})", s)
            } else {
                s
            }
        }
    }
}

fn meta_lit(v: &MetaVal) -> String {
    match v {
        MetaVal::Null => "null".into(),
        MetaVal::Bool(b) => if *b { "true".into() } else { "false".into() },
        MetaVal::Int(k) => k.to_string(),
        MetaVal::Float(k) => frepr(*k),
        MetaVal::Str(s) => esc(s),
        MetaVal::List(items) => format!(
            "[{}]",
            items.iter().map(meta_lit).collect::<Vec<_>>().join(",")
        ),
        MetaVal::Dict(pairs) => {
            let mut sorted: BTreeMap<&str, &MetaVal> = BTreeMap::new();
            for (k, v) in pairs {
                sorted.insert(k, v);
            }
            let inner: Vec<String> = sorted
                .iter()
                .map(|(k, v)| format!("{}:{}", esc(k), meta_lit(v)))
                .collect();
            format!("{{{}}}", inner.join(","))
        }
    }
}

fn module_text(m: &Module) -> String {
    let mut parts = Vec::new();
    parts.push(format!("#aion {}", m.lang));
    let mut header = format!("@mod {}", m.name);
    if let Some(v) = m.ver {
        let _ = write!(header, "@{}", v);
    }
    parts.push(header);
    for im in &m.imports {
        let mut s = format!("@use {}", im.module);
        if let Some(v) = im.ver {
            let _ = write!(s, "@{}", v);
        }
        if let Some(h) = &im.hash {
            let _ = write!(s, " #{}", h);
        }
        let _ = write!(s, " ({})", im.names.join(", "));
        parts.push(s);
    }
    if !m.caps.is_empty() {
        parts.push(format!("@cap {{{}}}", m.caps.join(", ")));
    }
    for mv in &m.meta {
        parts.push(format!("@meta {}", meta_lit(mv)));
    }
    for td in &m.types {
        let tps = if td.tparams.is_empty() {
            "".into()
        } else {
            format!("<{}>", td.tparams.join(", "))
        };
        let vs: Vec<String> = td
            .variants
            .iter()
            .map(|(c, args)| {
                if args.is_empty() {
                    c.clone()
                } else {
                    format!(
                        "{}({})",
                        c,
                        args.iter().map(|x| ty(x, false)).collect::<Vec<_>>().join(", ")
                    )
                }
            })
            .collect();
        parts.push(format!("typ {}{} = {}", td.name, tps, vs.join(" | ")));
    }
    for d in &m.defs {
        parts.push(format!(
            "fn {} : {} = {}",
            d.name,
            ty(&d.ttype, false),
            expr(&d.body)
        ));
    }
    let mut out = parts.join("\n");
    out.push('\n');
    out
}

// ============================================================ Serialización B + hashes

pub fn ty_b(t: &Ty, ren: &mut BTreeMap<String, String>) -> Cbor {
    match t {
        Ty::Int => Cbor::Array(vec![Cbor::Int(0)]),
        Ty::Float => Cbor::Array(vec![Cbor::Int(1)]),
        Ty::Bool => Cbor::Array(vec![Cbor::Int(2)]),
        Ty::Str => Cbor::Array(vec![Cbor::Int(3)]),
        Ty::Unit => Cbor::Array(vec![Cbor::Int(4)]),
        Ty::Var(n) => {
            let idx = ren.len();
            let canon = ren
                .entry(n.clone())
                .or_insert_with(|| ((b'a' + idx as u8) as char).to_string());
            Cbor::Array(vec![Cbor::Int(5), Cbor::Str(canon.clone())])
        }
        Ty::List(e) => Cbor::Array(vec![Cbor::Int(6), ty_b(e, ren)]),
        Ty::Tuple(items) => Cbor::Array(vec![
            Cbor::Int(7),
            Cbor::Array(items.iter().map(|x| ty_b(x, ren)).collect()),
        ]),
        Ty::Adt(n, args) => Cbor::Array(vec![
            Cbor::Int(8),
            Cbor::Str(n.clone()),
            Cbor::Array(args.iter().map(|x| ty_b(x, ren)).collect()),
        ]),
        Ty::Fun(ps, ret, effs) => Cbor::Array(vec![
            Cbor::Int(9),
            Cbor::Array(ps.iter().map(|x| ty_b(x, ren)).collect()),
            ty_b(ret, ren),
            Cbor::Array(effs.iter().map(|e| Cbor::Str(e.clone())).collect()),
        ]),
    }
}

pub fn term_b(t: &Term) -> Cbor {
    match t {
        Term::Int(v) => Cbor::Array(vec![Cbor::Int(0), Cbor::Int(*v)]),
        Term::Float(v) => Cbor::Array(vec![Cbor::Int(1), Cbor::Float(*v)]),
        Term::Str(s) => Cbor::Array(vec![Cbor::Int(2), Cbor::Str(s.clone())]),
        Term::Bool(b) => Cbor::Array(vec![Cbor::Int(3), Cbor::Bool(*b)]),
        Term::Unit => Cbor::Array(vec![Cbor::Int(4)]),
        Term::Var(n) => Cbor::Array(vec![Cbor::Int(5), Cbor::Str(n.clone())]),
        Term::Tuple(items) => Cbor::Array(vec![
            Cbor::Int(6),
            Cbor::Array(items.iter().map(term_b).collect()),
        ]),
        Term::List(items) => Cbor::Array(vec![
            Cbor::Int(7),
            Cbor::Array(items.iter().map(term_b).collect()),
        ]),
        Term::Call(f, args) => Cbor::Array(vec![
            Cbor::Int(8),
            term_b(f),
            Cbor::Array(args.iter().map(term_b).collect()),
        ]),
        Term::Lambda(ps, b) => Cbor::Array(vec![
            Cbor::Int(9),
            Cbor::Array(ps.iter().map(|p| Cbor::Str(p.clone())).collect()),
            term_b(b),
        ]),
        Term::Let(n, i, b) => Cbor::Array(vec![
            Cbor::Int(10),
            Cbor::Str(n.clone()),
            term_b(i),
            term_b(b),
        ]),
        Term::If(c, a, b) => Cbor::Array(vec![
            Cbor::Int(11),
            term_b(c),
            term_b(a),
            term_b(b),
        ]),
        Term::Match(s, cases) => Cbor::Array(vec![
            Cbor::Int(12),
            term_b(s),
            Cbor::Array(
                cases
                    .iter()
                    .map(|(p, e)| Cbor::Array(vec![pat_b(p), term_b(e)]))
                    .collect(),
            ),
        ]),
        Term::Bin(op, l, r) => Cbor::Array(vec![
            Cbor::Int(13),
            Cbor::Str(op.clone()),
            term_b(l),
            term_b(r),
        ]),
        Term::Un(op, e) => {
            Cbor::Array(vec![Cbor::Int(14), Cbor::Str(op.clone()), term_b(e)])
        }
        Term::Pos(n) => Cbor::Array(vec![Cbor::Int(15), Cbor::Int(*n as i64)]),
        Term::Hash(h) => Cbor::Array(vec![Cbor::Int(16), Cbor::Str(h.clone())]),
    }
}

pub fn pat_b(p: &Pat) -> Cbor {
    match p {
        Pat::Int(v) => Cbor::Array(vec![Cbor::Int(0), Cbor::Int(*v)]),
        Pat::Float(v) => Cbor::Array(vec![Cbor::Int(1), Cbor::Float(*v)]),
        Pat::Str(s) => Cbor::Array(vec![Cbor::Int(2), Cbor::Str(s.clone())]),
        Pat::Bool(b) => Cbor::Array(vec![Cbor::Int(3), Cbor::Bool(*b)]),
        Pat::Wild => Cbor::Array(vec![Cbor::Int(4)]),
        Pat::Var(n) => Cbor::Array(vec![Cbor::Int(5), Cbor::Str(n.clone())]),
        Pat::Constr(c, ps) => Cbor::Array(vec![
            Cbor::Int(6),
            Cbor::Str(c.clone()),
            Cbor::Array(ps.iter().map(pat_b).collect()),
        ]),
        Pat::Tuple(ps) => {
            Cbor::Array(vec![Cbor::Int(7), Cbor::Array(ps.iter().map(pat_b).collect())])
        }
    }
}

pub fn sha_hex(b: &[u8]) -> String {
    let mut h = Sha256::new();
    h.update(b);
    h.finalize()
        .iter()
        .map(|x| format!("{:02x}", x))
        .collect()
}

fn def_hash(d: &Def) -> String {
    let mut ren = BTreeMap::new();
    let payload = Cbor::Array(vec![ty_b(&d.ttype, &mut ren), term_b(&d.body)]);
    sha_hex(&encode(&payload))
}

fn meta_b(v: &MetaVal) -> Cbor {
    match v {
        MetaVal::Null => Cbor::Null,
        MetaVal::Bool(b) => Cbor::Bool(*b),
        MetaVal::Int(k) => Cbor::Int(*k),
        MetaVal::Float(k) => Cbor::Float(*k),
        MetaVal::Str(s) => Cbor::Str(s.clone()),
        MetaVal::List(items) => Cbor::Array(items.iter().map(meta_b).collect()),
        MetaVal::Dict(pairs) => Cbor::Map(
            pairs
                .iter()
                .map(|(k, v)| (Cbor::Str(k.clone()), meta_b(v)))
                .collect(),
        ),
    }
}

fn module_hash(m: &Module) -> String {
    // criterio Python: orden por (nombre, versión) de las ENTIDADES, no de los bytes
    let mut imp_sorted: Vec<&Import> = m.imports.iter().collect();
    imp_sorted.sort_by(|a, b| (&a.module, a.ver.unwrap_or(0)).cmp(&(&b.module, b.ver.unwrap_or(0))));
    let imports: Vec<Cbor> = imp_sorted
        .iter()
        .map(|i| {
            Cbor::Array(vec![
                Cbor::Str(i.module.clone()),
                match i.ver {
                    Some(v) => Cbor::Int(v),
                    None => Cbor::Null,
                },
                Cbor::Array(i.names.iter().map(|n| Cbor::Str(n.clone())).collect()),
                match &i.hash {
                    Some(h) => Cbor::Str(h.clone()),
                    None => Cbor::Null,
                },
            ])
        })
        .collect();
    let mut types: Vec<Cbor> = m
        .types
        .iter()
        .map(|td| {
            let mut vars: Vec<Cbor> = td
                .variants
                .iter()
                .map(|(c, args)| {
                    let mut ren = BTreeMap::new();
                    Cbor::Array(vec![
                        Cbor::Str(c.clone()),
                        Cbor::Array(args.iter().map(|a| ty_b(a, &mut ren)).collect()),
                    ])
                })
                .collect();
            // criterio Python: variantes ya ordenadas por ctor (string) en el parse
            Cbor::Array(vec![
                Cbor::Str(td.name.clone()),
                Cbor::Array(td.tparams.iter().map(|t| Cbor::Str(t.clone())).collect()),
                Cbor::Array(vars),
            ])
        })
        .collect();
    let mut types = types;
    types.sort_by(|a, b| match (a, b) {
        (Cbor::Array(x), Cbor::Array(y)) => match (&x[0], &y[0]) {
            (Cbor::Str(sa), Cbor::Str(sb)) => sa.cmp(sb),
            _ => std::cmp::Ordering::Equal,
        },
        _ => std::cmp::Ordering::Equal,
    });
    // criterio Python: defs ordenadas por NOMBRE
    let mut def_sorted: Vec<&Def> = m.defs.iter().collect();
    def_sorted.sort_by(|a, b| a.name.cmp(&b.name));
    let defs: Vec<Cbor> = def_sorted
        .iter()
        .map(|d| {
            Cbor::Array(vec![
                Cbor::Str(d.name.clone()),
                Cbor::Str(def_hash(d)),
                ty_b(&d.ttype, &mut BTreeMap::new()),
                term_b(&d.body),
            ])
        })
        .collect();
    let module = Cbor::Map(vec![
        (Cbor::Str("v".into()), Cbor::Int(1)),
        (Cbor::Str("lang".into()), Cbor::Int(m.lang)),
        (Cbor::Str("mod".into()), Cbor::Str(m.name.clone())),
        (
            Cbor::Str("ver".into()),
            match m.ver {
                Some(v) => Cbor::Int(v),
                None => Cbor::Null,
            },
        ),
        (Cbor::Str("imports".into()), Cbor::Array(imports)),
        (
            Cbor::Str("caps".into()),
            Cbor::Array(m.caps.iter().map(|c| Cbor::Str(c.clone())).collect()),
        ),
        (
            Cbor::Str("meta".into()),
            Cbor::Array(m.meta.iter().map(meta_b).collect()),
        ),
        (Cbor::Str("types".into()), Cbor::Array(types)),
        (Cbor::Str("defs".into()), Cbor::Array(defs)),
    ]);
    sha_hex(&encode(&module))
}

// ============================================================ CLI

fn mval_to_rvalue(v: &MetaVal) -> RValue {
    match v {
        MetaVal::Null => RValue::Unit,
        MetaVal::Bool(b) => RValue::Bool(*b),
        MetaVal::Int(k) => RValue::Int(*k),
        MetaVal::Float(k) => RValue::Float(*k),
        MetaVal::Str(s) => RValue::Str(s.clone()),
        MetaVal::List(xs) => RValue::List(xs.iter().map(mval_to_rvalue).collect()),
        MetaVal::Dict(pairs) => {
            // {"$c": [Tag, [campos]]} → constructor de ADT
            if let Some((_, MetaVal::List(sig))) = pairs.iter().find(|(k, _)| k == "$c") {
                if let (Some(MetaVal::Str(tag)), Some(MetaVal::List(fields))) =
                    (sig.first(), sig.get(1))
                {
                    return RValue::Adt(
                        tag.clone(),
                        fields.iter().map(mval_to_rvalue).collect(),
                    );
                }
            }
            RValue::Unit
        }
    }
}

fn render_value(v: &RValue) -> String {
    match v {
        RValue::Int(k) => k.to_string(),
        RValue::Float(k) => frepr(*k),
        RValue::Str(s) => esc(s),
        RValue::Bool(b) => if *b { "true".into() } else { "false".into() },
        RValue::Unit => "\"()\"".into(),
        RValue::Tuple(xs) | RValue::List(xs) => format!(
            "[{}]",
            xs.iter().map(render_value).collect::<Vec<_>>().join(",")
        ),
        RValue::Adt(tag, fs) => format!(
            "{{\"$c\": [\"{}\", [{}]]}}",
            tag,
            fs.iter().map(render_value).collect::<Vec<_>>().join(",")
        ),
        _ => "\"<fn>\"".into(),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 3 {
        eprintln!("uso: proto-rs canon|hash <fichero.aion>");
        std::process::exit(2);
    }
    let src = std::fs::read_to_string(&args[2]).unwrap_or_else(|e| {
        eprintln!("error leyendo {}: {}", args[2], e);
        std::process::exit(2);
    });
    let m = match parse_module(&src) {
        Ok(m) => m,
        Err(e) => {
            eprintln!("error de parseo: {}", e);
            std::process::exit(1);
        }
    };
    match args[1].as_str() {
        "check" => {
            let dir = Path::new(&args[3]);
            let mut sources = HashMap::new();
            for entry in std::fs::read_dir(dir).unwrap() {
                let p = entry.unwrap().path();
                if p.extension().map(|e| e == "aion").unwrap_or(false) {
                    let txt = std::fs::read_to_string(&p).unwrap();
                    if let Ok(mm) = parse_module(&txt) {
                        sources.insert(mm.name.clone(), txt);
                    }
                }
            }
            let txt = std::fs::read_to_string(&args[2]).unwrap();
            sources.insert(parse_module(&txt).unwrap().name.clone(), txt.clone());
            let mut prog = Program {
                stores: HashMap::new(),
                sources,
                builtins: interp::builtin_schemes(),
                loading: std::cell::RefCell::new(Vec::new()),
                modname_to_key: std::cell::RefCell::new(HashMap::new()),
            };
            let m = parse_module(&txt).unwrap();
            if let Err(e) = prog.load(&m.name) {
                let esc_err = e.replace('\\', "\\\\").replace('"', "\\\"");
                println!("{{\"ok\": false, \"error\": \"{}\"}}", esc_err);
                return;
            }
            let store_name = m.name.clone();
            let hash = prog.stores[&store_name].hash.clone();
            let mut schemas = BTreeMap::new();
            for d in &m.defs {
                let sch = &prog.stores[&store_name].def_types[&d.name];
                let mut ren = BTreeMap::new();
                let payload = Cbor::Array(vec![check::ty_b(&sch.ty, &mut ren)]);
                schemas.insert(d.name.clone(), sha_hex(&encode(&payload)));
            }
            let store_rc = Rc::new(std::cell::RefCell::new(prog));
            let mut tests = Vec::new();
            let metas: Vec<MetaVal> = store_rc.borrow().stores[&store_name].module.meta.clone();
            for meta in &metas {
                if let MetaVal::Dict(pairs) = meta {
                    for (k, v) in pairs {
                        if k != "tests" {
                            continue;
                        }
                        if let MetaVal::List(tcs) = v {
                            for tc in tcs {
                                if let MetaVal::Dict(tp) = tc {
                                    let mut call = String::new();
                                    let mut args = Vec::new();
                                    let mut expect = None;
                                    for (kk, vv) in tp {
                                        match kk.as_str() {
                                            "call" => {
                                                if let MetaVal::Str(s) = vv {
                                                    call = s.clone();
                                                }
                                            }
                                            "args" => {
                                                if let MetaVal::List(xs) = vv {
                                                    args = xs.iter().map(mval_to_rvalue).collect();
                                                }
                                            }
                                            "expect" => expect = Some(mval_to_rvalue(vv)),
                                            _ => {}
                                        }
                                    }
                                    let mut ev = Evaluator {
                                        program: store_rc.clone(),
                                        store_name: store_name.clone(),
                                        steps: 0,
                                        limit: 1_000_000,
                                        caps: store_rc.borrow().stores[&store_name].caps.clone(),
                                        output: Vec::new(),
                                    };
                                    match ev.run_def(&store_name, &call, args) {
                                        Ok(res) => {
                                            let pass = expect
                                                .as_ref()
                                                .map(|x| ev.values_eq(&res, x))
                                                .unwrap_or(true);
                                            tests.push(format!(
                                                "{{\"call\": \"{}\", \"pass\": {}, \"result\": {}}}",
                                                call,
                                                pass,
                                                render_value(&res)
                                            ));
                                        }
                                        Err(e) => tests.push(format!(
                                            "{{\"call\": \"{}\", \"pass\": false, \"trap\": \"{}\"}}",
                                            call, e.0
                                        )),
                                    }
                                }
                            }
                        }
                    }
                }
            }
            let schemas_json: Vec<String> = schemas
                .iter()
                .map(|(k, v)| format!("\"{}\": \"{}\"", k, v))
                .collect();
            println!(
                "{{\"ok\": true, \"module_hash\": \"{}\", \"schemas\": {{{}}}, \"tests\": [{}]}}",
                hash,
                schemas_json.join(", "),
                tests.join(", ")
            );
        }
        "canon" => print!("{}", module_text(&m)),
        "hash" => {
            println!("{{\"module_hash\": \"{}\", \"defs\": [", module_hash(&m));
            let defs: Vec<String> = m
                .defs
                .iter()
                .map(|d| format!("  {{\"name\": \"{}\", \"hash\": \"{}\"}}", d.name, def_hash(d)))
                .collect();
            println!("{}", defs.join(",\n"));
            println!("]}}");
        }
        _ => {
            eprintln!("subcomando desconocido: {}", args[1]);
            std::process::exit(2);
        }
    }
}
