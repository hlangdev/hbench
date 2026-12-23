# frozen_string_literal: true

NUM_NODES = 200_000
DEG = 6
NUM_EDGES = NUM_NODES * DEG
INF_DIST = 0x3fffffffffffffff
MASK64 = 0xFFFFFFFFFFFFFFFF

def run_dijkstra
  to = Array.new(NUM_EDGES, 0)
  wt = Array.new(NUM_EDGES, 0)
  dist = Array.new(NUM_NODES, INF_DIST)

  rng = 0x123456789abcdef0
  u = 0
  while u < NUM_NODES
    base = u * DEG
    to[base] = (u + 1 < NUM_NODES) ? (u + 1) : 0

    rng = (rng + 0x9e3779b97f4a7c15) & MASK64
    z = rng
    z = ((z ^ (z >> 30)) * 0xbf58476d1ce4e5b9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94d049bb133111eb) & MASK64
    z ^= (z >> 31)
    wt[base] = (z % 997) + 1

    k = 1
    while k < DEG
      rng = (rng + 0x9e3779b97f4a7c15) & MASK64
      r1 = rng
      r1 = ((r1 ^ (r1 >> 30)) * 0xbf58476d1ce4e5b9) & MASK64
      r1 = ((r1 ^ (r1 >> 27)) * 0x94d049bb133111eb) & MASK64
      r1 ^= (r1 >> 31)

      rng = (rng + 0x9e3779b97f4a7c15) & MASK64
      r2 = rng
      r2 = ((r2 ^ (r2 >> 30)) * 0xbf58476d1ce4e5b9) & MASK64
      r2 = ((r2 ^ (r2 >> 27)) * 0x94d049bb133111eb) & MASK64
      r2 ^= (r2 >> 31)

      to[base + k] = r1 % NUM_NODES
      wt[base + k] = (r2 % 997) + 1
      k += 1
    end
    u += 1
  end

  h_dist = Array.new(1024, 0)
  h_node = Array.new(1024, 0)
  checksum = 0
  max_dist = 0

  src = 0
  while src < 3
    dist.fill(INF_DIST)
    hlen = 0
    dist[src] = 0
    h_dist[0] = 0
    h_node[0] = src
    hlen = 1

    while hlen > 0
      cur_d = h_dist[0]
      cur_u = h_node[0]
      hlen -= 1
      if hlen > 0
        last_d = h_dist[hlen]
        last_u = h_node[hlen]
        i = 0
        while true
          l = (i << 1) + 1
          break if l >= hlen
          r = l + 1
          c = (r < hlen && h_dist[r] < h_dist[l]) ? r : l
          break if last_d <= h_dist[c]
          h_dist[i] = h_dist[c]
          h_node[i] = h_node[c]
          i = c
        end
        h_dist[i] = last_d
        h_node[i] = last_u
      end

      next if cur_d > dist[cur_u]

      base = cur_u * DEG
      k = 0
      while k < DEG
        v = to[base + k]
        nd = cur_d + wt[base + k]
        if nd < dist[v]
          dist[v] = nd
          idx = hlen
          hlen += 1
          while idx > 0
            p = (idx - 1) >> 1
            break if h_dist[p] <= nd
            h_dist[idx] = h_dist[p]
            h_node[idx] = h_node[p]
            idx = p
          end
          h_dist[idx] = nd
          h_node[idx] = v
        end
        k += 1
      end
    end

    i = 0
    while i < NUM_NODES
      d = dist[i]
      checksum = (checksum + d) & MASK64
      max_dist = d if d > max_dist
      i += 1
    end
    src += 1
  end

  [checksum, max_dist]
end

checksum, max_dist = run_dijkstra
puts "RESULT=#{checksum} #{max_dist}"
