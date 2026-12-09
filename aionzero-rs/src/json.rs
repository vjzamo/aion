//! Parser JSON estricto mínimo para payloads de ops (changelog XV, slice 1).
//!
//! NO es una librería JSON general: la equivalencia con `json.loads` de
//! Python se verifica SOLO sobre el corpus de ops (OUT declarado en el
//! changelog XV). Desviaciones fuera del corpus: literales
//! `NaN`/`Infinity`/`-Infinity` (Python los acepta por defecto; aquí se
//! rechazan) y duplicados de clave en objetos (Python conserva el último —
//! [`Value::get`] replica esa semántica).
//!
//! Estricción: sin comas finales, comillas dobles obligatorias, claves
//! citadas, sin basura tras el valor raíz. Números: entero sin `.`/`e`/`E`
//! → [`Value::Int`], con fracción/exponente → [`Value::Float`] (misma
//! distinción que `json.loads` para int/float).

/// Valor JSON parseado. Los objetos preservan orden de inserción
/// (semántica de dict de Python); las claves duplicadas se conservan y
/// [`Value::get`] devuelve la ÚLTIMA (fidelidad a dict de Python).
#[derive(Debug, Clone, PartialEq)]
pub enum Value {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(String),
    Arr(Vec<Value>),
    Obj(Vec<(String, Value)>),
}

impl Value {
    /// Última ocurrencia de la clave (semántica de dict de Python).
    pub fn get(&self, key: &str) -> Option<&Value> {
        match self {
            Value::Obj(pairs) => pairs
                .iter()
                .rev()
                .find(|(k, _)| k == key)
                .map(|(_, v)| v),
            _ => None,
        }
    }

    pub fn has(&self, key: &str) -> bool {
        self.get(key).is_some()
    }

    /// Claves en orden de primera inserción, sin duplicados
    /// (semántica de `dict.keys()` de Python).
    pub fn keys(&self) -> Vec<String> {
        let mut out: Vec<String> = vec![];
        if let Value::Obj(pairs) = self {
            for (k, _) in pairs {
                if !out.iter().any(|x| x == k) {
                    out.push(k.clone());
                }
            }
        }
        out
    }
}

/// Parsea JSON estricto. Err(msg) con posición si el corpus no es JSON
/// válido o hay basura tras el valor raíz.
pub fn parse(text: &str) -> Result<Value, String> {
    let b = text.as_bytes();
    let mut p = P { b, i: 0 };
    p.ws();
    let v = p.value()?;
    p.ws();
    if p.i != b.len() {
        return Err(format!("basura tras el valor raíz en byte {}", p.i));
    }
    Ok(v)
}

struct P<'a> {
    b: &'a [u8],
    i: usize,
}

impl<'a> P<'a> {
    fn ws(&mut self) {
        while self.i < self.b.len() && matches!(self.b[self.i], b' ' | b'\t' | b'\n' | b'\r') {
            self.i += 1;
        }
    }

    fn err<T>(&self, msg: &str) -> Result<T, String> {
        Err(format!("{} en byte {}", msg, self.i))
    }

    fn value(&mut self) -> Result<Value, String> {
        if self.i >= self.b.len() {
            return self.err("entrada vacía");
        }
        match self.b[self.i] {
            b'{' => self.obj(),
            b'[' => self.arr(),
            b'"' => Ok(Value::Str(self.string()?)),
            b't' => self.lit("true", Value::Bool(true)),
            b'f' => self.lit("false", Value::Bool(false)),
            b'n' => self.lit("null", Value::Null),
            b'-' | b'0'..=b'9' => self.number(),
            c => self.err(&format!("valor inesperado: {}", c as char)),
        }
    }

    fn lit(&mut self, word: &str, v: Value) -> Result<Value, String> {
        if self.b[self.i..].starts_with(word.as_bytes()) {
            self.i += word.len();
            Ok(v)
        } else {
            self.err(&format!("literal esperado: {}", word))
        }
    }

