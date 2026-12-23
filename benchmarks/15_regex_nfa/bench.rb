# frozen_string_literal: true

OP_CHAR = 0
OP_RANGE = 1
OP_ANY = 2
OP_SPLIT = 3
OP_JMP = 4
OP_MATCH = 5

NUM_STATES = 29
NUM_LINES = 400_000
LINE_LEN = 64
MASK64 = 0xFFFFFFFFFFFFFFFF

# Pattern: .*(err|warn)[0-9]+:[a-z]+(dx|vk)[0-9a-f]+
PROG_OP = [
  OP_SPLIT, OP_ANY, OP_JMP,
  OP_SPLIT, OP_CHAR, OP_CHAR, OP_CHAR, OP_JMP, OP_CHAR, OP_CHAR, OP_CHAR, OP_CHAR,
  OP_RANGE, OP_SPLIT,
  OP_CHAR,
  OP_RANGE, OP_SPLIT,
  OP_SPLIT, OP_CHAR, OP_CHAR, OP_JMP, OP_CHAR, OP_CHAR,
  OP_SPLIT, OP_RANGE, OP_JMP, OP_RANGE, OP_SPLIT,
  OP_MATCH
].freeze

PROG_C1 = [
  0, 0, 0,
  0, 101, 114, 114, 0, 119, 97, 114, 110,
  48, 0,
  58,
  97, 0,
  0, 100, 120, 0, 118, 107,
  0, 48, 0, 97, 0,
  0
].freeze

PROG_C2 = [
  0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0, 0,
  57, 0,
  0,
  122, 0,
  0, 0, 0, 0, 0, 0,
  0, 57, 0, 102, 0,
  0
].freeze

PROG_X = [
  3, 0, 0,
  4, 0, 0, 0, 12, 0, 0, 0, 0,
  0, 12,
  0,
  0, 15,
  18, 0, 0, 23, 0, 0,
  24, 0, 27, 0, 23,
  0
].freeze

PROG_Y = [
  1, 0, 0,
  8, 0, 0, 0, 0, 0, 0, 0, 0,
  0, 14,
  0,
  0, 17,
  21, 0, 0, 0, 0, 0,
  26, 0, 0, 0, 28,
  0
].freeze

HEX_BYTES = "0123456789abcdef".bytes.freeze

def add_state(list, len, visited, gen, pc, stack)
  prog_op = PROG_OP
  prog_x = PROG_X
  prog_y = PROG_Y

  sp = 1
  stack[0] = pc
  while sp > 0
    sp -= 1
    s = stack[sp]
    next if visited[s] == gen
    visited[s] = gen
    op = prog_op[s]
    if op == OP_SPLIT
      stack[sp] = prog_y[s]
      stack[sp + 1] = prog_x[s]
      sp += 2
    elsif op == OP_JMP
      stack[sp] = prog_x[s]
      sp += 1
    else
      list[len] = s
      len += 1
    end
  end
  len
end

def run_nfa
  prog_op = PROG_OP
  prog_c1 = PROG_C1
  prog_c2 = PROG_C2
  hex_bytes = HEX_BYTES

  line = Array.new(LINE_LEN, 0)
  visited = Array.new(NUM_STATES, 0)
  cur = Array.new(NUM_STATES, 0)
  nxt = Array.new(NUM_STATES, 0)
  stack = Array.new(64, 0)

  gen = 0
  rng = 0xCAFEBABE12345678
  matches = 0
  checksum = 14695981039346656037

  idx = 0
  while idx < NUM_LINES
    rng = (rng + 0x9E3779B97F4A7C15) & MASK64
    r0 = rng
    r0 = ((r0 ^ (r0 >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    r0 = ((r0 ^ (r0 >> 27)) * 0x94D049BB133111EB) & MASK64
    r0 ^= (r0 >> 31)

    rng = (rng + 0x9E3779B97F4A7C15) & MASK64
    r1 = rng
    r1 = ((r1 ^ (r1 >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    r1 = ((r1 ^ (r1 >> 27)) * 0x94D049BB133111EB) & MASK64
    r1 ^= (r1 >> 31)

    i = 0
    while i < LINE_LEN
      line[i] = 97 + (((r0 + i * 7 + idx) & MASK64) % 26)
      i += 1
    end

    pos = r0 & 31
    kind = (r0 >> 8) & 7
    if kind < 5
      if (kind & 1) == 0
        line[pos] = 101; line[pos + 1] = 114; line[pos + 2] = 114
        pos += 3
      else
        line[pos] = 119; line[pos + 1] = 97; line[pos + 2] = 114; line[pos + 3] = 110
        pos += 4
      end
      line[pos] = 48 + (r1 % 10)
      line[pos + 1] = 48 + ((r1 >> 4) % 10)
      line[pos + 2] = (kind == 4) ? 95 : 58
      line[pos + 3] = 115
      line[pos + 4] = 104
      line[pos + 5] = 100
      pos += 6
      r1_low = r1 & 3
      if r1_low == 0
        line[pos] = 100; line[pos + 1] = 120
      elsif r1_low == 1
        line[pos] = 118; line[pos + 1] = 107
      else
        line[pos] = 103; line[pos + 1] = 108
      end
      line[pos + 2] = hex_bytes[(r1 >> 8) & 15]
      line[pos + 3] = hex_bytes[(r1 >> 12) & 15]
    end

    gen += 1
    cur_len = add_state(cur, 0, visited, gen, 0, stack)
    matched = false

    i = 0
    while i < LINE_LEN
      ch = line[i]
      nxt_len = 0
      gen += 1
      k = 0
      while k < cur_len
        s = cur[k]
        op = prog_op[s]
        if op == OP_MATCH
          matched = true
          break
        elsif op == OP_CHAR
          if ch == prog_c1[s]
            nxt_len = add_state(nxt, nxt_len, visited, gen, s + 1, stack)
          end
        elsif op == OP_RANGE
          if ch >= prog_c1[s] && ch <= prog_c2[s]
            nxt_len = add_state(nxt, nxt_len, visited, gen, s + 1, stack)
          end
        elsif op == OP_ANY
          nxt_len = add_state(nxt, nxt_len, visited, gen, s + 1, stack)
        end
        k += 1
      end
      break if matched
      cur_len = nxt_len
      break if cur_len == 0
      tmp = cur
      cur = nxt
      nxt = tmp
      i += 1
    end

    unless matched
      k = 0
      while k < cur_len
        if prog_op[cur[k]] == OP_MATCH
          matched = true
          break
        end
        k += 1
      end
    end

    if matched
      matches += 1
      checksum = ((checksum ^ idx) * 1099511628211) & MASK64
    end

    idx += 1
  end

  [matches, checksum]
end

matches, checksum = run_nfa
puts "RESULT=#{matches}:#{checksum}"
