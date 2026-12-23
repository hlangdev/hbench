# frozen_string_literal: true

WIDTH = 4096
HEIGHT = 4096
MAX_ITER = 256
THREADS = 16
MASK64 = 0xFFFFFFFFFFFFFFFF

def mandel_worker(tid)
  row_bytes = WIDTH >> 3
  inv_w = 2.0 / WIDTH
  inv_h = 2.0 / HEIGHT
  row = "\x00".b * row_bytes

  inside = 0
  total_iters = 0
  xor_hash = 0

  y = tid
  while y < HEIGHT
    ci = y * inv_h - 1.0
    byte_acc = 0
    rh = 14695981039346656037 ^ (((y + 1) * 0x9E3779B97F4A7C15) & MASK64)
    x = 0
    while x < WIDTH
      cr = x * inv_w - 1.5
      zr = 0.0
      zi = 0.0
      iter = 0
      while iter < MAX_ITER
        zr2 = zr * zr
        zi2 = zi * zi
        break if zr2 + zi2 > 4.0
        zi = 2.0 * zr * zi + ci
        zr = zr2 - zi2 + cr
        iter += 1
      end
      total_iters += iter
      byte_acc <<= 1
      if iter == MAX_ITER
        byte_acc |= 1
        inside += 1
      end
      if (x & 7) == 7
        row.setbyte(x >> 3, byte_acc)
        rh = ((rh ^ byte_acc) * 1099511628211) & MASK64
        byte_acc = 0
      end
      x += 1
    end
    xor_hash ^= rh
    y += THREADS
  end

  [inside, total_iters, xor_hash]
end

results = Array.new(THREADS)
if Process.respond_to?(:fork)
  $stdout.flush
  readers = Array.new(THREADS)
  pids = Array.new(THREADS)
  t = 0
  while t < THREADS
    r, w = IO.pipe
    r.binmode
    w.binmode
    pid = Process.fork do
      r.close
      readers.each { |rd| rd.close if rd }
      res = mandel_worker(t)
      Marshal.dump(res, w)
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
    results[t] = Marshal.load(readers[t])
    readers[t].close
    t += 1
  end
  pids.each { |pid| Process.waitpid(pid) }
else
  threads = Array.new(THREADS) do |tid|
    Thread.new(tid) { |id| results[id] = mandel_worker(id) }
  end
  threads.each(&:join)
end

inside = 0
iters = 0
hash = 0
t = 0
while t < THREADS
  res = results[t]
  inside += res[0]
  iters += res[1]
  hash ^= res[2]
  t += 1
end

puts "RESULT=#{inside}:#{iters}:#{hash}"
