let width = 1024
let height = 1024
let aa = 4
let threads = 16

type sphere = {
  cx : float; cy : float; cz : float;
  r2 : float;
  inv_r : float;
  cr : float; cg : float; cb : float;
  refl : float;
}

let mk_sphere cx cy cz radius cr cg cb refl =
  { cx; cy; cz; r2 = radius *. radius; inv_r = 1.0 /. radius; cr; cg; cb; refl }

let spheres = [|
  mk_sphere   0.0    0.0   (-4.5) 1.0  0.90 0.25 0.20 0.35;
  mk_sphere (-2.1) (-0.2)  (-5.2) 0.8  0.20 0.85 0.30 0.25;
  mk_sphere   2.0    0.1   (-5.0) 0.9  0.20 0.45 0.95 0.45;
  mk_sphere (-0.8)   1.2   (-6.2) 0.7  0.95 0.85 0.20 0.30;
  mk_sphere   1.1  (-0.4)  (-3.2) 0.45 0.85 0.30 0.90 0.50;
  mk_sphere (-1.2) (-0.55) (-3.4) 0.35 0.25 0.90 0.90 0.40;
|]

type hit_info = {
  mutable t : float;
  mutable nx : float; mutable ny : float; mutable nz : float;
  mutable col_r : float; mutable col_g : float; mutable col_b : float;
  mutable refl : float;
}

let intersect_scene rox roy roz rdx rdy rdz h =
  let best_t = ref 1e30 in
  let hit = ref false in
  for i = 0 to 5 do
    let sp = spheres.(i) in
    let ocx = rox -. sp.cx and ocy = roy -. sp.cy and ocz = roz -. sp.cz in
    let b = ocx *. rdx +. ocy *. rdy +. ocz *. rdz in
    let c = ocx *. ocx +. ocy *. ocy +. ocz *. ocz -. sp.r2 in
    let disc = b *. b -. c in
    if disc > 0.0 then begin
      let s = sqrt disc in
      let t = -. b -. s in
      let t = if t < 1e-4 then -. b +. s else t in
      if t > 1e-4 && t < !best_t then begin
        best_t := t;
        let px = rox +. rdx *. t and py = roy +. rdy *. t and pz = roz +. rdz *. t in
        h.nx <- (px -. sp.cx) *. sp.inv_r;
        h.ny <- (py -. sp.cy) *. sp.inv_r;
        h.nz <- (pz -. sp.cz) *. sp.inv_r;
        h.col_r <- sp.cr; h.col_g <- sp.cg; h.col_b <- sp.cb;
        h.refl <- sp.refl;
        hit := true
      end
    end
  done;
  if rdy < -1e-6 || rdy > 1e-6 then begin
    let t = (-1.0 -. roy) /. rdy in
    if t > 1e-4 && t < !best_t then begin
      best_t := t;
      let px = rox +. rdx *. t and pz = roz +. rdz *. t in
      let cx = int_of_float (floor (px *. 1.5)) in
      let cz = int_of_float (floor (pz *. 1.5)) in
      let chk = (cx + cz) land 1 in
      h.nx <- 0.0; h.ny <- 1.0; h.nz <- 0.0;
      if chk <> 0 then begin
        h.col_r <- 0.85; h.col_g <- 0.85; h.col_b <- 0.85
      end else begin
        h.col_r <- 0.20; h.col_g <- 0.22; h.col_b <- 0.26
      end;
      h.refl <- 0.20;
      hit := true
    end
  end;
  h.t <- !best_t;
  !hit

let in_shadow px py pz ldx ldy ldz max_d =
  let res = ref false in
  let i = ref 0 in
  while !i < 6 && not !res do
    let sp = spheres.(!i) in
    let ocx = px -. sp.cx and ocy = py -. sp.cy and ocz = pz -. sp.cz in
    let b = ocx *. ldx +. ocy *. ldy +. ocz *. ldz in
    let c = ocx *. ocx +. ocy *. ocy +. ocz *. ocz -. sp.r2 in
    let disc = b *. b -. c in
    if disc > 0.0 then begin
      let s = sqrt disc in
      let t = -. b -. s in
      if t > 1e-4 && t < max_d then res := true
    end;
    incr i
  done;
  !res

let[@inline always] clamp x =
  if x > 1.0 then 1.0 else if x < 0.0 then 0.0 else x

