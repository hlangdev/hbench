let run_mandelbrot w h max_iter =
  let row_bytes = w lsr 3 in
  let total = row_bytes * h in
  let img = Bytes.make total '\000' in
  let inside = ref 0 in
  let inv_w = 2.0 /. float_of_int w in
  let inv_h = 2.0 /. float_of_int h in
  for y = 0 to h - 1 do
    let ci = float_of_int y *. inv_h -. 1.0 in
    let row_off = y * row_bytes in
    let byte_acc = ref 0 in
    for x = 0 to w - 1 do
      let cr = float_of_int x *. inv_w -. 1.5 in
      let zr = ref 0.0 in
      let zi = ref 0.0 in
      let iter = ref 0 in
      let escaped = ref false in
      while !iter < max_iter && not !escaped do
        let zr_v = !zr in
        let zi_v = !zi in
        let zr2 = zr_v *. zr_v in
        let zi2 = zi_v *. zi_v in
        if zr2 +. zi2 > 4.0 then
          escaped := true
        else begin
          zi := 2.0 *. zr_v *. zi_v +. ci;
          zr := zr2 -. zi2 +. cr;
          incr iter
        end
      done;
      let acc = !byte_acc lsl 1 in
      let acc =
        if !iter = max_iter then begin
          incr inside;
          acc lor 1
        end else
          acc
      in
      if x land 7 = 7 then begin
        Bytes.set_uint8 img (row_off + (x lsr 3)) acc;
        byte_acc := 0
      end else
        byte_acc := acc
    done
  done;
  let hash = ref 0xcbf29ce484222325L in
  let prime = 1099511628211L in
  for i = 0 to total - 1 do
    let b = Int64.of_int (Bytes.get_uint8 img i) in
    hash := Int64.mul (Int64.logxor !hash b) prime
  done;
  (!inside, !hash)

let () =
  let inside, hash = run_mandelbrot 2048 2048 256 in
  Printf.printf "RESULT=%d:%Lu\n" inside hash