    fn number(&mut self) -> Result<Value, String> {
        let start = self.i;
        if self.b[self.i] == b'-' {
            self.i += 1;
        }
        let mut is_float = false;
        while self.i < self.b.len() && self.b[self.i].is_ascii_digit() {
            self.i += 1;
        }
        if self.i < self.b.len() && self.b[self.i] == b'.' {
            is_float = true;
            self.i += 1;
            while self.i < self.b.len() && self.b[self.i].is_ascii_digit() {
                self.i += 1;
            }
        }
        if self.i < self.b.len() && matches!(self.b[self.i], b'e' | b'E') {
            is_float = true;
            self.i += 1;
            if self.i < self.b.len() && matches!(self.b[self.i], b'+' | b'-') {
                self.i += 1;
            }
            while self.i < self.b.len() && self.b[self.i].is_ascii_digit() {
                self.i += 1;
            }
        }
        let tok = &self.b[start..self.i];
        let s = std::str::from_utf8(tok).map_err(|e| e.to_string())?;
        if is_float {
            s.parse::<f64>().map(Value::Float)
                .map_err(|_| format!("número flotante inválido: {}", s))
        } else {
            s.parse::<i64>().map(Value::Int)
                .map_err(|_| format!("entero fuera de rango i64: {}", s))
        }
    }

