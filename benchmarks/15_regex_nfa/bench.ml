let op_char  = 0
let op_range = 1
let op_any   = 2
let op_split = 3
let op_jmp   = 4
let op_match = 5

let prog_op = [|
  op_split; op_any; op_jmp;
  op_split; op_char; op_char; op_char; op_jmp; op_char; op_char; op_char; op_char;
  op_range; op_split;
  op_char;
  op_range; op_split;
  op_split; op_char; op_char; op_jmp; op_char; op_char;
  op_split; op_range; op_jmp; op_range; op_split;
  op_match
|]

let prog_c1 = [|
  0; 0; 0;
  0; Char.code 'e'; Char.code 'r'; Char.code 'r'; 0; Char.code 'w'; Char.code 'a'; Char.code 'r'; Char.code 'n';
  Char.code '0'; 0;
  Char.code ':';
  Char.code 'a'; 0;
  0; Char.code 'd'; Char.code 'x'; 0; Char.code 'v'; Char.code 'k';
  0; Char.code '0'; 0; Char.code 'a'; 0;
  0
|]

let prog_c2 = [|
  0; 0; 0;
  0; 0; 0; 0; 0; 0; 0; 0; 0;
  Char.code '9'; 0;
  0;
  Char.code 'z'; 0;
  0; 0; 0; 0; 0; 0;
  0; Char.code '9'; 0; Char.code 'f'; 0;
  0
|]

let prog_x = [|
  3; 0; 0;
  4; 0; 0; 0; 12; 0; 0; 0; 0;
  0; 12;
  0;
  0; 15;
  18; 0; 0; 23; 0; 0;
  24; 0; 27; 0; 23;
  0
|]

let prog_y = [|
  1; 0; 0;
  8; 0; 0; 0; 0; 0; 0; 0; 0;
  0; 14;
  0;
  0; 17;
  21; 0; 0; 0; 0; 0;
  26; 0; 0; 0; 28;
  0
|]

let num_states = 29
let num_lines = 400_000
let line_len = 64

let add_state stack list len visited gen pc =
  stack.(0) <- pc;
  let sp = ref 1 in
  while !sp > 0 do
    decr sp;
    let s = stack.(!sp) in
    if visited.(s) <> gen then begin
      visited.(s) <- gen;
      let op = prog_op.(s) in
      if op = op_split then begin
        stack.(!sp) <- prog_y.(s);
        stack.(!sp + 1) <- prog_x.(s);
        sp := !sp + 2
      end else if op = op_jmp then begin
        stack.(!sp) <- prog_x.(s);
        incr sp
      end else begin
        list.(!len) <- s;
        incr len
      end
    end
  done

let nfa_match line stack cur nxt visited gen_io =
  let cur_len = ref 0 in
  incr gen_io;
  add_state stack cur cur_len visited !gen_io 0;
  let matched = ref false in
  let i = ref 0 in
  while !i < line_len && not !matched && !cur_len > 0 do
    let ch = Bytes.get_uint8 line !i in
    let nxt_len = ref 0 in
    incr gen_io;
    let gen = !gen_io in
    let k = ref 0 in
    while !k < !cur_len && not !matched do
      let s = cur.(!k) in
      let op = prog_op.(s) in
      if op = op_match then
        matched := true
      else if op = op_char then begin
        if ch = prog_c1.(s) then add_state stack nxt nxt_len visited gen (s + 1)
      end else if op = op_range then begin
        if ch >= prog_c1.(s) && ch <= prog_c2.(s) then add_state stack nxt nxt_len visited gen (s + 1)
      end else if op = op_any then
        add_state stack nxt nxt_len visited gen (s + 1);
      incr k
    done;
    if not !matched then begin
      let nl = !nxt_len in
      cur_len := nl;
      for j = 0 to nl - 1 do cur.(j) <- nxt.(j) done;
      incr i
    end
  done;
  if !matched then true
  else begin
    let res = ref false in
    for k = 0 to !cur_len - 1 do
      if prog_op.(cur.(k)) = op_match then res := true
    done;
    !res
  end

let splitmix64 st =
  let s = Int64.add !st 0x9E3779B97F4A7C15L in
  st := s;
  let z = Int64.mul (Int64.logxor s (Int64.shift_right_logical s 30)) 0xBF58476D1CE4E5B9L in
  let z = Int64.mul (Int64.logxor z (Int64.shift_right_logical z 27)) 0x94D049BB133111EBL in
  Int64.logxor z (Int64.shift_right_logical z 31)

let () =
  let line = Bytes.make line_len '\000' in
  let stack = Array.make 64 0 in
  let cur = Array.make num_states 0 in
  let nxt = Array.make num_states 0 in
  let visited = Array.make num_states 0 in
  let gen = ref 0 in
  let rng = ref 0xCAFEBABE12345678L in
  let matches = ref 0 in
  let checksum = ref 0xcbf29ce484222325L in
  let prime = 1099511628211L in
  let hex = "0123456789abcdef" in
  for idx = 0 to num_lines - 1 do
    let r0 = splitmix64 rng in
    let r1 = splitmix64 rng in
    let idx64 = Int64.of_int idx in
    for i = 0 to line_len - 1 do
      let v = Int64.add r0 (Int64.add (Int64.of_int (i * 7)) idx64) in
      Bytes.set_uint8 line i (97 + Int64.to_int (Int64.unsigned_rem v 26L))
    done;
    let pos = ref (Int64.to_int (Int64.logand r0 31L)) in
    let kind = Int64.to_int (Int64.logand (Int64.shift_right_logical r0 8) 7L) in
    if kind < 5 then begin
      if kind land 1 = 0 then begin
        Bytes.set line !pos 'e'; Bytes.set line (!pos + 1) 'r'; Bytes.set line (!pos + 2) 'r';
        pos := !pos + 3
      end else begin
        Bytes.set line !pos 'w'; Bytes.set line (!pos + 1) 'a'; Bytes.set line (!pos + 2) 'r'; Bytes.set line (!pos + 3) 'n';
        pos := !pos + 4
      end;
      Bytes.set_uint8 line !pos (48 + Int64.to_int (Int64.unsigned_rem r1 10L));
      Bytes.set_uint8 line (!pos + 1) (48 + Int64.to_int (Int64.unsigned_rem (Int64.shift_right_logical r1 4) 10L));
      Bytes.set line (!pos + 2) (if kind = 4 then '_' else ':');
      Bytes.set line (!pos + 3) 's'; Bytes.set line (!pos + 4) 'h'; Bytes.set line (!pos + 5) 'd';
      pos := !pos + 6;
      let sub = Int64.to_int (Int64.logand r1 3L) in
      if sub = 0 then begin Bytes.set line !pos 'd'; Bytes.set line (!pos + 1) 'x' end
      else if sub = 1 then begin Bytes.set line !pos 'v'; Bytes.set line (!pos + 1) 'k' end
      else begin Bytes.set line !pos 'g'; Bytes.set line (!pos + 1) 'l' end;
      Bytes.set line (!pos + 2) hex.[Int64.to_int (Int64.logand (Int64.shift_right_logical r1 8) 15L)];
      Bytes.set line (!pos + 3) hex.[Int64.to_int (Int64.logand (Int64.shift_right_logical r1 12) 15L)]
    end;
    if nfa_match line stack cur nxt visited gen then begin
      incr matches;
      checksum := Int64.mul (Int64.logxor !checksum idx64) prime
    end
  done;
  Printf.printf "RESULT=%d:%Lu\n" !matches !checksum
