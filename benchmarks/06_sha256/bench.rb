# frozen_string_literal: true

MASK32 = 0xFFFFFFFF

K = [
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
].freeze

class Sha256
  def initialize
    @h = [
      0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
      0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    ]
    @buf = "\x00".b * 64
    @buf_len = 0
    @total_len = 0
    @w = Array.new(64, 0)
  end

  def compress(blk, off)
    w = @w
    k = K
    i = 0
    while i < 16
      b = off + (i << 2)
      w[i] = (blk.getbyte(b) << 24) |
             (blk.getbyte(b + 1) << 16) |
             (blk.getbyte(b + 2) << 8) |
             blk.getbyte(b + 3)
      i += 1
    end
    while i < 64
      v15 = w[i - 15]
      s0 = (((v15 >> 7) | (v15 << 25)) ^ ((v15 >> 18) | (v15 << 14)) ^ (v15 >> 3)) & MASK32
      v2 = w[i - 2]
      s1 = (((v2 >> 17) | (v2 << 15)) ^ ((v2 >> 19) | (v2 << 13)) ^ (v2 >> 10)) & MASK32
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) & MASK32
      i += 1
    end

    h = @h
    a = h[0]
    b = h[1]
    c = h[2]
    d = h[3]
    e = h[4]
    f = h[5]
    g = h[6]
    hh = h[7]

    i = 0
    while i < 64
      s1 = (((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))) & MASK32
      ch = (e & f) ^ ((e ^ MASK32) & g)
      t1 = (hh + s1 + ch + k[i] + w[i]) & MASK32
      s0 = (((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))) & MASK32
      maj = (a & b) ^ (a & c) ^ (b & c)
      t2 = (s0 + maj) & MASK32
      hh = g
      g = f
      f = e
      e = (d + t1) & MASK32
      d = c
      c = b
      b = a
      a = (t1 + t2) & MASK32
      i += 1
    end

    h[0] = (h[0] + a) & MASK32
    h[1] = (h[1] + b) & MASK32
    h[2] = (h[2] + c) & MASK32
    h[3] = (h[3] + d) & MASK32
    h[4] = (h[4] + e) & MASK32
    h[5] = (h[5] + f) & MASK32
    h[6] = (h[6] + g) & MASK32
    h[7] = (h[7] + hh) & MASK32
  end

  def update(data, len)
    @total_len += len
    off = 0
    if @buf_len > 0
      need = 64 - @buf_len
      take = len < need ? len : need
      j = 0
      while j < take
        @buf.setbyte(@buf_len + j, data.getbyte(j))
        j += 1
      end
      @buf_len += take
      off += take
      if @buf_len == 64
        compress(@buf, 0)
        @buf_len = 0
      end
    end
    while off + 64 <= len
      compress(data, off)
      off += 64
    end
    while off < len
      @buf.setbyte(@buf_len, data.getbyte(off))
      @buf_len += 1
      off += 1
    end
  end

  def finish_hex
    bits = @total_len * 8
    @buf.setbyte(@buf_len, 0x80)
    @buf_len += 1
    if @buf_len > 56
      while @buf_len < 64
        @buf.setbyte(@buf_len, 0)
        @buf_len += 1
      end
      compress(@buf, 0)
      @buf_len = 0
    end
    while @buf_len < 56
      @buf.setbyte(@buf_len, 0)
      @buf_len += 1
    end
    i = 0
    while i < 8
      @buf.setbyte(56 + i, (bits >> (56 - i * 8)) & 0xFF)
      i += 1
    end
    compress(@buf, 0)
    h = @h
    format("%08x%08x%08x%08x%08x%08x%08x%08x", h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7])
  end
end

chunk_len = 1_048_576
chunk = "\x00".b * chunk_len
i = 0
while i < chunk_len
  chunk.setbyte(i, ((i * 31 + 17) ^ (i >> 7)) & 0xFF)
  i += 1
end

st = Sha256.new
r = 0
while r < 128
  st.update(chunk, chunk_len)
  r += 1
end

puts "RESULT=#{st.finish_hex}"
