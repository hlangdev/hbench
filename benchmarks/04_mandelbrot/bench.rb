# frozen_string_literal: true

MASK64 = 0xFFFFFFFFFFFFFFFF

def run_mandelbrot(w, h, max_iter)
  row_bytes = w >> 3
  total = row_bytes * h
  img = "\x00".b * total

  inside = 0
  inv_w = 2.0 / w
  inv_h = 2.0 / h

  y = 0
  while y < h
    ci = y * inv_h - 1.0
    row_off = y * row_bytes
    byte_acc = 0
    x = 0
    while x < w
      cr = x * inv_w - 1.5
      zr = 0.0
      zi = 0.0
      iter = 0
      while iter < max_iter
        zr2 = zr * zr
        zi2 = zi * zi
        break if zr2 + zi2 > 4.0
        zi = 2.0 * zr * zi + ci
        zr = zr2 - zi2 + cr
        iter += 1
      end
      byte_acc <<= 1
      if iter == max_iter
        byte_acc |= 1
        inside += 1
      end
      if (x & 7) == 7
        img.setbyte(row_off + (x >> 3), byte_acc)
        byte_acc = 0
      end
      x += 1
    end
    y += 1
  end

  hash = 14695981039346656037
  i = 0
  while i < total
    hash = ((hash ^ img.getbyte(i)) * 1099511628211) & MASK64
    i += 1
  end

  [inside, hash]
end

inside, hash = run_mandelbrot(2048, 2048, 256)
puts "RESULT=#{inside}:#{hash}"
