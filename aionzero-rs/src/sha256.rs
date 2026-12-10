//! SHA-256 (FIPS 180-4) — implementación propia, CERO dependencias.
//!
//! Por qué propio y no una crate: el criterio R1 del puerto Rust (changelog XV)
//! exige build offline sin crates.io. SHA-256 es un estándar público con
//! vectores de prueba oficiales → correctitud verificable (AK1: vectores
//! oficiales + diferencial contra `hashlib.sha256` de Python).
//!
//! Uso típico (capa intake): `sha256_hex(b"payload")`.

/// IV: partes fraccionarias de las raíces cuadradas de los 8 primeros primos.
const H0: [u32; 8] = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c,
    0x1f83d9ab, 0x5be0cd19,
];

/// Constantes de redondeo: partes fraccionarias de las raíces cúbicas de los
/// 64 primeros primos.
const K: [u32; 64] = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1,
    0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
    0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147,
    0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
    0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
    0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

/// Hasher incremental de SHA-256.
#[derive(Clone)]
pub struct Sha256 {
    state: [u32; 8],
    buffer: [u8; 64],
    buf_len: usize,
    total_len: u64,
}

impl Sha256 {
    pub fn new() -> Self {
        Sha256 { state: H0, buffer: [0; 64], buf_len: 0, total_len: 0 }
    }

    /// Absorbe bytes. Incrementalmente (streaming).
    pub fn update(&mut self, data: &[u8]) {
        self.total_len = self.total_len.wrapping_add(data.len() as u64);
        let mut i = 0;
        if self.buf_len > 0 {
            let take = (64 - self.buf_len).min(data.len());
            self.buffer[self.buf_len..self.buf_len + take].copy_from_slice(&data[..take]);
            self.buf_len += take;
            i = take;
            if self.buf_len == 64 {
                let block = self.buffer;
                self.compress(&block);
                self.buf_len = 0;
            }
        }
        while i + 64 <= data.len() {
            let mut block = [0u8; 64];
            block.copy_from_slice(&data[i..i + 64]);
            self.compress(&block);
            i += 64;
        }
        if i < data.len() {
            let rem = data.len() - i;
            self.buffer[..rem].copy_from_slice(&data[i..]);
            self.buf_len = rem;
        }
    }

    /// Termina y devuelve el digest de 32 bytes (consume el hasher).
    pub fn finalize(mut self) -> [u8; 32] {
        let total_bits = self.total_len.wrapping_mul(8);
        let mut rem = self.buf_len;
        self.buffer[rem] = 0x80;
        rem += 1;
        if rem > 56 {
            for b in self.buffer[rem..].iter_mut() {
                *b = 0;
            }
            let block = self.buffer; // copy: evita borrow conflict con &mut self
            self.compress(&block);
            rem = 0;
        }
        for b in self.buffer[rem..56].iter_mut() {
            *b = 0;
        }
        self.buffer[56..64].copy_from_slice(&total_bits.to_be_bytes());
        let block = self.buffer;
        self.compress(&block);
        let mut out = [0u8; 32];
        for (i, word) in self.state.iter().enumerate() {
            out[i * 4..i * 4 + 4].copy_from_slice(&word.to_be_bytes());
        }
        out
    }

    fn compress(&mut self, block: &[u8; 64]) {
        let mut w = [0u32; 64];
        for i in 0..16 {
            w[i] = u32::from_be_bytes([
                block[i * 4],
                block[i * 4 + 1],
                block[i * 4 + 2],
                block[i * 4 + 3],
            ]);
        }
        for i in 16..64 {
            let s0 =
                w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 =
                w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }
        let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut h] = self.state;
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let temp1 = h
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(K[i])
                .wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let temp2 = s0.wrapping_add(maj);
            h = g;
            g = f;
            f = e;
            e = d.wrapping_add(temp1);
            d = c;
            c = b;
            b = a;
            a = temp1.wrapping_add(temp2);
        }
        let st = &mut self.state;
        st[0] = st[0].wrapping_add(a);
        st[1] = st[1].wrapping_add(b);
        st[2] = st[2].wrapping_add(c);
        st[3] = st[3].wrapping_add(d);
        st[4] = st[4].wrapping_add(e);
        st[5] = st[5].wrapping_add(f);
        st[6] = st[6].wrapping_add(g);
        st[7] = st[7].wrapping_add(h);
    }
}

