# frozen_string_literal: true

MASK32 = 0xFFFFFFFF

IV = [
  0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
  0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19
].freeze

FLAG_CHUNK_START = 1
FLAG_CHUNK_END = 2
FLAG_PARENT = 4
FLAG_ROOT = 8

def blake3_compress(cv, words, counter, block_len, flags, out)
  s0 = cv[0]; s1 = cv[1]; s2 = cv[2]; s3 = cv[3]
  s4 = cv[4]; s5 = cv[5]; s6 = cv[6]; s7 = cv[7]
  s8 = 0x6A09E667; s9 = 0xBB67AE85; s10 = 0x3C6EF372; s11 = 0xA54FF53A
  s12 = counter & MASK32
  s13 = (counter >> 32) & MASK32
  s14 = block_len
  s15 = flags

  m0 = words[0]; m1 = words[1]; m2 = words[2]; m3 = words[3]
  m4 = words[4]; m5 = words[5]; m6 = words[6]; m7 = words[7]
  m8 = words[8]; m9 = words[9]; m10 = words[10]; m11 = words[11]
  m12 = words[12]; m13 = words[13]; m14 = words[14]; m15 = words[15]

  r = 0
  while r < 7
    s0 = (s0 + s4 + m0) & MASK32
    t = s12 ^ s0; s12 = ((t >> 16) | (t << 16)) & MASK32
    s8 = (s8 + s12) & MASK32
    t = s4 ^ s8; s4 = ((t >> 12) | (t << 20)) & MASK32
    s0 = (s0 + s4 + m1) & MASK32
    t = s12 ^ s0; s12 = ((t >> 8) | (t << 24)) & MASK32
    s8 = (s8 + s12) & MASK32
    t = s4 ^ s8; s4 = ((t >> 7) | (t << 25)) & MASK32

    s1 = (s1 + s5 + m2) & MASK32
    t = s13 ^ s1; s13 = ((t >> 16) | (t << 16)) & MASK32
    s9 = (s9 + s13) & MASK32
    t = s5 ^ s9; s5 = ((t >> 12) | (t << 20)) & MASK32
    s1 = (s1 + s5 + m3) & MASK32
    t = s13 ^ s1; s13 = ((t >> 8) | (t << 24)) & MASK32
    s9 = (s9 + s13) & MASK32
    t = s5 ^ s9; s5 = ((t >> 7) | (t << 25)) & MASK32

    s2 = (s2 + s6 + m4) & MASK32
    t = s14 ^ s2; s14 = ((t >> 16) | (t << 16)) & MASK32
    s10 = (s10 + s14) & MASK32
    t = s6 ^ s10; s6 = ((t >> 12) | (t << 20)) & MASK32
    s2 = (s2 + s6 + m5) & MASK32
    t = s14 ^ s2; s14 = ((t >> 8) | (t << 24)) & MASK32
    s10 = (s10 + s14) & MASK32
    t = s6 ^ s10; s6 = ((t >> 7) | (t << 25)) & MASK32

    s3 = (s3 + s7 + m6) & MASK32
    t = s15 ^ s3; s15 = ((t >> 16) | (t << 16)) & MASK32
    s11 = (s11 + s15) & MASK32
    t = s7 ^ s11; s7 = ((t >> 12) | (t << 20)) & MASK32
    s3 = (s3 + s7 + m7) & MASK32
    t = s15 ^ s3; s15 = ((t >> 8) | (t << 24)) & MASK32
    s11 = (s11 + s15) & MASK32
    t = s7 ^ s11; s7 = ((t >> 7) | (t << 25)) & MASK32

    s0 = (s0 + s5 + m8) & MASK32
    t = s15 ^ s0; s15 = ((t >> 16) | (t << 16)) & MASK32
    s10 = (s10 + s15) & MASK32
    t = s5 ^ s10; s5 = ((t >> 12) | (t << 20)) & MASK32
    s0 = (s0 + s5 + m9) & MASK32
    t = s15 ^ s0; s15 = ((t >> 8) | (t << 24)) & MASK32
    s10 = (s10 + s15) & MASK32
    t = s5 ^ s10; s5 = ((t >> 7) | (t << 25)) & MASK32

    s1 = (s1 + s6 + m10) & MASK32
    t = s12 ^ s1; s12 = ((t >> 16) | (t << 16)) & MASK32
    s11 = (s11 + s12) & MASK32
    t = s6 ^ s11; s6 = ((t >> 12) | (t << 20)) & MASK32
    s1 = (s1 + s6 + m11) & MASK32
    t = s12 ^ s1; s12 = ((t >> 8) | (t << 24)) & MASK32
    s11 = (s11 + s12) & MASK32
    t = s6 ^ s11; s6 = ((t >> 7) | (t << 25)) & MASK32

    s2 = (s2 + s7 + m12) & MASK32
    t = s13 ^ s2; s13 = ((t >> 16) | (t << 16)) & MASK32
    s8 = (s8 + s13) & MASK32
    t = s7 ^ s8; s7 = ((t >> 12) | (t << 20)) & MASK32
    s2 = (s2 + s7 + m13) & MASK32
    t = s13 ^ s2; s13 = ((t >> 8) | (t << 24)) & MASK32
    s8 = (s8 + s13) & MASK32
    t = s7 ^ s8; s7 = ((t >> 7) | (t << 25)) & MASK32

    s3 = (s3 + s4 + m14) & MASK32
    t = s14 ^ s3; s14 = ((t >> 16) | (t << 16)) & MASK32
    s9 = (s9 + s14) & MASK32
    t = s4 ^ s9; s4 = ((t >> 12) | (t << 20)) & MASK32
    s3 = (s3 + s4 + m15) & MASK32
    t = s14 ^ s3; s14 = ((t >> 8) | (t << 24)) & MASK32
    s9 = (s9 + s14) & MASK32
    t = s4 ^ s9; s4 = ((t >> 7) | (t << 25)) & MASK32

    if r < 6
      m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15 =
        m2, m6, m3, m10, m7, m0, m4, m13, m1, m11, m12, m5, m9, m14, m15, m8
    end
    r += 1
  end

  out[0] = s0 ^ s8
  out[1] = s1 ^ s9
  out[2] = s2 ^ s10
  out[3] = s3 ^ s11
  out[4] = s4 ^ s12
  out[5] = s5 ^ s13
  out[6] = s6 ^ s14
  out[7] = s7 ^ s15
