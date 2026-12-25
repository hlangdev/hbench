module BA = Bigarray.Array1

let[@inline always] mix64 x =
  let x = Int64.add x 0x9E3779B97F4A7C15L in
  let x = Int64.mul (Int64.logxor x (Int64.shift_right_logical x 30)) 0xBF58476D1CE4E5B9L in
  let x = Int64.mul (Int64.logxor x (Int64.shift_right_logical x 27)) 0x94D049BB133111EBL in
  Int64.logxor x (Int64.shift_right_logical x 31)

type hashmap = {
  mutable keys : (int64, Bigarray.int64_elt, Bigarray.c_layout) BA.t;
  mutable vals : (int64, Bigarray.int64_elt, Bigarray.c_layout) BA.t;
  mutable states : bytes;
  mutable cap : int;
  mutable count : int;
  mutable used : int;
}

let hm_create cap = {
  keys = BA.create Bigarray.int64 Bigarray.c_layout cap;
  vals = BA.create Bigarray.int64 Bigarray.c_layout cap;
  states = Bytes.make cap '\000';
  cap;
  count = 0;
  used = 0;
}

let rec hm_rehash m new_cap =
  let ok = m.keys in
  let ov = m.vals in
  let os = m.states in
  let ocap = m.cap in
  m.keys <- BA.create Bigarray.int64 Bigarray.c_layout new_cap;
  m.vals <- BA.create Bigarray.int64 Bigarray.c_layout new_cap;
  m.states <- Bytes.make new_cap '\000';
  m.cap <- new_cap;
  m.count <- 0;
  m.used <- 0;
  for i = 0 to ocap - 1 do
    if Bytes.get_uint8 os i = 1 then
      hm_put m (BA.get ok i) (BA.get ov i)
  done

and hm_put m key val_v =
  if (m.used + 1) * 10 >= m.cap * 7 then begin
    let next_cap = if m.count * 2 < m.cap then m.cap else m.cap * 2 in
    hm_rehash m next_cap
  end;
  let mask = m.cap - 1 in
  let idx = ref ((Int64.to_int (mix64 key)) land mask) in
  let first_tomb = ref (-1) in
  let keys = m.keys in
  let vals = m.vals in
  let states = m.states in
  let done_flag = ref false in
  while not !done_flag do
    let i = !idx in
    let st = Bytes.get_uint8 states i in
    if st = 0 then begin
      let target = if !first_tomb >= 0 then !first_tomb else i in
      if !first_tomb < 0 then m.used <- m.used + 1;
      BA.set keys target key;
      BA.set vals target val_v;
      Bytes.set_uint8 states target 1;
      m.count <- m.count + 1;
      done_flag := true
    end else if st = 1 && Int64.equal (BA.get keys i) key then begin
      BA.set vals i val_v;
      done_flag := true
    end else begin
      if st = 2 && !first_tomb < 0 then first_tomb := i;
      idx := (i + 1) land mask
    end
  done

let hm_del m key =
  let mask = m.cap - 1 in
  let idx = ref ((Int64.to_int (mix64 key)) land mask) in
  let keys = m.keys in
  let states = m.states in
  let done_flag = ref false in
  while not !done_flag do
    let i = !idx in
    let st = Bytes.get_uint8 states i in
    if st = 0 then
      done_flag := true
    else if st = 1 && Int64.equal (BA.get keys i) key then begin
      Bytes.set_uint8 states i 2;
      m.count <- m.count - 1;
      done_flag := true
    end else
      idx := (i + 1) land mask
  done

let hm_get m key =
  let mask = m.cap - 1 in
  let idx = ref ((Int64.to_int (mix64 key)) land mask) in
  let keys = m.keys in
  let vals = m.vals in
  let states = m.states in
  let res = ref (-1L) in
  let done_flag = ref false in
  while not !done_flag do
    let i = !idx in
    let st = Bytes.get_uint8 states i in
    if st = 0 then
      done_flag := true
    else if st = 1 && Int64.equal (BA.get keys i) key then begin
      res := BA.get vals i;
      done_flag := true
    end else
      idx := (i + 1) land mask
  done;
  !res

let () =
  let m = hm_create 16 in
  for i = 0 to 1_499_999 do
    let i64 = Int64.of_int i in
    hm_put m (mix64 (Int64.add i64 1L)) (Int64.add (Int64.mul i64 3L) 7L)
  done;
  for i = 0 to 499_999 do
    let i64 = Int64.of_int i in
    hm_del m (mix64 (Int64.add i64 1L))
  done;
  for i = 1_500_000 to 1_999_999 do
    let i64 = Int64.of_int i in
    hm_put m (mix64 (Int64.add i64 1L)) (Int64.add (Int64.mul i64 3L) 7L)
  done;
  let found = ref 0 in
  let vsum = ref 0L in
  for i = 0 to 1_999_999 do
    let i64 = Int64.of_int i in
    let v = hm_get m (mix64 (Int64.add i64 1L)) in
    if v >= 0L then begin
      incr found;
      vsum := Int64.add !vsum v
    end
  done;
  Printf.printf "RESULT=%d:%d:%Lu\n" m.count !found !vsum
