# frozen_string_literal: true

MAT_N = 1024
THREADS = 16

def matmul_worker(r0, r1, a, b)
  n = MAT_N
  rows = r1 - r0
  c_rows = Array.new(rows) { Array.new(n, 0.0) }

  i = r0
  while i < r1
    ci = c_rows[i - r0]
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

  diag = Array.new(rows, 0.0)
  i = 0
  while i < rows
    diag[i] = c_rows[i][r0 + i]
    i += 1
  end

  samples = []
  base = r0 * n
  rem = base % 7
  idx = rem == 0 ? base : base + (7 - rem)
  end_idx = r1 * n
  while idx < end_idx
    samples << c_rows[(idx >> 10) - r0][idx & 1023]
    idx += 7
  end

  [diag, samples]
end

n = MAT_N
a = Array.new(n) { Array.new(n, 0.0) }
b = Array.new(n) { Array.new(n, 0.0) }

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

rows_per = n / THREADS
trace = 0.0
sample = 0.0

if Process.respond_to?(:fork)
  $stdout.flush
  readers = Array.new(THREADS)
  pids = Array.new(THREADS)
  t = 0
  while t < THREADS
    r0 = t * rows_per
    r1 = r0 + rows_per
    r, w = IO.pipe
    r.binmode
    w.binmode
    pid = Process.fork do
      r.close
      readers.each { |rd| rd.close if rd }
      diag, samples = matmul_worker(r0, r1, a, b)
      w.write(diag.pack("E*"))
      w.write(samples.pack("E*"))
      w.close
      exit!(0)
    end
    w.close
    readers[t] = r
    pids[t] = pid
    t += 1
  end

  t = 0
  while t < THREADS
    raw = readers[t].read
    readers[t].close
    vals = raw.unpack("E*")
    k = 0
    while k < rows_per
      trace += vals[k]
      k += 1
    end
    len = vals.length
    while k < len
      sample += vals[k]
      k += 1
    end
    t += 1
  end
  pids.each { |pid| Process.waitpid(pid) }
else
  results = Array.new(THREADS)
  threads = Array.new(THREADS) do |tid|
    r0 = tid * rows_per
    r1 = r0 + rows_per
    Thread.new(tid, r0, r1) { |id, lo, hi| results[id] = matmul_worker(lo, hi, a, b) }
  end
  threads.each(&:join)
  t = 0
  while t < THREADS
    diag, samples = results[t]
    diag.each { |v| trace += v }
    samples.each { |v| sample += v }
    t += 1
  end
end

tr = (trace * 1_000_000.0 + (trace < 0.0 ? -0.5 : 0.5)).to_i
sp = (sample * 1_000_000.0 + (sample < 0.0 ? -0.5 : 0.5)).to_i
puts "RESULT=#{tr}:#{sp}"
