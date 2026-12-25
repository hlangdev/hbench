let run_sieve limit =
  let max_k = (limit - 1) lsr 1 in
  let nbytes = (max_k lsr 3) + 1 in
  let bits = Bytes.make nbytes '\000' in
  let k = ref 1 in
  let running = ref true in
  while !running do
    let kv = !k in
    let p = (kv lsl 1) + 1 in
    if p * p > limit then
      running := false
    else begin
      let b = Bytes.get_uint8 bits (kv lsr 3) in
      if (b lsr (kv land 7)) land 1 = 0 then begin
        let j = ref ((p * p - 1) lsr 1) in
        while !j <= max_k do
          let jv = !j in
          let idx = jv lsr 3 in
          let cur = Bytes.get_uint8 bits idx in
          Bytes.set_uint8 bits idx (cur lor (1 lsl (jv land 7)));
          j := jv + p
        done
      end;
      k := kv + 1
    end
  done;
  let count = ref 1 in
  let xsum = ref 2 in
  for i = 1 to max_k do
    let b = Bytes.get_uint8 bits (i lsr 3) in
    if (b lsr (i land 7)) land 1 = 0 then begin
      incr count;
      xsum := !xsum lxor ((i lsl 1) + 1)
    end
  done;
  (!count, !xsum)

let () =
  let count, xsum = run_sieve 100_000_000 in
  Printf.printf "RESULT=%d:%d\n" count xsum
