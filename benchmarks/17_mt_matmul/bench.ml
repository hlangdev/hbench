let mat_n = 1024
let threads = 16

let worker a b c r0 r1 =
  let n = mat_n in
  for i = r0 to r1 - 1 do
    let ci = i * n in
    for j = 0 to n - 1 do
      Float.Array.set c (ci + j) 0.0
    done;
    for k = 0 to n - 1 do
      let aik = Float.Array.get a (ci + k) in
      let bk = k * n in
      for j = 0 to n - 1 do
        let idx = ci + j in
        Float.Array.set c idx (Float.Array.get c idx +. aik *. Float.Array.get b (bk + j))
      done
    done
  done

let () =
  let n = mat_n in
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
  let rows_per = n / threads in
  let domains = Array.init (threads - 1) (fun i ->
    let t = i + 1 in
    let r0 = t * rows_per in
    let r1 = r0 + rows_per in
    Domain.spawn (fun () -> worker a b c r0 r1)
  ) in
  worker a b c 0 rows_per;
  for i = 0 to threads - 2 do
    Domain.join domains.(i)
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
  Printf.printf "RESULT=%Ld:%Ld\n" tr sp
