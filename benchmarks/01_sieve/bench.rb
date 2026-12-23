# frozen_string_literal: true

def run_sieve(limit)
  max_k = (limit - 1) >> 1
  nbytes = (max_k >> 3) + 1
  bits = "\x00".b * nbytes

  k = 1
  while true
    p = (k << 1) + 1
    break if p * p > limit
    if ((bits.getbyte(k >> 3) >> (k & 7)) & 1) == 0
      j = (p * p - 1) >> 1
      while j <= max_k
        bi = j >> 3
        bits.setbyte(bi, bits.getbyte(bi) | (1 << (j & 7)))
        j += p
      end
    end
    k += 1
  end

  bits.setbyte(0, bits.getbyte(0) | 1)
  full_bytes = max_k >> 3
  rem_bits = max_k & 7
  if rem_bits < 7
    last_mask = (~((1 << (rem_bits + 1)) - 1)) & 0xFF
    bits.setbyte(full_bytes, bits.getbyte(full_bytes) | last_mask)
  end

  count = 1
  xsum = 2
  bi = 0
  while bi <= full_bytes
    inv = bits.getbyte(bi) ^ 0xFF
    if inv != 0
      base_p = (bi << 4) + 1
      if (inv & 1) != 0
        count += 1
        xsum ^= base_p
      end
      if (inv & 2) != 0
        count += 1
        xsum ^= base_p + 2
      end
      if (inv & 4) != 0
        count += 1
        xsum ^= base_p + 4
      end
      if (inv & 8) != 0
        count += 1
        xsum ^= base_p + 6
      end
      if (inv & 16) != 0
        count += 1
        xsum ^= base_p + 8
      end
      if (inv & 32) != 0
        count += 1
        xsum ^= base_p + 10
      end
      if (inv & 64) != 0
        count += 1
        xsum ^= base_p + 12
      end
      if (inv & 128) != 0
        count += 1
        xsum ^= base_p + 14
      end
    end
    bi += 1
  end

  [count, xsum]
end

count, xsum = run_sieve(100_000_000)
puts "RESULT=#{count}:#{xsum}"
