let mask32 = 0xFFFFFFFF

let iv = [|
  0x6A09E667; 0xBB67AE85; 0x3C6EF372; 0xA54FF53A;
  0x510E527F; 0x9B05688C; 0x1F83D9AB; 0x5BE0CD19
|]

let msg_perm = [| 2; 6; 3; 10; 7; 0; 4; 13; 1; 11; 12; 5; 9; 14; 15; 8 |]

let flag_chunk_start = 1
let flag_chunk_end = 2
let flag_parent = 4
let flag_root = 8

let[@inline always] rotr32 x n =
  ((x lsr n) lor (x lsl (32 - n))) land mask32

let[@inline always] load_u32_le buf p =
  (Bytes.get_uint8 buf p)
  lor ((Bytes.get_uint8 buf (p + 1)) lsl 8)
  lor ((Bytes.get_uint8 buf (p + 2)) lsl 16)
  lor ((Bytes.get_uint8 buf (p + 3)) lsl 24)

let[@inline always] g_fn st a b c d mx my =
  let sa = (st.(a) + st.(b) + mx) land mask32 in
  st.(a) <- sa;
  let sd = rotr32 (st.(d) lxor sa) 16 in
  st.(d) <- sd;
  let sc = (st.(c) + sd) land mask32 in
  st.(c) <- sc;
  let sb = rotr32 (st.(b) lxor sc) 12 in
  st.(b) <- sb;
  let sa = (sa + sb + my) land mask32 in
  st.(a) <- sa;
  let sd = rotr32 (sd lxor sa) 8 in
  st.(d) <- sd;
  let sc = (sc + sd) land mask32 in
  st.(c) <- sc;
  st.(b) <- rotr32 (sb lxor sc) 7

let blake3_compress st m tmp cv block_words counter block_len flags out =
  for i = 0 to 7 do st.(i) <- cv.(i) done;
  st.(8) <- iv.(0); st.(9) <- iv.(1); st.(10) <- iv.(2); st.(11) <- iv.(3);
  st.(12) <- counter land mask32;
  st.(13) <- (counter lsr 32) land mask32;
  st.(14) <- block_len;
  st.(15) <- flags;
  for i = 0 to 15 do m.(i) <- block_words.(i) done;
  for r = 0 to 6 do
    g_fn st 0 4 8  12 m.(0)  m.(1);
    g_fn st 1 5 9  13 m.(2)  m.(3);
    g_fn st 2 6 10 14 m.(4)  m.(5);
    g_fn st 3 7 11 15 m.(6)  m.(7);
    g_fn st 0 5 10 15 m.(8)  m.(9);
    g_fn st 1 6 11 12 m.(10) m.(11);
    g_fn st 2 7 8  13 m.(12) m.(13);
    g_fn st 3 4 9  14 m.(14) m.(15);
    if r < 6 then begin
      for i = 0 to 15 do tmp.(i) <- m.(msg_perm.(i)) done;
      for i = 0 to 15 do m.(i) <- tmp.(i) done
    end
  done;
  for i = 0 to 7 do
    out.(i) <- st.(i) lxor st.(i + 8);
    out.(i + 8) <- st.(i + 8) lxor cv.(i)
  done

let hash_chunk_1024 st m tmp words out buf chunk_off chunk_counter out_cv =
  for i = 0 to 7 do out_cv.(i) <- iv.(i) done;
  for b = 0 to 15 do
    let bp = chunk_off + b * 64 in
    for i = 0 to 15 do words.(i) <- load_u32_le buf (bp + i * 4) done;
    let fl = (if b = 0 then flag_chunk_start else 0) lor (if b = 15 then flag_chunk_end else 0) in
    blake3_compress st m tmp out_cv words chunk_counter 64 fl out;
    for i = 0 to 7 do out_cv.(i) <- out.(i) done
  done

let () =
  let buf_len = 1_048_576 in
  let buf = Bytes.make buf_len '\000' in
  for i = 0 to buf_len - 1 do
    Bytes.set_uint8 buf i (((i * 31 + 17) lxor (i lsr 7)) land 0xFF)
  done;
  let st = Array.make 16 0 in
  let m = Array.make 16 0 in
  let tmp = Array.make 16 0 in
  let words = Array.make 16 0 in
  let out = Array.make 16 0 in
  let new_cv = Array.make 8 0 in
  let cv_stack = Array.init 54 (fun _ -> Array.make 8 0) in
  let stack_len = ref 0 in
  let chunk_counter = ref 0 in
  for _ = 0 to 127 do
    let off = ref 0 in
    while !off < buf_len do
      hash_chunk_1024 st m tmp words out buf !off !chunk_counter new_cv;
      incr chunk_counter;
      let total_chunks = ref !chunk_counter in
      while !total_chunks land 1 = 0 do
        decr stack_len;
        let top = cv_stack.(!stack_len) in
        for i = 0 to 7 do words.(i) <- top.(i) done;
        for i = 0 to 7 do words.(8 + i) <- new_cv.(i) done;
        let fl = flag_parent lor (if !total_chunks = 131_072 && !stack_len = 0 then flag_root else 0) in
        blake3_compress st m tmp iv words 0 64 fl out;
        for i = 0 to 7 do new_cv.(i) <- out.(i) done;
        total_chunks := !total_chunks lsr 1
      done;
      let dst = cv_stack.(!stack_len) in
      for i = 0 to 7 do dst.(i) <- new_cv.(i) done;
      incr stack_len;
      off := !off + 1024
    done
  done;
  print_string "RESULT=";
  let root = cv_stack.(0) in
  for i = 0 to 7 do
    let w = root.(i) in
    Printf.printf "%02x%02x%02x%02x"
      (w land 0xFF) ((w lsr 8) land 0xFF) ((w lsr 16) land 0xFF) ((w lsr 24) land 0xFF)
  done;
  print_char '\n'
