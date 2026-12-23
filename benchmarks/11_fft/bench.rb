# frozen_string_literal: true

FFT_N = 262_144
FFT_PASSES = 12
PI = 3.14159265358979323846

def fft_inplace(re, im, n)
  j = 0
  i = 1
  while i < n
    bit = n >> 1
    while (j & bit) != 0
      j ^= bit
      bit >>= 1
    end
    j ^= bit
    if i < j
      tr = re[i]; re[i] = re[j]; re[j] = tr
      ti = im[i]; im[i] = im[j]; im[j] = ti
    end
    i += 1
  end

  len = 2
  while len <= n
    half = len >> 1
    ang = -2.0 * PI / len
    wlen_r = Math.cos(ang)
    wlen_i = Math.sin(ang)
    i = 0
    while i < n
      wr = 1.0
      wi = 0.0
      k = 0
      while k < half
        u = i + k
        v = u + half
        rv = re[v]
        iv = im[v]
        vr = rv * wr - iv * wi
        vi = rv * wi + iv * wr
        ur = re[u]
        ui = im[u]
        re[u] = ur + vr
        im[u] = ui + vi
        re[v] = ur - vr
        im[v] = ui - vi
        nwr = wr * wlen_r - wi * wlen_i
        nwi = wr * wlen_i + wi * wlen_r
        wr = nwr
        wi = nwi
        k += 1
      end
      i += len
    end
    len <<= 1
  end
end

def run_fft
  re = Array.new(FFT_N, 0.0)
  im = Array.new(FFT_N, 0.0)

  sum_r = 0.0
  sum_i = 0.0
  p = 0
  while p < FFT_PASSES
    p31 = p * 31 + 19
    p97 = p * 97 + 7
    i = 0
    while i < FFT_N
      v1 = (i * 73 + p31) & 1023
      v2 = (i * 19 + p97) & 1023
      re[i] = (v1 - 512.0) / 512.0
      im[i] = (v2 - 512.0) / 1024.0
      i += 1
    end
    fft_inplace(re, im, FFT_N)
    i = 0
    while i < FFT_N
      sum_r += re[i]
      sum_i += im[i]
      i += 17
    end
    p += 1
  end

  qr = (sum_r * 100.0 + (sum_r < 0.0 ? -0.5 : 0.5)).to_i
  qi = (sum_i * 100.0 + (sum_i < 0.0 ? -0.5 : 0.5)).to_i
  [qr, qi]
end

qr, qi = run_fft
puts "RESULT=#{qr}:#{qi}"
