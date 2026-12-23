# frozen_string_literal: true

MASK64 = 0xFFFFFFFFFFFFFFFF

def insertion_sort(a, lo, hi)
  i = lo + 1
  while i <= hi
    key = a[i]
    j = i
    while j > lo && a[j - 1] > key
      a[j] = a[j - 1]
      j -= 1
    end
    a[j] = key
    i += 1
  end
end

def quicksort(a, n)
  return if n <= 1

  stack_lo = Array.new(128, 0)
  stack_hi = Array.new(128, 0)
  sp = 0
  stack_lo[sp] = 0
  stack_hi[sp] = n - 1
  sp += 1

  while sp > 0
    sp -= 1
    lo = stack_lo[sp]
    hi = stack_hi[sp]

    while hi > lo
      if hi - lo <= 16
        insertion_sort(a, lo, hi)
        break
      end

      mid = lo + ((hi - lo) >> 1)
      if a[mid] < a[lo]
        t = a[lo]; a[lo] = a[mid]; a[mid] = t
      end
      if a[hi] < a[lo]
        t = a[lo]; a[lo] = a[hi]; a[hi] = t
      end
      if a[hi] < a[mid]
        t = a[mid]; a[mid] = a[hi]; a[hi] = t
      end
      pivot = a[mid]

      i = lo
      j = hi
      while true
        i += 1 while a[i] < pivot
        j -= 1 while a[j] > pivot
        break if i >= j
        t = a[i]; a[i] = a[j]; a[j] = t
        i += 1
        j -= 1
      end

      if j - lo < hi - (j + 1)
        if j + 1 < hi
          stack_lo[sp] = j + 1
          stack_hi[sp] = hi
          sp += 1
        end
        hi = j
      else
        if lo < j
          stack_lo[sp] = lo
          stack_hi[sp] = j
          sp += 1
        end
        lo = j + 1
      end
    end
  end
end

n = 2_000_000
a = Array.new(n, 0)

s = 0x123456789ABCDEF0
i = 0
while i < n
  s = (s + 0x9E3779B97F4A7C15) & MASK64
  z = s
  z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
  z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
  a[i] = z ^ (z >> 31)
  i += 1
end

quicksort(a, n)

ok = 1
i = 1
while i < n
  if a[i - 1] > a[i]
    ok = 0
    break
  end
  i += 1
end

puts "RESULT=#{ok}:#{a[0]}:#{a[n >> 1]}:#{a[n - 1]}"