end

def hash_chunk_1024(chunk, base_off, chunk_counter, out_cv, words)
  out_cv[0] = 0x6A09E667; out_cv[1] = 0xBB67AE85
  out_cv[2] = 0x3C6EF372; out_cv[3] = 0xA54FF53A
  out_cv[4] = 0x510E527F; out_cv[5] = 0x9B05688C
  out_cv[6] = 0x1F83D9AB; out_cv[7] = 0x5BE0CD19

  b = 0
  while b < 16
    bp = base_off + (b << 6)
    i = 0
    while i < 16
      o = bp + (i << 2)
      words[i] = chunk.getbyte(o) |
                 (chunk.getbyte(o + 1) << 8) |
                 (chunk.getbyte(o + 2) << 16) |
                 (chunk.getbyte(o + 3) << 24)
      i += 1
    end
    fl = 0
    fl |= FLAG_CHUNK_START if b == 0
    fl |= FLAG_CHUNK_END if b == 15
    blake3_compress(out_cv, words, chunk_counter, 64, fl, out_cv)
    b += 1
  end
end

def run_blake3
  buf_len = 1_048_576
  buf = "\x00".b * buf_len
  i = 0
  while i < buf_len
    buf.setbyte(i, ((i * 31 + 17) ^ (i >> 7)) & 0xFF)
    i += 1
  end

  cv_stack = Array.new(54) { Array.new(8, 0) }
  stack_len = 0
  chunk_counter = 0
  new_cv = Array.new(8, 0)
  words = Array.new(16, 0)

  rep = 0
  while rep < 128
    off = 0
    while off < buf_len
      hash_chunk_1024(buf, off, chunk_counter, new_cv, words)
      chunk_counter += 1
      total_chunks = chunk_counter
      while (total_chunks & 1) == 0
        stack_len -= 1
        left_cv = cv_stack[stack_len]
        k = 0
        while k < 8
          words[k] = left_cv[k]
          words[8 + k] = new_cv[k]
          k += 1
        end
        fl = FLAG_PARENT
        fl |= FLAG_ROOT if total_chunks == 131_072 && stack_len == 0
        blake3_compress(IV, words, 0, 64, fl, new_cv)
        total_chunks >>= 1
      end
      dst_cv = cv_stack[stack_len]
      k = 0
      while k < 8
        dst_cv[k] = new_cv[k]
        k += 1
      end
      stack_len += 1
      off += 1024
    end
    rep += 1
  end

  root = cv_stack[0]
  hex = String.new(capacity: 64)
  i = 0
  while i < 8
    w = root[i]
    hex << format("%02x%02x%02x%02x", w & 0xFF, (w >> 8) & 0xFF, (w >> 16) & 0xFF, (w >> 24) & 0xFF)
    i += 1
  end
  hex
end

puts "RESULT=#{run_blake3}"
