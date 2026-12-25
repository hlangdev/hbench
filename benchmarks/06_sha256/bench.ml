let mask32 = 0xFFFFFFFF

let k_tbl = [|
  0x428a2f98; 0x71374491; 0xb5c0fbcf; 0xe9b5dba5; 0x3956c25b; 0x59f111f1; 0x923f82a4; 0xab1c5ed5;
  0xd807aa98; 0x12835b01; 0x243185be; 0x550c7dc3; 0x72be5d74; 0x80deb1fe; 0x9bdc06a7; 0xc19bf174;
  0xe49b69c1; 0xefbe4786; 0x0fc19dc6; 0x240ca1cc; 0x2de92c6f; 0x4a7484aa; 0x5cb0a9dc; 0x76f988da;
  0x983e5152; 0xa831c66d; 0xb00327c8; 0xbf597fc7; 0xc6e00bf3; 0xd5a79147; 0x06ca6351; 0x14292967;
  0x27b70a85; 0x2e1b2138; 0x4d2c6dfc; 0x53380d13; 0x650a7354; 0x766a0abb; 0x81c2c92e; 0x92722c85;
  0xa2bfe8a1; 0xa81a664b; 0xc24b8b70; 0xc76c51a3; 0xd192e819; 0xd6990624; 0xf40e3585; 0x106aa070;
  0x19a4c116; 0x1e376c08; 0x2748774c; 0x34b0bcb5; 0x391c0cb3; 0x4ed8aa4a; 0x5b9cca4f; 0x682e6ff3;
  0x748f82ee; 0x78a5636f; 0x84c87814; 0x8cc70208; 0x90befffa; 0xa4506ceb; 0xbef9a3f7; 0xc67178f2
|]

let[@inline always] rotr32 x n =
  ((x lsr n) lor (x lsl (32 - n))) land mask32

type sha256 = {
  h : int array;
  w : int array;
  buf : bytes;
  mutable buf_len : int;
  mutable total_len : int;
}

let sha256_init () = {
  h = [| 0x6a09e667; 0xbb67ae85; 0x3c6ef372; 0xa54ff53a;
         0x510e527f; 0x9b05688c; 0x1f83d9ab; 0x5be0cd19 |];
  w = Array.make 64 0;
  buf = Bytes.make 64 '\000';
  buf_len = 0;
  total_len = 0;
}

let sha256_compress s blk off =
  let w = s.w in
  for i = 0 to 15 do
    let p = off + (i lsl 2) in
    let b0 = Bytes.get_uint8 blk p in
    let b1 = Bytes.get_uint8 blk (p + 1) in
    let b2 = Bytes.get_uint8 blk (p + 2) in
    let b3 = Bytes.get_uint8 blk (p + 3) in
    w.(i) <- (b0 lsl 24) lor (b1 lsl 16) lor (b2 lsl 8) lor b3
  done;
  for i = 16 to 63 do
    let w15 = w.(i - 15) in
    let s0 = rotr32 w15 7 lxor rotr32 w15 18 lxor (w15 lsr 3) in
    let w2 = w.(i - 2) in
    let s1 = rotr32 w2 17 lxor rotr32 w2 19 lxor (w2 lsr 10) in
    w.(i) <- (w.(i - 16) + s0 + w.(i - 7) + s1) land mask32
  done;
  let h = s.h in
  let a = ref h.(0) and b = ref h.(1) and c = ref h.(2) and d = ref h.(3) in
  let e = ref h.(4) and f = ref h.(5) and g = ref h.(6) and hh = ref h.(7) in
  for i = 0 to 63 do
    let ev = !e and fv = !f and gv = !g in
    let av = !a and bv = !b and cv = !c in
    let s1 = rotr32 ev 6 lxor rotr32 ev 11 lxor rotr32 ev 25 in
    let ch = (ev land fv) lxor ((ev lxor mask32) land gv) in
    let t1 = (!hh + s1 + ch + k_tbl.(i) + w.(i)) land mask32 in
    let s0 = rotr32 av 2 lxor rotr32 av 13 lxor rotr32 av 22 in
    let maj = (av land bv) lxor (av land cv) lxor (bv land cv) in
    let t2 = (s0 + maj) land mask32 in
    hh := gv; g := fv; f := ev; e := (!d + t1) land mask32;
    d := cv; c := bv; b := av; a := (t1 + t2) land mask32
  done;
  h.(0) <- (h.(0) + !a) land mask32;
  h.(1) <- (h.(1) + !b) land mask32;
  h.(2) <- (h.(2) + !c) land mask32;
  h.(3) <- (h.(3) + !d) land mask32;
  h.(4) <- (h.(4) + !e) land mask32;
  h.(5) <- (h.(5) + !f) land mask32;
  h.(6) <- (h.(6) + !g) land mask32;
  h.(7) <- (h.(7) + !hh) land mask32

let sha256_update s data len =
  s.total_len <- s.total_len + len;
  let off = ref 0 in
  if s.buf_len > 0 then begin
    let need = 64 - s.buf_len in
    let take = if len < need then len else need in
    Bytes.blit data 0 s.buf s.buf_len take;
    s.buf_len <- s.buf_len + take;
    off := take;
    if s.buf_len = 64 then begin
      sha256_compress s s.buf 0;
      s.buf_len <- 0
    end
  end;
  while !off + 64 <= len do
    sha256_compress s data !off;
    off := !off + 64
  done;
  if !off < len then begin
    let rem = len - !off in
    Bytes.blit data !off s.buf s.buf_len rem;
    s.buf_len <- s.buf_len + rem
  end

let sha256_finish s =
  let bits = Int64.mul (Int64.of_int s.total_len) 8L in
  Bytes.set_uint8 s.buf s.buf_len 0x80;
  s.buf_len <- s.buf_len + 1;
  if s.buf_len > 56 then begin
    while s.buf_len < 64 do
      Bytes.set_uint8 s.buf s.buf_len 0;
      s.buf_len <- s.buf_len + 1
    done;
    sha256_compress s s.buf 0;
    s.buf_len <- 0
  end;
  while s.buf_len < 56 do
    Bytes.set_uint8 s.buf s.buf_len 0;
    s.buf_len <- s.buf_len + 1
  done;
  for i = 0 to 7 do
    let v = Int64.to_int (Int64.logand (Int64.shift_right_logical bits (56 - i * 8)) 0xFFL) in
    Bytes.set_uint8 s.buf (56 + i) v
  done;
  sha256_compress s s.buf 0;
  let out = Bytes.make 32 '\000' in
  for i = 0 to 7 do
    let hi = s.h.(i) in
    Bytes.set_uint8 out (i * 4) ((hi lsr 24) land 0xFF);
    Bytes.set_uint8 out (i * 4 + 1) ((hi lsr 16) land 0xFF);
    Bytes.set_uint8 out (i * 4 + 2) ((hi lsr 8) land 0xFF);
    Bytes.set_uint8 out (i * 4 + 3) (hi land 0xFF)
  done;
  out

let () =
  let chunk_len = 1_048_576 in
  let chunk = Bytes.make chunk_len '\000' in
  for i = 0 to chunk_len - 1 do
    Bytes.set_uint8 chunk i (((i * 31 + 17) lxor (i lsr 7)) land 0xFF)
  done;
  let st = sha256_init () in
  for _ = 1 to 128 do
    sha256_update st chunk chunk_len
  done;
  let digest = sha256_finish st in
  print_string "RESULT=";
  for i = 0 to 31 do
    Printf.printf "%02x" (Bytes.get_uint8 digest i)
  done;
  print_char '\n'
