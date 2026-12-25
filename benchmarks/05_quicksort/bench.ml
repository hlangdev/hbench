module BA = Bigarray.Array1

let u64_lt a b = Int64.unsigned_compare a b < 0
let u64_gt a b = Int64.unsigned_compare a b > 0

let insertion_sort a lo hi =
  for i = lo + 1 to hi do
    let key = BA.get a i in
    let j = ref i in
    while !j > lo && u64_gt (BA.get a (!j - 1)) key do
      BA.set a !j (BA.get a (!j - 1));
      decr j
    done;
    BA.set a !j key
  done

let quicksort a n =
  if n > 1 then begin
    let stack_lo = Array.make 128 0 in
    let stack_hi = Array.make 128 0 in
    let sp = ref 1 in
    stack_lo.(0) <- 0;
    stack_hi.(0) <- n - 1;
    while !sp > 0 do
      decr sp;
      let lo = ref stack_lo.(!sp) in
      let hi = ref stack_hi.(!sp) in
      while !hi > !lo do
        let l = !lo in
        let h = !hi in
        if h - l <= 16 then begin
          insertion_sort a l h;
          hi := l
        end else begin
          let mid = l + ((h - l) lsr 1) in
          if u64_lt (BA.get a mid) (BA.get a l) then begin
            let t = BA.get a l in BA.set a l (BA.get a mid); BA.set a mid t
          end;
          if u64_lt (BA.get a h) (BA.get a l) then begin
            let t = BA.get a l in BA.set a l (BA.get a h); BA.set a h t
          end;
          if u64_lt (BA.get a h) (BA.get a mid) then begin
            let t = BA.get a mid in BA.set a mid (BA.get a h); BA.set a h t
          end;
          let pivot = BA.get a mid in
          let i = ref l in
          let j = ref h in
          let looping = ref true in
          while !looping do
            while u64_lt (BA.get a !i) pivot do incr i done;
            while u64_gt (BA.get a !j) pivot do decr j done;
            if !i >= !j then
              looping := false
            else begin
              let t = BA.get a !i in
              BA.set a !i (BA.get a !j);
              BA.set a !j t;
              incr i;
              decr j
            end
          done;
          let jv = !j in
          if jv - l < h - (jv + 1) then begin
            if jv + 1 < h then begin
              stack_lo.(!sp) <- jv + 1;
              stack_hi.(!sp) <- h;
              incr sp
            end;
            hi := jv
          end else begin
            if l < jv then begin
              stack_lo.(!sp) <- l;
              stack_hi.(!sp) <- jv;
              incr sp
            end;
            lo := jv + 1
          end
        end
      done
    done
  end

let () =
  let n = 2_000_000 in
  let a = BA.create Bigarray.int64 Bigarray.c_layout n in
  let s = ref 0x123456789ABCDEF0L in
  for i = 0 to n - 1 do
    s := Int64.add !s 0x9E3779B97F4A7C15L;
    let z = !s in
    let z = Int64.mul (Int64.logxor z (Int64.shift_right_logical z 30)) 0xBF58476D1CE4E5B9L in
    let z = Int64.mul (Int64.logxor z (Int64.shift_right_logical z 27)) 0x94D049BB133111EBL in
    BA.set a i (Int64.logxor z (Int64.shift_right_logical z 31))
  done;
  quicksort a n;
  let ok = ref 1 in
  for i = 1 to n - 1 do
    if u64_gt (BA.get a (i - 1)) (BA.get a i) then ok := 0
  done;
  Printf.printf "RESULT=%d:%Lu:%Lu:%Lu\n" !ok (BA.get a 0) (BA.get a (n lsr 1)) (BA.get a (n - 1))
