let num_nodes = 200_000
let deg = 6
let num_edges = num_nodes * deg
let inf_dist = 0x3fffffffffffffff

let splitmix64 state =
  let z = Int64.add !state 0x9e3779b97f4a7c15L in
  state := z;
  let z = Int64.mul (Int64.logxor z (Int64.shift_right_logical z 30)) 0xbf58476d1ce4e5b9L in
  let z = Int64.mul (Int64.logxor z (Int64.shift_right_logical z 27)) 0x94d049bb133111ebL in
  Int64.logxor z (Int64.shift_right_logical z 31)

type min_heap = {
  mutable dist : int array;
  mutable node : int array;
  mutable len : int;
}

let heap_create cap = {
  dist = Array.make cap 0;
  node = Array.make cap 0;
  len = 0;
}

let heap_push h d nd =
  let cap = Array.length h.dist in
  if h.len = cap then begin
    let ncap = cap * 2 in
    let ndist = Array.make ncap 0 in
    let nnode = Array.make ncap 0 in
    Array.blit h.dist 0 ndist 0 cap;
    Array.blit h.node 0 nnode 0 cap;
    h.dist <- ndist;
    h.node <- nnode
  end;
  let hd = h.dist in
  let hn = h.node in
  let i = ref h.len in
  h.len <- h.len + 1;
  let looping = ref true in
  while !i > 0 && !looping do
    let p = (!i - 1) lsr 1 in
    if hd.(p) <= d then
      looping := false
    else begin
      hd.(!i) <- hd.(p);
      hn.(!i) <- hn.(p);
      i := p
    end
  done;
  hd.(!i) <- d;
  hn.(!i) <- nd

let heap_pop h =
  let hd = h.dist in
  let hn = h.node in
  let top_d = hd.(0) in
  let top_n = hn.(0) in
  let n = h.len - 1 in
  h.len <- n;
  if n > 0 then begin
    let last_d = hd.(n) in
    let last_n = hn.(n) in
    let i = ref 0 in
    let looping = ref true in
    while !looping do
      let l = (!i lsl 1) + 1 in
      if l >= n then
        looping := false
      else begin
        let r = l + 1 in
        let c = if r < n && hd.(r) < hd.(l) then r else l in
        if last_d <= hd.(c) then
          looping := false
        else begin
          hd.(!i) <- hd.(c);
          hn.(!i) <- hn.(c);
          i := c
        end
      end
    done;
    hd.(!i) <- last_d;
    hn.(!i) <- last_n
  end;
  (top_d, top_n)

let () =
  let to_node = Array.make num_edges 0 in
  let wt = Array.make num_edges 0 in
  let dist = Array.make num_nodes inf_dist in
  let rng = ref 0x123456789abcdef0L in
  let n64 = Int64.of_int num_nodes in
  for u = 0 to num_nodes - 1 do
    let base = u * deg in
    to_node.(base) <- if u + 1 < num_nodes then u + 1 else 0;
    wt.(base) <- Int64.to_int (Int64.unsigned_rem (splitmix64 rng) 997L) + 1;
    for k = 1 to deg - 1 do
      let r1 = splitmix64 rng in
      let r2 = splitmix64 rng in
      to_node.(base + k) <- Int64.to_int (Int64.unsigned_rem r1 n64);
      wt.(base + k) <- Int64.to_int (Int64.unsigned_rem r2 997L) + 1
    done
  done;
  let heap = heap_create 1024 in
  let checksum = ref 0 in
  let max_dist = ref 0 in
  for src = 0 to 2 do
    Array.fill dist 0 num_nodes inf_dist;
    heap.len <- 0;
    dist.(src) <- 0;
    heap_push heap 0 src;
    while heap.len > 0 do
      let cur_d, cur_n = heap_pop heap in
      if cur_d <= dist.(cur_n) then begin
        let base = cur_n * deg in
        for k = 0 to deg - 1 do
          let v = to_node.(base + k) in
          let nd = cur_d + wt.(base + k) in
          if nd < dist.(v) then begin
            dist.(v) <- nd;
            heap_push heap nd v
          end
        done
      end
    done;
    for i = 0 to num_nodes - 1 do
      let di = dist.(i) in
      checksum := !checksum + di;
      if di > !max_dist then max_dist := di
    done
  done;
  Printf.printf "RESULT=%d %d\n" !checksum !max_dist
