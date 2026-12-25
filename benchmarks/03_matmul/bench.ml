let run_matmul n =
  let nn = n * n in
  let a = Float.Array.make nn 0.0 in
  let b = Float.Array.make nn 0.0 in
  let c = Float.Array.make nn 0.0 in
  for i = 0 to n - 1 do
    let row = i * n in
    for j = 0 to n - 1 do
      Float.Array.set a (row + j) (float_of_int (((i * 131 + j * 17) mod 1024) - 512) /. 512.0);
      Float.Array.set b (row + j) (float_of_int (((i * 37 + j * 97) mod 1024) - 512) /. 512.0)
    done
  done;
  for i = 0 to n - 1 do
    let ci = i * n in
    for k = 0 to n - 1 do
      let aik = Float.Array.get a (ci + k) in
      let bk = k * n in
      for j = 0 to n - 1 do
        let idx = ci + j in
        Float.Array.set c idx (Float.Array.get c idx +. aik *. Float.Array.get b (bk + j))
      done
    done
  done;
  let trace = ref 0.0 in
  for i = 0 to n - 1 do
    trace := !trace +. Float.Array.get c (i * n + i)
  done;
  let sample = ref 0.0 in
  let idx = ref 0 in
  while !idx < nn do
    sample := !sample +. Float.Array.get c !idx;
    idx := !idx + 7
  done;
  let tr = Int64.of_float (!trace *. 1_000_000.0 +. (if !trace < 0.0 then -0.5 else 0.5)) in
  let sp = Int64.of_float (!sample *. 1_000_000.0 +. (if !sample < 0.0 then -0.5 else 0.5)) in
  (tr, sp)

let () =
  let tr, sp = run_matmul 512 in
  Printf.printf "RESULT=%Ld:%Ld\n" tr sp
