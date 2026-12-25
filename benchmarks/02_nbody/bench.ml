type body = {
  mutable x : float;
  mutable y : float;
  mutable z : float;
  mutable vx : float;
  mutable vy : float;
  mutable vz : float;
  mass : float;
}

let advance bodies n dt =
  for i = 0 to n - 1 do
    let bi = bodies.(i) in
    for j = i + 1 to n - 1 do
      let bj = bodies.(j) in
      let dx = bi.x -. bj.x in
      let dy = bi.y -. bj.y in
      let dz = bi.z -. bj.z in
      let dist2 = dx *. dx +. dy *. dy +. dz *. dz in
      let dist = sqrt dist2 in
      let mag = dt /. (dist2 *. dist) in
      let mj = bj.mass *. mag in
      let mi = bi.mass *. mag in
      bi.vx <- bi.vx -. dx *. mj;
      bi.vy <- bi.vy -. dy *. mj;
      bi.vz <- bi.vz -. dz *. mj;
      bj.vx <- bj.vx +. dx *. mi;
      bj.vy <- bj.vy +. dy *. mi;
      bj.vz <- bj.vz +. dz *. mi
    done
  done;
  for i = 0 to n - 1 do
    let b = bodies.(i) in
    b.x <- b.x +. b.vx *. dt;
    b.y <- b.y +. b.vy *. dt;
    b.z <- b.z +. b.vz *. dt
  done

let energy bodies n =
  let e = ref 0.0 in
  for i = 0 to n - 1 do
    let bi = bodies.(i) in
    e := !e +. 0.5 *. bi.mass *. (bi.vx *. bi.vx +. bi.vy *. bi.vy +. bi.vz *. bi.vz);
    for j = i + 1 to n - 1 do
      let bj = bodies.(j) in
      let dx = bi.x -. bj.x in
      let dy = bi.y -. bj.y in
      let dz = bi.z -. bj.z in
      e := !e -. (bi.mass *. bj.mass) /. sqrt (dx *. dx +. dy *. dy +. dz *. dz)
    done
  done;
  !e

let () =
  let pi = 3.141592653589793 in
  let solar = 4.0 *. pi *. pi in
  let days = 365.24 in
  let bs = [|
    { x = 0.0; y = 0.0; z = 0.0; vx = 0.0; vy = 0.0; vz = 0.0; mass = solar };
    { x = 4.8414314424647209; y = -1.16032004402742839; z = -0.103622044471123109;
      vx = 0.00166007664274403694 *. days; vy = 0.00769901118419740425 *. days;
      vz = -0.0000690460016972063023 *. days; mass = 0.000954791938424326609 *. solar };
    { x = 8.34336671824457987; y = 4.12479856412430479; z = -0.403523417114321381;
      vx = -0.00276742510726862411 *. days; vy = 0.00499852801234917238 *. days;
      vz = 0.0000230417297573763929 *. days; mass = 0.000285885980666130812 *. solar };
    { x = 12.894369562139131; y = -15.1111514016986312; z = -0.223307578892655734;
      vx = 0.00296460137564761618 *. days; vy = 0.0023784717395948095 *. days;
      vz = -0.0000296589568540237556 *. days; mass = 0.0000436624404335156298 *. solar };
    { x = 15.3796971148509165; y = -25.9193146099879641; z = 0.179258772950371181;
      vx = 0.00268067772490389322 *. days; vy = 0.00162824170038242295 *. days;
      vz = -0.000095159225451971587 *. days; mass = 0.0000515138902046611451 *. solar };
  |] in
  let px = ref 0.0 in
  let py = ref 0.0 in
  let pz = ref 0.0 in
  for i = 0 to 4 do
    px := !px +. bs.(i).vx *. bs.(i).mass;
    py := !py +. bs.(i).vy *. bs.(i).mass;
    pz := !pz +. bs.(i).vz *. bs.(i).mass
  done;
  bs.(0).vx <- -. !px /. solar;
  bs.(0).vy <- -. !py /. solar;
  bs.(0).vz <- -. !pz /. solar;
  for _ = 1 to 20_000_000 do
    advance bs 5 0.01
  done;
  let e = energy bs 5 in
  let scaled = Int64.of_float (e *. 1_000_000_000.0 +. (if e < 0.0 then -0.5 else 0.5)) in
  Printf.printf "RESULT=%Ld\n" scaled
