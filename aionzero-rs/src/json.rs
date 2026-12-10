//! Parser JSON del puerto (changelog XV, slice 1; endurecido en la revisión
//! de paridad, changelog XLIII).
//!
//! Dos puntos de entrada sobre el MISMO escáner:
//! - [`parse`]: JSON estricto para payloads de ops (contrato del slice 1) —
//!   rechaza `NaN`/`Infinity`/`-Infinity` (desviación declarada vs
//!   `json.loads`, que los acepta por defecto).
//! - [`parse_json`]: gramática de clasificación de `intake` — acepta los tres
//!   literales no finitos igual que `json.loads`, para que la CLASE de un
//!   artefacto coincida con la implementación Python.
//!
//! Fidelidad con `json.loads` (verificada por `tests/differential_intake.rs`
//! sobre goldens generados desde Python): sin cero inicial, dígitos
//! obligatorios tras `.` y tras el exponente, caracteres de control crudos
//! rechazados dentro de cadenas, claves duplicadas (la última gana, véase
//! [`Value::get`]).
//!
//! Errores tipados ([`JsonError`]): anidación por encima de [`MAX_DEPTH`] (el
//! descenso es recursivo: sin límite sería desbordamiento de pila, no error),
//! entero fuera de rango i64 (Python lo acepta con precisión arbitraria) y
//! sustituto huérfano en `\uXXXX` (no representable en un `String` de Rust).

/// Límite de anidación del parser. El umbral de Python (`RecursionError`)
/// depende de versión y plataforma; aquí es fijo y el error es tipado.
pub const MAX_DEPTH: usize = 1000;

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

/// Razón tipada por la que un texto no produce un `Value` utilizable.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum JsonError {
    /// JSON sintácticamente inválido (o basura tras la raíz). Mensaje con posición.
    Syntax(String),
    /// Anidación por encima de [`MAX_DEPTH`].
    TooDeep,
    /// Entero fuera de rango i64 (Python `json.loads` lo acepta).
    BigInt(String),
    /// Escape `\uXXXX` con sustituto huérfano (no representable en UTF-8).
    LoneSurrogate,
}

impl JsonError {
    /// Mensaje legible (formato heredado de `parse`: texto + posición).
    pub fn message(&self) -> String {
        match self {
            JsonError::Syntax(m) => m.clone(),
            JsonError::TooDeep => format!("anidación por encima de MAX_DEPTH={}", MAX_DEPTH),
            JsonError::BigInt(s) => format!("entero fuera de rango i64: {}", s),
            JsonError::LoneSurrogate => "sustituto huérfano en escape \\uXXXX".to_string(),
        }
    }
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

/// Parsea JSON estricto (payloads de ops). Err(msg) con posición si no es JSON
/// válido, hay basura tras el valor raíz o el texto excede los límites del puerto.
pub fn parse(text: &str) -> Result<Value, String> {
    parse_with(text, false).map_err(|e| e.message())
}

/// Parsea con la gramática de `json.loads` usada por `intake` para clasificar
/// (acepta `NaN`/`Infinity`/`-Infinity`). El valor se entrega solo si el
/// texto no tiene defectos no fatales (entero gigante, sustituto huérfano).
pub fn parse_json(text: &str) -> Result<Value, JsonError> {
    parse_with(text, true)
}

fn parse_with(text: &str, allow_nonfinite: bool) -> Result<Value, JsonError> {
    scan(text, allow_nonfinite).and_then(|(v, nonfatal)| match nonfatal {
        Some(e) => Err(e),
        None => Ok(v),
    })
}

/// Escaneo completo: devuelve el valor AUNQUE haya un defecto no fatal, para
/// que `intake` pueda informar la clase antes de rechazar. `intake` mapea
/// `LoneSurrogate` al rechazo `non-utf8-text` de Python y `BigInt` a un
/// veredicto "no soportado" (nunca a un hash distinto del de Python).
pub(crate) fn scan(
    text: &str,
    allow_nonfinite: bool,
) -> Result<(Value, Option<JsonError>), JsonError> {
    let b = text.as_bytes();
    let mut p = P {
        b,
        i: 0,
        depth: 0,
        allow_nonfinite,
        too_deep: false,
        surrogate: false,
        bigint: None,
    };
    p.ws();
    let v = p
        .value()
        .map_err(|m| if p.too_deep { JsonError::TooDeep } else { JsonError::Syntax(m) })?;
    p.ws();
    if p.i != b.len() {
        return Err(JsonError::Syntax(format!(
            "basura tras el valor raíz en byte {}",
            p.i
        )));
    }
    // Prioridad de Python: el sustituto falla al codificar a UTF-8, así que
    // en un documento con ambos defectos manda el rechazo `non-utf8-text`.
    let nonfatal = if p.surrogate {
        Some(JsonError::LoneSurrogate)
    } else {
        p.bigint.take().map(JsonError::BigInt)
    };
    Ok((v, nonfatal))
}

struct P<'a> {
    b: &'a [u8],
    i: usize,
    depth: usize,
    allow_nonfinite: bool,
    too_deep: bool,
    surrogate: bool,
    bigint: Option<String>,
}

