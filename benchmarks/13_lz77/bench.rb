# frozen_string_literal: true

CORPUS_LEN = 16 * 1024 * 1024
HASH_SIZE = 65536
MAX_DIST = 32767
MAX_MATCH = 131
MASK32 = 0xFFFFFFFF
MASK64 = 0xFFFFFFFFFFFFFFFF

def lz77_compress(src, n)
  ht = Array.new(HASH_SIZE, -1)
  dst = String.new(capacity: n + n / 32 + 64, encoding: Encoding::BINARY)

  ip = 0
  lit_start = 0
  limit = n - 4

  while ip <= limit
    v = src.getbyte(ip) |
        (src.getbyte(ip + 1) << 8) |
        (src.getbyte(ip + 2) << 16) |
        (src.getbyte(ip + 3) << 24)
    h = ((v * 2654435761) & MASK32) >> 16
    cand = ht[h]
    ht[h] = ip

    best_len = 0
    best_dist = 0
    if cand >= 0 && ip > cand && (ip - cand) <= MAX_DIST
      dist = ip - cand
      max_l = n - ip
      max_l = MAX_MATCH if max_l > MAX_MATCH
      mlen = 0
      while mlen < max_l && src.getbyte(cand + mlen) == src.getbyte(ip + mlen)
        mlen += 1
      end
      if mlen >= 4
        best_len = mlen
        best_dist = dist
      end
    end

    if best_len >= 4
      while lit_start < ip
        chunk = ip - lit_start
        chunk = 128 if chunk > 128
        dst << (chunk - 1)
        dst << src.byteslice(lit_start, chunk)
        lit_start += chunk
      end
      dst << (128 + (best_len - 4))
      dst << (best_dist & 0xFF)
      dst << ((best_dist >> 8) & 0xFF)

      next_ip = ip + best_len
      cur = ip + 1
      while cur < next_ip && cur <= limit
        cv = src.getbyte(cur) |
             (src.getbyte(cur + 1) << 8) |
             (src.getbyte(cur + 2) << 16) |
             (src.getbyte(cur + 3) << 24)
        ht[((cv * 2654435761) & MASK32) >> 16] = cur
        cur += 1
      end
      ip = next_ip
      lit_start = ip
    else
      ip += 1
    end
  end

  while lit_start < n
    chunk = n - lit_start
    chunk = 128 if chunk > 128
    dst << (chunk - 1)
    dst << src.byteslice(lit_start, chunk)
    lit_start += chunk
  end

  dst
end

def lz77_decompress(src, comp_len, expected_len)
  dst = String.new(capacity: expected_len, encoding: Encoding::BINARY)
  ip = 0
  while ip < comp_len
    tag = src.getbyte(ip)
    ip += 1
    if tag < 128
      len = tag + 1
      dst << src.byteslice(ip, len)
      ip += len
    else
      len = (tag - 128) + 4
      dist = src.getbyte(ip) | (src.getbyte(ip + 1) << 8)
      ip += 2
      match_pos = dst.bytesize - dist
      if dist >= len
        dst << dst.byteslice(match_pos, len)
      else
        k = 0
        while k < len
          dst << dst.getbyte(match_pos + k)
          k += 1
        end
      end
    end
  end
  dst
end

def run_lz77
  base_phrase = "GET /api/v2/telemetry/frame?engine=bitters&shader=spirv16&pass=deferred HTTP/1.1\n".b
  plen = base_phrase.bytesize
  phrases = Array.new(8) do |d|
    s = base_phrase.dup
    s.setbyte(11, 48 + d)
    s.freeze
  end

  src = String.new(capacity: CORPUS_LEN, encoding: Encoding::BINARY)
  rng = 0x123456789ABCDEF0
  pos = 0
  while pos < CORPUS_LEN
    rng = (rng + 0x9E3779B97F4A7C15) & MASK64
    z = rng
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    z ^= (z >> 31)
    if (z & 3) != 0
      rem = CORPUS_LEN - pos
      if rem >= plen
        src << phrases[(z >> 4) & 7]
        pos += plen
      else
        chunk = base_phrase.byteslice(0, rem)
        chunk.setbyte(11, 48 + ((z >> 4) & 7)) if rem > 12
        src << chunk
        pos += rem
      end
    else
      run = 8 + ((z >> 8) & 15)
      rem = CORPUS_LEN - pos
      run = rem if run > rem
      k = 0
      while k < run
        src << (((z >> ((k & 7) * 8)) ^ (pos + k)) & 0xFF)
        k += 1
      end
      pos += run
    end
  end

  comp = lz77_compress(src, CORPUS_LEN)
  comp_len = comp.bytesize
  dec = lz77_decompress(comp, comp_len, CORPUS_LEN)
  raise "LZ77 round-trip mismatch" if dec.bytesize != CORPUS_LEN || dec != src

  h = 14695981039346656037
  i = 0
  while i < CORPUS_LEN
    h = ((h ^ dec.getbyte(i)) * 1099511628211) & MASK64
    i += 1
  end

  [comp_len, h]
end

comp_len, h = run_lz77
puts "RESULT=#{comp_len}:#{h}"
