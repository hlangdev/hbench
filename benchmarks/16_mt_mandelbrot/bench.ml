let width = 4096
let height = 4096
let max_iter = 256
let threads = 16

let rec mandel_iter cr ci zr zi iter =
  if iter >= max_iter then
    max_iter
  else
    let zr2 = zr *. zr in
    let zi2 = zi *. zi in
    if zr2 +. zi2 > 4.0 then
      iter
    else
      mandel_iter cr ci (zr2 -. zi2 +. cr) (2.0 *. zr *. zi +. ci) (iter + 1)

let worker img tid =
  let row_bytes = width lsr 3 in
  let inv_w = 2.0 /. float_of_int width in
  let inv_h = 2.0 /. float_of_int height in
  let prime = 1099511628211L in
  let fnv_offset = 0xcbf29ce484222325L in
  let golden = 0x9E3779B97F4A7C15L in
  let inside = ref 0 in
  let total_iters = ref 0 in
  let xor_hash = ref 0L in
  let y = ref tid in
  while !y < height do
    let yv = !y in
    let ci = float_of_int yv *. inv_h -. 1.0 in
    let row_off = yv * row_bytes in
    let byte_acc = ref 0 in
    let rh = ref (Int64.logxor fnv_offset (Int64.mul (Int64.of_int (yv + 1)) golden)) in
    for x = 0 to width - 1 do
      let cr = float_of_int x *. inv_w -. 1.5 in
      let iter = mandel_iter cr ci 0.0 0.0 0 in
      total_iters := !total_iters + iter;
      let acc = !byte_acc lsl 1 in
      let acc =
        if iter = max_iter then begin
          incr inside;
          acc lor 1
        end else
          acc
      in
      if x land 7 = 7 then begin
        Bytes.set_uint8 img (row_off + (x lsr 3)) acc;
        rh := Int64.mul (Int64.logxor !rh (Int64.of_int acc)) prime;
        byte_acc := 0
      end else
        byte_acc := acc
    done;
    xor_hash := Int64.logxor !xor_hash !rh;
    y := yv + threads
  done;
  (!inside, !total_iters, !xor_hash)

let () =
  let total = (width lsr 3) * height in
  let img = Bytes.make total '\000' in
  let domains = Array.init (threads - 1) (fun i ->
    Domain.spawn (fun () -> worker img (i + 1))
  ) in
  let i0, t0, h0 = worker img 0 in
  let inside = ref i0 in
  let iters = ref t0 in
  let hash = ref h0 in
  for i = 0 to threads - 2 do
    let ii, ti, hi = Domain.join domains.(i) in
    inside := !inside + ii;
    iters := !iters + ti;
    hash := Int64.logxor !hash hi
  done;
  Printf.printf "RESULT=%d:%d:%Lu\n" !inside !iters !hash
