type parser = {
  buf : bytes;
  len : int;
  mutable pos : int;
  mutable obj_count : int;
  mutable str_bytes : int;
  mutable int_sum : int;
  mutable dec_sum : int;
  mutable true_count : int;
}

let skip_ws p =
  let buf = p.buf in
  let len = p.len in
  let i = ref p.pos in
  while !i < len do
    let c = Bytes.get_uint8 buf !i in
    if c = 32 || c = 10 || c = 13 || c = 9 then
      incr i
    else begin
      p.pos <- !i;
      i := len
    end
  done;
  if !i = len && p.pos < len then begin
    let c = Bytes.get_uint8 buf p.pos in
    if c = 32 || c = 10 || c = 13 || c = 9 then p.pos <- len
  end

let parse_string p =
  let buf = p.buf in
  let len = p.len in
  p.pos <- p.pos + 1;
  let done_flag = ref false in
  while p.pos < len && not !done_flag do
    let c = Bytes.get_uint8 buf p.pos in
    p.pos <- p.pos + 1;
    if c = 34 then
      done_flag := true
    else if c = 92 && p.pos < len then begin
      p.pos <- p.pos + 1;
      p.str_bytes <- p.str_bytes + 1
    end else
      p.str_bytes <- p.str_bytes + 1
  done

let parse_number p =
  let buf = p.buf in
  let len = p.len in
  let sign = ref 1 in
  if p.pos < len && Bytes.get_uint8 buf p.pos = 45 then begin
    sign := -1;
    p.pos <- p.pos + 1
  end;
  let iv = ref 0 in
  let digits_loop = ref true in
  while p.pos < len && !digits_loop do
    let c = Bytes.get_uint8 buf p.pos in
    if c >= 48 && c <= 57 then begin
      iv := !iv * 10 + (c - 48);
      p.pos <- p.pos + 1
    end else
      digits_loop := false
  done;
  if p.pos < len && Bytes.get_uint8 buf p.pos = 46 then begin
    p.pos <- p.pos + 1;
    let frac = ref 0 in
    let digits = ref 0 in
    let fl = ref true in
    while p.pos < len && !fl do
      let c = Bytes.get_uint8 buf p.pos in
      if c >= 48 && c <= 57 then begin
        if !digits < 2 then begin
          frac := !frac * 10 + (c - 48);
          incr digits
        end;
        p.pos <- p.pos + 1
      end else
        fl := false
    done;
    while !digits < 2 do
      frac := !frac * 10;
      incr digits
    done;
    p.dec_sum <- p.dec_sum + !sign * (!iv * 100 + !frac)
  end else
    p.int_sum <- p.int_sum + !sign * !iv

let rec parse_value p =
  skip_ws p;
  if p.pos < p.len then begin
    let c = Bytes.get_uint8 p.buf p.pos in
    if c = 123 then parse_object p
    else if c = 91 then parse_array p
    else if c = 34 then parse_string p
    else if c = 116 then begin p.true_count <- p.true_count + 1; p.pos <- p.pos + 4 end
    else if c = 102 then p.pos <- p.pos + 5
    else if c = 110 then p.pos <- p.pos + 4
    else parse_number p
  end

and parse_object p =
  p.obj_count <- p.obj_count + 1;
  p.pos <- p.pos + 1;
  skip_ws p;
  if p.pos < p.len && Bytes.get_uint8 p.buf p.pos = 125 then
    p.pos <- p.pos + 1
  else begin
    let done_flag = ref false in
    while p.pos < p.len && not !done_flag do
      skip_ws p;
      parse_string p;
      skip_ws p;
      if p.pos < p.len && Bytes.get_uint8 p.buf p.pos = 58 then p.pos <- p.pos + 1;
      parse_value p;
      skip_ws p;
      if p.pos < p.len then begin
        let c = Bytes.get_uint8 p.buf p.pos in
        if c = 44 then p.pos <- p.pos + 1
        else if c = 125 then begin p.pos <- p.pos + 1; done_flag := true end
        else done_flag := true
      end
    done
  end

and parse_array p =
  p.pos <- p.pos + 1;
  skip_ws p;
  if p.pos < p.len && Bytes.get_uint8 p.buf p.pos = 93 then
    p.pos <- p.pos + 1
  else begin
    let done_flag = ref false in
    while p.pos < p.len && not !done_flag do
      parse_value p;
      skip_ws p;
      if p.pos < p.len then begin
        let c = Bytes.get_uint8 p.buf p.pos in
        if c = 44 then p.pos <- p.pos + 1
        else if c = 93 then begin p.pos <- p.pos + 1; done_flag := true end
        else done_flag := true
      end
    done
  end

let append_str dst pos s =
  let sl = String.length s in
  Bytes.blit_string s 0 dst pos sl;
  pos + sl

let append_int dst pos v =
  let p = ref pos in
  let n = ref v in
  if !n < 0 then begin
    Bytes.set dst !p '-';
    incr p;
    n := - !n
  end;
  if !n = 0 then begin
    Bytes.set dst !p '0';
    !p + 1
  end else begin
    let start = !p in
    while !n > 0 do
      Bytes.set_uint8 dst !p (48 + (!n mod 10));
      incr p;
      n := !n / 10
    done;
    let l = ref start in
    let r = ref (!p - 1) in
    while !l < !r do
      let t = Bytes.get dst !l in
      Bytes.set dst !l (Bytes.get dst !r);
      Bytes.set dst !r t;
      incr l;
      decr r
    done;
    !p
  end

let () =
  let count = 100_000 in
  let buf = Bytes.make (count * 128 + 64) '\000' in
  let pos = ref 0 in
  Bytes.set buf !pos '[';
  incr pos;
  for i = 0 to count - 1 do
    if i > 0 then begin Bytes.set buf !pos ','; incr pos end;
    pos := append_str buf !pos "{\"id\":";
    pos := append_int buf !pos i;
    pos := append_str buf !pos (if i mod 3 <> 0 then ",\"active\":true,\"score\":" else ",\"active\":false,\"score\":");
    pos := append_int buf !pos ((i * 17) mod 1000);
    Bytes.set buf !pos '.';
    incr pos;
    let frac = (i * 31) mod 100 in
    if frac < 10 then begin Bytes.set buf !pos '0'; incr pos end;
    pos := append_int buf !pos frac;
    pos := append_str buf !pos (if i land 1 = 0 then ",\"tags\":[\"alpha\"," else ",\"tags\":[\"gamma\",");
    pos := append_str buf !pos (if i land 2 = 0 then "\"beta\"],\"meta\":{\"x\":" else "\"delta\"],\"meta\":{\"x\":");
    pos := append_int buf !pos ((i * 13) mod 500);
    pos := append_str buf !pos ",\"y\":";
    pos := append_int buf !pos (-((i * 7) mod 500));
    pos := append_str buf !pos "}}"
  done;
  Bytes.set buf !pos ']';
  incr pos;
  let p = { buf; len = !pos; pos = 0; obj_count = 0; str_bytes = 0; int_sum = 0; dec_sum = 0; true_count = 0 } in
  parse_value p;
  Printf.printf "RESULT=%d:%d:%d:%d:%d\n" p.obj_count p.str_bytes p.int_sum p.dec_sum p.true_count
