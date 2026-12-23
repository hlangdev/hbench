# frozen_string_literal: true

def run_matmul(n)
  nn = n * n
  a = Array.new(n) { Array.new(n, 0.0) }
  b = Array.new(n) { Array.new(n, 0.0) }
  c = Array.new(n) { Array.new(n, 0.0) }

  i = 0
  while i < n
    ai = a[i]
    bi = b[i]
    j = 0
    while j < n
      ai[j] = (((i * 131 + j * 17) % 1024) - 512.0) / 512.0
      bi[j] = (((i * 37 + j * 97) % 1024) - 512.0) / 512.0
      j += 1
    end
    i += 1
  end

  i = 0
  while i < n
    ci = c[i]
    ai = a[i]
    k = 0
    while k < n
      aik = ai[k]
      bk = b[k]
      j = 0
      while j < n
        ci[j] += aik * bk[j]
        j += 1
      end
      k += 1
    end
    i += 1
  end

  trace = 0.0
  i = 0
  while i < n
    trace += c[i][i]
    i += 1
  end

  sample = 0.0
  idx = 0
  while idx < nn
    sample += c[idx / n][idx % n]
    idx += 7
  end

  tr = (trace * 1_000_000.0 + (trace < 0.0 ? -0.5 : 0.5)).to_i
  sp = (sample * 1_000_000.0 + (sample < 0.0 ? -0.5 : 0.5)).to_i
  [tr, sp]
end

tr, sp = run_matmul(512)
puts "RESULT=#{tr}:#{sp}"
