let min_depth = 4
let max_depth = 16
let rounds = 2
let threads = 16

type tree = Empty | Node of tree * tree

let rec make_tree depth =
  if depth > 0 then
    Node (make_tree (depth - 1), make_tree (depth - 1))
  else
    Node (Empty, Empty)

let rec check_tree = function
  | Empty -> 0
  | Node (Empty, _) -> 1
  | Node (l, r) -> 1 + check_tree l + check_tree r

let worker () =
  let sum = ref 0 in
  for _ = 1 to rounds do
    let depth = ref min_depth in
    while !depth <= max_depth do
      let d = !depth in
      let iters = (1 lsl (max_depth - d + min_depth)) / threads in
      for _ = 1 to iters do
        let t = make_tree d in
        sum := !sum + check_tree t
      done;
      depth := d + 2
    done
  done;
  !sum

let () =
  let stretch_depth = max_depth + 1 in
  let stretch = make_tree stretch_depth in
  let stretch_check = check_tree stretch in
  let long_lived = make_tree max_depth in
  let domains = Array.init (threads - 1) (fun _ ->
    Domain.spawn worker
  ) in
  let total_check = ref (worker ()) in
  for i = 0 to threads - 2 do
    total_check := !total_check + Domain.join domains.(i)
  done;
  let long_check = check_tree long_lived in
  Printf.printf "RESULT=%d:%d:%d\n" stretch_check !total_check long_check
