let fft_n = 262_144
let fft_passes = 12
let pi = 3.14159265358979323846

let fft_inplace re im n =
  let j = ref 0 in
  for i = 1 to n - 1 do
    let bit = ref (n lsr 1) in
    while !j land !bit <> 0 do
      j := !j lxor !bit;
      bit := !bit lsr 1
    done;
    j := !j lxor !bit;
    let jv = !j in
    if i < jv then begin
      let tr = Float.Array.get re i in
      Float.Array.set re i (Float.Array.get re jv);
      Float.Array.set re jv tr;
      let ti = Float.Array.get im i in
      Float.Array.set im i (Float.Array.get im jv);
      Float.Array.set im jv ti
    end
  done;
  let len = ref 2 in
  while !len <= n do
    let l = !len in
    let half = l lsr 1 in
    let ang = -2.0 *. pi /. float_of_int l in
    let wlen_r = cos ang in
    let wlen_i = sin ang in
    let i = ref 0 in
    while !i < n do
      let base = !i in
      let wr = ref 1.0 in
      let wi = ref 0.0 in
      for k = 0 to half - 1 do
        let u = base + k in
        let v = u + half in
        let wr_v = !wr and wi_v = !wi in
        let rev = Float.Array.get re v and imv = Float.Array.get im v in
        let vr = rev *. wr_v -. imv *. wi_v in
        let vi = rev *. wi_v +. imv *. wr_v in
        let ur = Float.Array.get re u and ui = Float.Array.get im u in
        Float.Array.set re u (ur +. vr);
        Float.Array.set im u (ui +. vi);
        Float.Array.set re v (ur -. vr);
        Float.Array.set im v (ui -. vi);
        wr := wr_v *. wlen_r -. wi_v *. wlen_i;
        wi := wr_v *. wlen_i +. wi_v *. wlen_r
      done;
      i := base + l
    done;
    len := l lsl 1
  done

let () =
  let re = Float.Array.make fft_n 0.0 in
  let im = Float.Array.make fft_n 0.0 in
  let sum_r = ref 0.0 in
  let sum_i = ref 0.0 in
  for p = 0 to fft_passes - 1 do
    for i = 0 to fft_n - 1 do
      let v1 = (i * 73 + p * 31 + 19) land 1023 in
      let v2 = (i * 19 + p * 97 + 7) land 1023 in
      Float.Array.set re i ((float_of_int v1 -. 512.0) /. 512.0);
      Float.Array.set im i ((float_of_int v2 -. 512.0) /. 1024.0)
    done;
    fft_inplace re im fft_n;
    let i = ref 0 in
    while !i < fft_n do
      sum_r := !sum_r +. Float.Array.get re !i;
      sum_i := !sum_i +. Float.Array.get im !i;
      i := !i + 17
    done
  done;
  let sr = !sum_r and si = !sum_i in
  let qr = Int64.of_float (sr *. 100.0 +. (if sr < 0.0 then -0.5 else 0.5)) in
  let qi = Int64.of_float (si *. 100.0 +. (if si < 0.0 then -0.5 else 0.5)) in
  Printf.printf "RESULT=%Ld:%Ld\n" qr qi