impl<'a> P<'a> {
    fn ws(&mut self) {
        while matches!(self.cur(), Some(b' ' | b'\t' | b'\n' | b'\r')) {
            self.i += 1;
        }
    }

    fn cur(&self) -> Option<u8> {
        self.b.get(self.i).copied()
    }

    fn err<T>(&self, msg: &str) -> Result<T, String> {
        Err(format!("{} en byte {}", msg, self.i))
    }

    /// Consume uno o más dígitos; false si no había ninguno.
    fn digits1(&mut self) -> bool {
        let start = self.i;
        while self.cur().map_or(false, |c| c.is_ascii_digit()) {
            self.i += 1;
        }
        self.i > start
    }

    fn value(&mut self) -> Result<Value, String> {
        match self.cur() {
            None => self.err("entrada vacía"),
            Some(b'{') => self.obj(),
            Some(b'[') => self.arr(),
            Some(b'"') => Ok(Value::Str(self.string()?)),
            Some(b't') => self.lit("true", Value::Bool(true)),
            Some(b'f') => self.lit("false", Value::Bool(false)),
            Some(b'n') => self.lit("null", Value::Null),
            Some(b'I') if self.allow_nonfinite => {
                self.lit("Infinity", Value::Float(f64::INFINITY))
            }
            Some(b'-') if self.allow_nonfinite && self.b.get(self.i + 1) == Some(&b'I') => {
                self.i += 1;
                self.lit("Infinity", Value::Float(f64::NEG_INFINITY))
            }
            Some(b'N') if self.allow_nonfinite => self.lit("NaN", Value::Float(f64::NAN)),
            Some(b'-' | b'0'..=b'9') => self.number(),
            Some(c) => self.err(&format!("valor inesperado: {}", c as char)),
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

    /// Gramática numérica de JSON (=`json.loads`): `-? (0 | [1-9][0-9]*)`
    /// seguido opcionalmente de `.[0-9]+` y de `[eE][+-]?[0-9]+`.
    fn number(&mut self) -> Result<Value, String> {
        let start = self.i;
        if self.cur() == Some(b'-') {
            self.i += 1;
        }
        match self.cur() {
            Some(b'0') => {
                self.i += 1;
                if self.cur().map_or(false, |c| c.is_ascii_digit()) {
                    return self.err("cero inicial en número");
                }
            }
            Some(c) if c.is_ascii_digit() => {
                self.digits1();
            }
            _ => return self.err("dígito esperado"),
        }
        let mut is_float = false;
        if self.cur() == Some(b'.') {
            self.i += 1;
            if !self.digits1() {
                return self.err("dígito esperado tras '.'");
            }
            is_float = true;
        }
        if matches!(self.cur(), Some(b'e' | b'E')) {
            self.i += 1;
            if matches!(self.cur(), Some(b'+' | b'-')) {
                self.i += 1;
            }
            if !self.digits1() {
                return self.err("dígito esperado tras el exponente");
            }
            is_float = true;
        }
        let s = std::str::from_utf8(&self.b[start..self.i]).map_err(|e| e.to_string())?;
        if is_float {
            s.parse::<f64>()
                .map(Value::Float)
                .map_err(|_| format!("número flotante inválido: {}", s))
        } else {
            match s.parse::<i64>() {
                Ok(n) => Ok(Value::Int(n)),
                Err(_) => {
                    // Fuera de rango: se sigue escaneando para conocer la forma
                    // del documento; el defecto se informa al final (no fatal).
                    if self.bigint.is_none() {
                        self.bigint = Some(s.to_string());
                    }
                    Ok(Value::Null)
                }
            }
        }
    }

    fn string(&mut self) -> Result<String, String> {
        // asume que self.b[self.i] == b'"'
        self.i += 1;
        let mut out = String::new();
        loop {
            let c = match self.cur() {
                None => return self.err("cadena sin cerrar"),
                Some(c) => c,
            };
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
                            if (0xD800..0xE000).contains(&cp) {
                                // Sustituto UTF-16: solo es válido en par alto+bajo.
                                // Huérfano → defecto no fatal (Python lo conserva en
                                // memoria y falla al codificar a UTF-8).
                                if (0xD800..0xDC00).contains(&cp)
                                    && self.b[self.i..].starts_with(b"\\u")
                                {
                                    let save = self.i;
                                    self.i += 2;
                                    if let Ok(lo) = self.hex4() {
                                        if (0xDC00..0xE000).contains(&lo) {
                                            let c = 0x10000
                                                + ((cp - 0xD800) << 10)
                                                + (lo - 0xDC00);
                                            out.push(char::from_u32(c).unwrap_or('\u{fffd}'));
                                            continue;
                                        }
                                    }
                                    // No era un bajo válido: se procesa aparte.
                                    self.i = save;
                                }
                                self.surrogate = true;
                                out.push('\u{fffd}');
                                continue;
                            }
                            // `continue` obligatorio: hex4 ya dejó el cursor tras el
                            // escape (el `self.i += 1` común descartaría el byte siguiente).
                            out.push(char::from_u32(cp).unwrap_or('\u{fffd}'));
                            continue;
                        }
                        other => return self.err(&format!("escape inválido: {}", other as char)),
                    }
                    self.i += 1;
                }
                _ if c < 0x20 => return self.err("caracter de control crudo en cadena"),
                _ => {
                    // UTF-8: copiar la secuencia de bytes del carácter
                    let ch_start = self.i;
                    self.i += 1;
                    while self.cur().map_or(false, |c| c & 0xC0 == 0x80) {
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
        self.enter()?;
        let r = self.arr_body();
        self.depth -= 1;
        r
    }

    fn arr_body(&mut self) -> Result<Value, String> {
        self.i += 1; // '['
        let mut out = vec![];
        self.ws();
        if self.cur() == Some(b']') {
            self.i += 1;
            return Ok(Value::Arr(out));
        }
        loop {
            self.ws();
            out.push(self.value()?);
            self.ws();
            match self.cur() {
                None => return self.err("array sin cerrar"),
                Some(b',') => {
                    self.i += 1;
                    self.ws();
                    if self.cur() == Some(b']') {
                        return self.err("coma final en array");
                    }
                }
                Some(b']') => {
                    self.i += 1;
                    return Ok(Value::Arr(out));
                }
                Some(c) => return self.err(&format!("se esperaba ',' o ']', llegó '{}'", c as char)),
            }
        }
    }

    fn obj(&mut self) -> Result<Value, String> {
        self.enter()?;
        let r = self.obj_body();
        self.depth -= 1;
        r
    }

    fn obj_body(&mut self) -> Result<Value, String> {
        self.i += 1; // '{'
        let mut out: Vec<(String, Value)> = vec![];
        self.ws();
        if self.cur() == Some(b'}') {
            self.i += 1;
            return Ok(Value::Obj(out));
        }
        loop {
            self.ws();
            if self.cur() != Some(b'"') {
                return self.err("clave de objeto: se esperaba cadena doble");
            }
            let k = self.string()?;
            self.ws();
            if self.cur() != Some(b':') {
                return self.err("se esperaba ':' tras la clave");
            }
            self.i += 1;
            self.ws();
            let v = self.value()?;
            out.push((k, v));
            self.ws();
            match self.cur() {
                None => return self.err("objeto sin cerrar"),
                Some(b',') => {
                    self.i += 1;
                    self.ws();
                    if self.cur() == Some(b'}') {
                        return self.err("coma final en objeto");
                    }
                }
                Some(b'}') => {
                    self.i += 1;
                    return Ok(Value::Obj(out));
                }
                Some(c) => {
                    return self.err(&format!("se esperaba ',' o '}}', llegó '{}'", c as char))
                }
            }
        }
    }

    /// Guarda de pila antes de descender a un contenedor.
    fn enter(&mut self) -> Result<(), String> {
        self.depth += 1;
        if self.depth > MAX_DEPTH {
            self.too_deep = true;
            return self.err("anidación excesiva");
        }
        Ok(())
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
        assert_eq!(
            parse("[1, 2]").unwrap(),
            Value::Arr(vec![Value::Int(1), Value::Int(2)])
        );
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
        assert!(parse(r#"{"a": 1,}"#).is_err()); // coma final en objeto
        assert!(parse("[1, 2,]").is_err()); // coma final en array
        assert!(parse("{'a': 1}").is_err()); // comilla simple
        assert!(parse(r#"{"a": 1} extra"#).is_err()); // basura tras raíz
        assert!(parse("[1, 2").is_err()); // sin cerrar
        assert!(parse("").is_err()); // vacío
        assert!(parse("NaN").is_err()); // desviación declarada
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

    /// Gramática numérica de `json.loads`: lo que Python rechaza, aquí también.
    #[test]
    fn gramatica_numerica_fiel_a_python() {
        for bad in ["01", "-01", "00", "1.", "1.e5", ".5", "+1", "1e", "1e+", "-", "0x1", "1_0"] {
            assert!(parse_json(bad).is_err(), "Python rechaza {:?}", bad);
            assert!(parse(bad).is_err());
        }
        assert_eq!(parse_json("0").unwrap(), Value::Int(0));
        assert_eq!(parse_json("-0").unwrap(), Value::Int(0));
        assert_eq!(parse_json("1E+2").unwrap(), Value::Float(100.0));
        assert_eq!(parse_json("1e-400").unwrap(), Value::Float(0.0)); // subnormal → 0
        assert_eq!(parse_json("1e400").unwrap(), Value::Float(f64::INFINITY));
    }

    /// Caracteres de control crudos dentro de cadenas: error en Python (strict).
    #[test]
    fn control_crudo_en_cadena_rechazado() {
        assert!(parse_json("\"a\tb\"").is_err());
        assert!(parse_json("\"a\nb\"").is_err());
        assert_eq!(parse_json(r#""a\tb""#).unwrap(), Value::Str("a\tb".into()));
    }

    /// Literales no finitos: aceptados solo en el modo de clasificación.
    #[test]
    fn no_finitos_segun_modo() {
        let nan = |v: &Value| matches!(v, Value::Float(x) if x.is_nan());
        assert!(nan(&parse_json("NaN").unwrap()));
        assert_eq!(parse_json("Infinity").unwrap(), Value::Float(f64::INFINITY));
        assert_eq!(
            parse_json("-Infinity").unwrap(),
            Value::Float(f64::NEG_INFINITY)
        );
        let arr = parse_json("[NaN, Infinity]").unwrap();
        match &arr {
            Value::Arr(a) => {
                assert!(nan(&a[0]));
                assert_eq!(a[1], Value::Float(f64::INFINITY));
            }
            other => panic!("se esperaba array, llegó {:?}", other),
        }
        assert!(parse("NaN").is_err());
        assert!(parse("Infinity").is_err());
        assert!(parse_json("NaNx").is_err());
        assert!(parse_json("Infinit").is_err());
    }

    /// Anidación extrema: error tipado, nunca desbordamiento de pila.
    #[test]
    fn anidacion_excesiva_es_error_tipado() {
        let deep = "[".repeat(500_000) + "]";
        assert_eq!(parse_json(&deep).unwrap_err(), JsonError::TooDeep);
        let deep_obj = "{\"a\":".repeat(5000) + "1" + &"}".repeat(5000);
        assert_eq!(parse_json(&deep_obj).unwrap_err(), JsonError::TooDeep);
        // Por debajo del límite: parsea normal.
        let ok = "[".repeat(MAX_DEPTH - 1) + &"]".repeat(MAX_DEPTH - 1);
        assert!(parse_json(&ok).is_ok());
    }

    /// Entero fuera de rango i64: defecto tipado (Python lo acepta).
    #[test]
    fn entero_gigante_es_defecto_tipado() {
        assert_eq!(
            parse_json("12345678901234567890123").unwrap_err(),
            JsonError::BigInt("12345678901234567890123".to_string())
        );
        assert_eq!(
            parse_json("{\"n\": 9223372036854775808}").unwrap_err(),
            JsonError::BigInt("9223372036854775808".to_string())
        );
        assert_eq!(parse_json("9223372036854775807").unwrap(), Value::Int(i64::MAX));
        // Un error de sintaxis posterior manda sobre el defecto no fatal.
        assert!(matches!(
            parse_json("[12345678901234567890123,]").unwrap_err(),
            JsonError::Syntax(_)
        ));
    }

    /// Sustitutos UTF-16: los pares se combinan; los huérfanos son un defecto tipado.
    #[test]
    fn sustitutos_utf16() {
        assert_eq!(parse_json(r#""😀""#).unwrap(), Value::Str("😀".to_string()));
        assert_eq!(parse_json(r#""\ud83d\ude00""#).unwrap(), Value::Str("😀".to_string()));
        assert_eq!(
            parse_json(r#"["\ud800"]"#).unwrap_err(),
            JsonError::LoneSurrogate
        );
        assert_eq!(
            parse_json(r#"["\udc00"]"#).unwrap_err(),
            JsonError::LoneSurrogate
        );
        // Alto seguido de un escape que NO es un bajo válido: el huérfano se
        // cuenta y el resto de la sintaxis se sigue validando.
        assert_eq!(
            parse_json(r#"["\ud800\u0041"]"#).unwrap_err(),
            JsonError::LoneSurrogate
        );
        assert!(matches!(
            parse_json(r#"["\ud800 x"#).unwrap_err(),
            JsonError::Syntax(_)
        ));
    }

    /// Regresión (defecto del slice 1 hallado en la revisión XLIII): tras un
    /// `\uXXXX` normal se descartaba el carácter siguiente.
    #[test]
    fn escape_u_no_descarta_el_siguiente_caracter() {
        assert_eq!(parse_json(r#""\u00e9x""#).unwrap(), Value::Str("éx".to_string()));
        assert_eq!(parse(r#""\u00f1!""#).unwrap(), Value::Str("ñ!".to_string()));
        assert_eq!(
            parse_json(r#"{"k\u00e9y": "v\u00e1l"}"#).unwrap(),
            Value::Obj(vec![("kéy".to_string(), Value::Str("vál".to_string()))])
        );
        assert_eq!(
            parse_json(r#""\u0041\u0042""#).unwrap(),
            Value::Str("AB".to_string())
        );
    }

    /// El defecto del sustituto tiene prioridad sobre el del entero gigante
    /// (Python falla primero al codificar a UTF-8).
    #[test]
    fn scan_prioriza_sustituto_sobre_entero_gigante() {
        let (_, nonfatal) = scan(r#"[12345678901234567890123, "\ud800"]"#, true).unwrap();
        assert_eq!(nonfatal, Some(JsonError::LoneSurrogate));
    }
}