let worker row_r row_g row_b tid =
  let hit = { t = 0.0; nx = 0.0; ny = 0.0; nz = 0.0; col_r = 0.0; col_g = 0.0; col_b = 0.0; refl = 0.0 } in
  let fw = float_of_int width in
  let fh = float_of_int height in
  let faa = float_of_int aa in
  let inv_aa = 1.0 /. float_of_int (aa * aa) in
  let y = ref tid in
  while !y < height do
    let yv = !y in
    let fy = float_of_int yv in
    let rr = ref 0.0 and rg = ref 0.0 and rb = ref 0.0 in
    for x = 0 to width - 1 do
      let fx = float_of_int x in
      let pr = ref 0.0 and pg = ref 0.0 and pb = ref 0.0 in
      for sy = 0 to aa - 1 do
        let v = 1.0 -. 2.0 *. (fy +. (float_of_int sy +. 0.5) /. faa) /. fh in
        for sx = 0 to aa - 1 do
          let u = 2.0 *. (fx +. (float_of_int sx +. 0.5) /. faa) /. fw -. 1.0 in
          let inv0 = 1.0 /. sqrt (u *. u +. v *. v +. 1.6 *. 1.6) in
          let rox = ref 0.0 and roy = ref 0.35 and roz = ref 1.2 in
          let rdx = ref (u *. inv0) and rdy = ref (v *. inv0) and rdz = ref (-1.6 *. inv0) in
          let ar = ref 0.0 and ag = ref 0.0 and ab = ref 0.0 in
          let weight = ref 1.0 in
          let bounce = ref 0 in
          let active = ref true in
          while !bounce < 4 && !active do
            if not (intersect_scene !rox !roy !roz !rdx !rdy !rdz hit) then begin
              let sky = 0.5 *. (!rdy +. 1.0) in
              let wt = !weight in
              ar := !ar +. (0.15 +. 0.35 *. sky) *. wt;
              ag := !ag +. (0.25 +. 0.45 *. sky) *. wt;
              ab := !ab +. (0.45 +. 0.50 *. sky) *. wt;
              active := false
            end else begin
              let t = hit.t in
              let px = !rox +. !rdx *. t and py = !roy +. !rdy *. t and pz = !roz +. !rdz *. t in
              let tlx = 4.0 -. px and tly = 6.0 -. py and tlz = -1.0 -. pz in
              let ldist = sqrt (tlx *. tlx +. tly *. tly +. tlz *. tlz) in
              let inv_ld = 1.0 /. ldist in
              let ldx = tlx *. inv_ld and ldy = tly *. inv_ld and ldz = tlz *. inv_ld in
              let nx = hit.nx and ny = hit.ny and nz = hit.nz in
              let diff = ref 0.0 and spec = ref 0.0 in
              if not (in_shadow (px +. nx *. 1e-4) (py +. ny *. 1e-4) (pz +. nz *. 1e-4) ldx ldy ldz ldist) then begin
                let ndl = nx *. ldx +. ny *. ldy +. nz *. ldz in
                if ndl > 0.0 then begin
                  diff := ndl;
                  let hx = ldx -. !rdx and hy = ldy -. !rdy and hz = ldz -. !rdz in
                  let inv_h = 1.0 /. sqrt (hx *. hx +. hy *. hy +. hz *. hz) in
                  let ndh = nx *. hx *. inv_h +. ny *. hy *. inv_h +. nz *. hz *. inv_h in
                  if ndh > 0.0 then begin
                    let p2 = ndh *. ndh in
                    let p4 = p2 *. p2 in
                    let p8 = p4 *. p4 in
                    let p16 = p8 *. p8 in
                    spec := p16 *. p16 *. 0.6
                  end
                end
              end;
              let shade = 0.14 +. 0.86 *. !diff in
              let sp = !spec in
              let refl = hit.refl in
              let w_loc = !weight *. (1.0 -. refl) in
              ar := !ar +. (hit.col_r *. shade +. sp) *. w_loc;
              ag := !ag +. (hit.col_g *. shade +. sp) *. w_loc;
              ab := !ab +. (hit.col_b *. shade +. sp) *. w_loc;
              weight := !weight *. refl;
              if !weight < 0.01 then
                active := false
              else begin
                let rdn = !rdx *. nx +. !rdy *. ny +. !rdz *. nz in
                let nrx = !rdx -. nx *. (2.0 *. rdn) in
                let nry = !rdy -. ny *. (2.0 *. rdn) in
                let nrz = !rdz -. nz *. (2.0 *. rdn) in
                let inv_r = 1.0 /. sqrt (nrx *. nrx +. nry *. nry +. nrz *. nrz) in
                rdx := nrx *. inv_r; rdy := nry *. inv_r; rdz := nrz *. inv_r;
                rox := px +. nx *. 1e-4; roy := py +. ny *. 1e-4; roz := pz +. nz *. 1e-4;
                incr bounce
              end
            end
          done;
          pr := !pr +. clamp !ar;
          pg := !pg +. clamp !ag;
          pb := !pb +. clamp !ab
        done
      done;
      rr := !rr +. !pr *. inv_aa;
      rg := !rg +. !pg *. inv_aa;
      rb := !rb +. !pb *. inv_aa
    done;
    Float.Array.set row_r yv !rr;
    Float.Array.set row_g yv !rg;
    Float.Array.set row_b yv !rb;
    y := yv + threads
  done

let () =
  let row_r = Float.Array.make height 0.0 in
  let row_g = Float.Array.make height 0.0 in
  let row_b = Float.Array.make height 0.0 in
  let domains = Array.init (threads - 1) (fun i ->
    Domain.spawn (fun () -> worker row_r row_g row_b (i + 1))
  ) in
  worker row_r row_g row_b 0;
  for i = 0 to threads - 2 do
    Domain.join domains.(i)
  done;
  let sum_r = ref 0.0 and sum_g = ref 0.0 and sum_b = ref 0.0 in
  for y = 0 to height - 1 do
    sum_r := !sum_r +. Float.Array.get row_r y;
    sum_g := !sum_g +. Float.Array.get row_g y;
    sum_b := !sum_b +. Float.Array.get row_b y
  done;
  let qr = Int64.of_float (!sum_r *. 100.0 +. 0.5) in
  let qg = Int64.of_float (!sum_g *. 100.0 +. 0.5) in
  let qb = Int64.of_float (!sum_b *. 100.0 +. 0.5) in
  Printf.printf "RESULT=%Ld:%Ld:%Ld\n" qr qg qb
