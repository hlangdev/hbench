# frozen_string_literal: true

MASK64 = 0xFFFFFFFFFFFFFFFF

def mix64(x)
  x = (x + 0x9E3779B97F4A7C15) & MASK64
  x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
  x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK64
  x ^ (x >> 31)
end

class OpenHashMap
  attr_reader :count

  def initialize(cap = 16)
    alloc(cap)
  end

  def alloc(cap)
    @keys = Array.new(cap, 0)
    @vals = Array.new(cap, 0)
    @states = "\x00".b * cap
    @cap = cap
    @count = 0
    @used = 0
  end

  def rehash(new_cap)
    ok = @keys
    ov = @vals
    os = @states
    ocap = @cap
    alloc(new_cap)
    i = 0
    while i < ocap
      if os.getbyte(i) == 1
        put_no_grow(ok[i], ov[i])
      end
      i += 1
    end
  end

  def put_no_grow(key, val)
    mask = @cap - 1
    idx = mix64(key) & mask
    first_tomb = -1
    keys = @keys
    vals = @vals
    states = @states
    while true
      st = states.getbyte(idx)
      if st == 0
        if first_tomb >= 0
          target = first_tomb
        else
          target = idx
          @used += 1
        end
        keys[target] = key
        vals[target] = val
        states.setbyte(target, 1)
        @count += 1
        return
      end
      if st == 1 && keys[idx] == key
        vals[idx] = val
        return
      end
      if st == 2 && first_tomb < 0
        first_tomb = idx
      end
      idx = (idx + 1) & mask
    end
  end

  def put(key, val)
    if (@used + 1) * 10 >= @cap * 7
      next_cap = (@count * 2 < @cap) ? @cap : (@cap * 2)
      rehash(next_cap)
    end
    put_no_grow(key, val)
  end

  def get(key)
    mask = @cap - 1
    idx = mix64(key) & mask
    keys = @keys
    vals = @vals
    states = @states
    while true
      st = states.getbyte(idx)
      return nil if st == 0
      return vals[idx] if st == 1 && keys[idx] == key
      idx = (idx + 1) & mask
    end
  end

  def del(key)
    mask = @cap - 1
    idx = mix64(key) & mask
    keys = @keys
    states = @states
    while true
      st = states.getbyte(idx)
      return false if st == 0
      if st == 1 && keys[idx] == key
        states.setbyte(idx, 2)
        @count -= 1
        return true
      end
      idx = (idx + 1) & mask
    end
  end
end

m = OpenHashMap.new(16)

i = 0
while i < 1_500_000
  m.put(mix64(i + 1), i * 3 + 7)
  i += 1
end

i = 0
while i < 500_000
  m.del(mix64(i + 1))
  i += 1
end

i = 1_500_000
while i < 2_000_000
  m.put(mix64(i + 1), i * 3 + 7)
  i += 1
end

found = 0
vsum = 0
i = 0
while i < 2_000_000
  v = m.get(mix64(i + 1))
  unless v.nil?
    found += 1
    vsum = (vsum + v) & MASK64
  end
  i += 1
end

puts "RESULT=#{m.count}:#{found}:#{vsum}"