    fn string(&mut self) -> Result<String, String> {
        // asume que self.b[self.i] == b'"'
        self.i += 1;
        let mut out = String::new();
        loop {
            if self.i >= self.b.len() {
                return self.err("cadena sin cerrar");
            }
            let c = self.b[self.i];
            match c {
                b'"' => {
                    self.i += 1;
                    return Ok(out);
                }
                b'\\' => {
                    self.i += 1;
                    if self.i >= self.b.len() {
                        return self.err("escape truncado");
                    }
                    match self.b[self.i] {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\u{8}'),
                        b'f' => out.push('\u{c}'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => {
                            self.i += 1;
                            let cp = self.hex4()?;
                            // pares sustitutos (UTF-16) — fidelidad con \uXXXX
                            if (0xD800..0xDC00).contains(&cp) {
                                if self.i + 1 < self.b.len()
                                    && self.b[self.i] == b'\\'
                                    && self.b[self.i + 1] == b'u'
                                {
                                    self.i += 1;
                                    let lo = self.hex4()?;
                                    if (0xDC00..0xE000).contains(&lo) {
                                        let c = 0x10000
                                            + ((cp - 0xD800) << 10)
                                            + (lo - 0xDC00);
                                        out.push(char::from_u32(c).unwrap_or('\u{fffd}'));
                                        continue;
                                    }
                                }
                                out.push('\u{fffd}');
                                continue;
                            }
                            out.push(char::from_u32(cp).unwrap_or('\u{fffd}'));
                        }
                        other => return self.err(&format!("escape inválido: {}", other as char)),
                    }
                    self.i += 1;
                }
                _ => {
                    // UTF-8: copiar la secuencia de bytes del carácter
                    let ch_start = self.i;
                    self.i += 1;
                    while self.i < self.b.len()
                        && (self.b[self.i] & 0xC0) == 0x80
                    {
                        self.i += 1;
                    }
                    let s = std::str::from_utf8(&self.b[ch_start..self.i])
                        .map_err(|e| e.to_string())?;
                    out.push_str(s);
                }
            }
        }
    }

    fn hex4(&mut self) -> Result<u32, String> {
        if self.i + 4 > self.b.len() {
            return self.err("escape \\u truncado");
        }
        let s = std::str::from_utf8(&self.b[self.i..self.i + 4])
            .map_err(|e| e.to_string())?;
        let v = u32::from_str_radix(s, 16).map_err(|_| format!("\\u inválido: {}", s))?;
        self.i += 4;
        Ok(v)
    }

    fn arr(&mut self) -> Result<Value, String> {
        self.i += 1; // '['
        let mut out = vec![];
        self.ws();
        if self.i < self.b.len() && self.b[self.i] == b']' {
            self.i += 1;
            return Ok(Value::Arr(out));
        }
        loop {
            self.ws();
            out.push(self.value()?);
            self.ws();
            if self.i >= self.b.len() {
                return self.err("array sin cerrar");
            }
            match self.b[self.i] {
                b',' => {
                    self.i += 1;
                    self.ws();
                    if self.i < self.b.len() && self.b[self.i] == b']' {
                        return self.err("coma final en array");
                    }
                }
                b']' => {
                    self.i += 1;
                    return Ok(Value::Arr(out));
                }
                c => return self.err(&format!("se esperaba ',' o ']', llegó '{}'", c as char)),
            }
        }
    }

    fn obj(&mut self) -> Result<Value, String> {
        self.i += 1; // '{'
        let mut out: Vec<(String, Value)> = vec![];
        self.ws();
        if self.i < self.b.len() && self.b[self.i] == b'}' {
            self.i += 1;
            return Ok(Value::Obj(out));
        }
        loop {
            self.ws();
            if self.i >= self.b.len() || self.b[self.i] != b'"' {
                return self.err("clave de objeto: se esperaba cadena doble");
            }
            let k = self.string()?;
            self.ws();
            if self.i >= self.b.len() || self.b[self.i] != b':' {
                return self.err("se esperaba ':' tras la clave");
            }
            self.i += 1;
            self.ws();
            let v = self.value()?;
            out.push((k, v));
            self.ws();
            if self.i >= self.b.len() {
                return self.err("objeto sin cerrar");
            }
            match self.b[self.i] {
                b',' => {
                    self.i += 1;
                    self.ws();
                    if self.i < self.b.len() && self.b[self.i] == b'}' {
                        return self.err("coma final en objeto");
                    }
                }
                b'}' => {
                    self.i += 1;
                    return Ok(Value::Obj(out));
                }
                c => return self.err(&format!("se esperaba ',' o '}}', llegó '{}'", c as char)),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn primitivos() {
        assert_eq!(parse("null").unwrap(), Value::Null);
        assert_eq!(parse("true").unwrap(), Value::Bool(true));
        assert_eq!(parse("false").unwrap(), Value::Bool(false));
        assert_eq!(parse("5").unwrap(), Value::Int(5));
        assert_eq!(parse("-3").unwrap(), Value::Int(-3));
        assert_eq!(parse("3.0").unwrap(), Value::Float(3.0));
        assert_eq!(parse("1e3").unwrap(), Value::Float(1000.0));
        assert_eq!(parse(r#""a\nb""#).unwrap(), Value::Str("a\nb".into()));
        assert_eq!(parse(r#""ü""#).unwrap(), Value::Str("ü".into()));
    }

    #[test]
    fn contenedores() {
        assert_eq!(parse("[1, 2]").unwrap(),
                   Value::Arr(vec![Value::Int(1), Value::Int(2)]));
        assert_eq!(parse("[]").unwrap(), Value::Arr(vec![]));
        assert_eq!(parse("{}").unwrap(), Value::Obj(vec![]));
        let v = parse(r#"{"a": 1, "b": [2]}"#).unwrap();
        assert_eq!(v.get("a"), Some(&Value::Int(1)));
        assert!(v.has("b"));
        assert_eq!(v.keys(), vec!["a".to_string(), "b".to_string()]);
    }

    #[test]
    fn clave_duplicada_ultima_gana() {
        let v = parse(r#"{"a": 1, "a": 2}"#).unwrap();
        assert_eq!(v.get("a"), Some(&Value::Int(2)));
        assert_eq!(v.keys(), vec!["a".to_string()]); // sin duplicado
    }

    #[test]
    fn estricto_rechaza() {
        assert!(parse(r#"{"a": 1,}"#).is_err());   // coma final en objeto
        assert!(parse("[1, 2,]").is_err());        // coma final en array
        assert!(parse("{'a': 1}").is_err());       // comilla simple
        assert!(parse(r#"{"a": 1} extra"#).is_err()); // basura tras raíz
        assert!(parse("[1, 2").is_err());          // sin cerrar
        assert!(parse("").is_err());               // vacío
        assert!(parse("NaN").is_err());            // desviación declarada
    }

    #[test]
    fn anidado_ops_real() {
        let txt = r#"{"op": "call", "name": "f", "args": [{"$c": ["Circle", [3.0]]}]}"#;
        let v = parse(txt).unwrap();
        assert_eq!(v.get("op"), Some(&Value::Str("call".into())));
        let args = v.get("args").unwrap();
        match args {
            Value::Arr(a) => assert_eq!(a.len(), 1),
            _ => panic!("args debe ser array"),
        }
    }
}