/// SHA-256 de un buffer en un solo paso.
pub fn sha256(data: &[u8]) -> [u8; 32] {
    let mut h = Sha256::new();
    h.update(data);
    h.finalize()
}

/// Hexadecimal lowercase de bytes arbitrarios.
pub fn to_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut s = String::with_capacity(bytes.len() * 2);
    for b in bytes {
        s.push(HEX[(b >> 4) as usize] as char);
        s.push(HEX[(b & 0x0f) as usize] as char);
    }
    s
}

/// SHA-256 en hexadecimal lowercase (64 caracteres).
pub fn sha256_hex(data: &[u8]) -> String {
    to_hex(&sha256(data))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Vectores oficiales FIPS 180-4 / apéndice de prueba (AK1).
    #[test]
    fn test_official_vectors() {
        assert_eq!(
            sha256_hex(b""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );
        assert_eq!(
            sha256_hex(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        assert_eq!(
            sha256_hex(b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
            "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
        );
    }

    /// Frontera de bloque: 55 / 56 / 64 / 65 bytes (cruce de padding).
    #[test]
    fn test_block_boundaries() {
        for n in [55usize, 56, 63, 64, 65, 119, 120] {
            let data = vec![b'a'; n];
            let mut h = Sha256::new();
            h.update(&data);
            let streamed = h.finalize();
            assert_eq!(streamed, sha256(&data), "streaming != un-paso en n={}", n);
        }
    }

    /// Update incremental byte a byte == un solo update (AK1 invariante).
    #[test]
    fn test_incremental_equivalence() {
        let data = b"el camino recorrido en trozos debe coincidir con el camino entero";
        let mut h = Sha256::new();
        for &b in data {
            h.update(&[b]);
        }
        assert_eq!(h.finalize(), sha256(data));
    }

    /// Multi-bloque: 1 millón de 'a' (vector clásico, costoso pero decisivo).
    #[test]
    fn test_million_a() {
        let mut h = Sha256::new();
        let chunk = vec![b'a'; 1000];
        for _ in 0..1000 {
            h.update(&chunk);
        }
        assert_eq!(
            to_hex(&h.finalize()),
            "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"
        );
    }

    /// Diferencial contra `hashlib.sha256` de Python (AK1): corpus con
    /// Unicode, saltos de línea y textos del dominio AION. Los hashes de la
    /// derecha se generaron con Python 3 (mismo UTF-8 que entrega Rust).
    #[test]
    fn test_differential_vs_python_hashlib() {
        let cases: &[(&[u8], &str)] = &[
            (b"hola", "b221d9dbb083a7f33428d7c2a3c3198ae925614d70210e28716ccaa7cd4ddb79"),
            (
                b"fn square : ( -> &{} = mul($1, $1)",
                "49e6eb95c23c403a2f793a4fcdff499aff35fc2bb308e02de39d16fe1c89742f",
            ),
            (
                "áéíóúñ".as_bytes(),
                "da90f73974bdf1ced45f4413349c5e08f1efcbeb4992d87f78c7b7ee9629f0dc",
            ),
            (
                b"l\xc3\xadnea1\nl\xc3\xadnea2\n",
                "02065afe9f7d5236b51c83759767c3f6218e84516849072b27882bc2b879a180",
            ),
            (
                b"@use std/core@1 (add)",
                "2134b748a481937b95284807c5074e07091e7dcc220ce4d349794ab4a0f7f5c2",
            ),
        ];
        for (data, expected) in cases {
            assert_eq!(sha256_hex(data), *expected, "diferencial para {:?}", data);
        }
    }
}