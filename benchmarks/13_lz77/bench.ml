let corpus_len = 16 * 1024 * 1024
let hash_size = 65536
let max_dist = 32767
let max_match = 131
let mask32 = 0xFFFFFFFF

let[@inline always] load_u32_le buf p =
  (Bytes.get_uint8 buf p)
  lor ((Bytes.get_uint8 buf (p + 1)) lsl 8)
  lor ((Bytes.get_uint8 buf (p + 2)) lsl 16)
  lor ((Bytes.get_uint8 buf (p + 3)) lsl 24)

let[@inline always] hash4 v =
  ((v * 2654435761) land mask32) lsr 16

let lz77_compress src n dst =
  let ht = Array.make hash_size (-1) in
  let ip = ref 0 in
  let op = ref 0 in
  let lit_start = ref 0 in
  while !ip + 4 <= n do
    let ip_v = !ip in
    let h = hash4 (load_u32_le src ip_v) in
    let cand = ht.(h) in
    ht.(h) <- ip_v;
    let best_len = ref 0 in
    let best_dist = ref 0 in
    if cand >= 0 && ip_v > cand && ip_v - cand <= max_dist then begin
      let dist = ip_v - cand in
      let max_l = let r = n - ip_v in if r > max_match then max_match else r in
      let mlen = ref 0 in
      while !mlen < max_l && Bytes.get_uint8 src (cand + !mlen) = Bytes.get_uint8 src (ip_v + !mlen) do
        incr mlen
      done;
      if !mlen >= 4 then begin
        best_len := !mlen;
        best_dist := dist
      end
    end;
    if !best_len >= 4 then begin
      while !lit_start < ip_v do
        let chunk = let r = ip_v - !lit_start in if r > 128 then 128 else r in
        Bytes.set_uint8 dst !op (chunk - 1);
        incr op;
        Bytes.blit src !lit_start dst !op chunk;
        op := !op + chunk;
        lit_start := !lit_start + chunk
      done;
      Bytes.set_uint8 dst !op (128 + (!best_len - 4));
      Bytes.set_uint8 dst (!op + 1) (!best_dist land 0xFF);
      Bytes.set_uint8 dst (!op + 2) ((!best_dist lsr 8) land 0xFF);
      op := !op + 3;
      let next_ip = ip_v + !best_len in
      let cur = ref (ip_v + 1) in
      while !cur < next_ip && !cur + 4 <= n do
        ht.(hash4 (load_u32_le src !cur)) <- !cur;
        incr cur
      done;
      ip := next_ip;
      lit_start := next_ip
    end else
      ip := ip_v + 1
  done;
  while !lit_start < n do
    let chunk = let r = n - !lit_start in if r > 128 then 128 else r in
    Bytes.set_uint8 dst !op (chunk - 1);
    incr op;
    Bytes.blit src !lit_start dst !op chunk;
    op := !op + chunk;
    lit_start := !lit_start + chunk
  done;
  !op

let lz77_decompress src comp_len dst =
  let ip = ref 0 in
  let op = ref 0 in
  while !ip < comp_len do
    let tag = Bytes.get_uint8 src !ip in
    incr ip;
    if tag < 128 then begin
      let len = tag + 1 in
      Bytes.blit src !ip dst !op len;
      ip := !ip + len;
      op := !op + len
    end else begin
      let len = (tag - 128) + 4 in
      let dist = Bytes.get_uint8 src !ip lor (Bytes.get_uint8 src (!ip + 1) lsl 8) in
      ip := !ip + 2;
      let match_pos = !op - dist in
      let op_v = !op in
      for k = 0 to len - 1 do
        Bytes.set_uint8 dst (op_v + k) (Bytes.get_uint8 dst (match_pos + k))
      done;
      op := op_v + len
    end
  done;
  !op

let () =
  let src = Bytes.make corpus_len '\000' in
  let comp = Bytes.make (corpus_len + corpus_len / 32 + 64) '\000' in
  let dec = Bytes.make corpus_len '\000' in
  let phrase = "GET /api/v2/telemetry/frame?engine=bitters&shader=spirv16&pass=deferred HTTP/1.1\n" in
  let plen = String.length phrase in
  let rng = ref 0x123456789ABCDEF0L in
  let pos = ref 0 in
  while !pos < corpus_len do
    rng := Int64.add !rng 0x9E3779B97F4A7C15L;
    let z = !rng in
    let z = Int64.mul (Int64.logxor z (Int64.shift_right_logical z 30)) 0xBF58476D1CE4E5B9L in
    let z = Int64.mul (Int64.logxor z (Int64.shift_right_logical z 27)) 0x94D049BB133111EBL in
    let z = Int64.logxor z (Int64.shift_right_logical z 31) in
    let p = !pos in
    if Int64.logand z 3L <> 0L then begin
      let take = let r = corpus_len - p in if r > plen then plen else r in
      Bytes.blit_string phrase 0 src p take;
      if take > 12 then begin
        let d = Int64.to_int (Int64.logand (Int64.shift_right_logical z 4) 7L) in
        Bytes.set_uint8 src (p + 11) (48 + d)
      end;
      pos := p + take
    end else begin
      let run = 8 + Int64.to_int (Int64.logand (Int64.shift_right_logical z 8) 15L) in
      let run = let r = corpus_len - p in if run > r then r else run in
      for k = 0 to run - 1 do
        let sh = (k land 7) * 8 in
        let b = (Int64.to_int (Int64.shift_right_logical z sh) lxor (p + k)) land 0xFF in
        Bytes.set_uint8 src (p + k) b
      done;
      pos := p + run
    end
  done;
  let comp_len = lz77_compress src corpus_len comp in
  let dec_len = lz77_decompress comp comp_len dec in
  if dec_len <> corpus_len || not (Bytes.equal src dec) then exit 1;
  let h = ref 0xcbf29ce484222325L in
  let prime = 1099511628211L in
  for i = 0 to corpus_len - 1 do
    h := Int64.mul (Int64.logxor !h (Int64.of_int (Bytes.get_uint8 dec i))) prime
  done;
  Printf.printf "RESULT=%d:%Lu\n" comp_len !h
