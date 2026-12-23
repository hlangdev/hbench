import heapq


def main() -> None:
    NUM_NODES = 200_000
    DEG = 6
    NUM_EDGES = NUM_NODES * DEG
    INF_DIST = 0x3FFFFFFFFFFFFFFF

    M64 = 0xFFFFFFFFFFFFFFFF
    C1 = 0x9E3779B97F4A7C15
    C2 = 0xBF58476D1CE4E5B9
    C3 = 0x94D049BB133111EB

    to = [0] * NUM_EDGES
    wt = [0] * NUM_EDGES

    rng = 0x123456789ABCDEF0
    base = 0
    for u in range(NUM_NODES):
        to[base] = u + 1 if u + 1 < NUM_NODES else 0
        rng = (rng + C1) & M64
        z = ((rng ^ (rng >> 30)) * C2) & M64
        z = ((z ^ (z >> 27)) * C3) & M64
        wt[base] = ((z ^ (z >> 31)) % 997) + 1

        for k in range(1, DEG):
            rng = (rng + C1) & M64
            z = ((rng ^ (rng >> 30)) * C2) & M64
            z = ((z ^ (z >> 27)) * C3) & M64
            r1 = z ^ (z >> 31)

            rng = (rng + C1) & M64
            z = ((rng ^ (rng >> 30)) * C2) & M64
            z = ((z ^ (z >> 27)) * C3) & M64
            r2 = z ^ (z >> 31)

            to[base + k] = r1 % NUM_NODES
            wt[base + k] = (r2 % 997) + 1
        base += DEG

    heappush = heapq.heappush
    heappop = heapq.heappop
    checksum = 0
    max_dist = 0
    node_mask = 0x3FFFF  # 18 bits (> 200,000)

    for src in range(3):
        dist = [INF_DIST] * NUM_NODES
        dist[src] = 0
        heap = [src]  # (0 << 18) | src

        while heap:
            item = heappop(heap)
            d = item >> 18
            u = item & node_mask
            if d > dist[u]:
                continue
            b = u * 6

            v = to[b]
            nd = d + wt[b]
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd << 18) | v)

            v = to[b + 1]
            nd = d + wt[b + 1]
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd << 18) | v)

            v = to[b + 2]
            nd = d + wt[b + 2]
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd << 18) | v)

            v = to[b + 3]
            nd = d + wt[b + 3]
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd << 18) | v)

            v = to[b + 4]
            nd = d + wt[b + 4]
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd << 18) | v)

            v = to[b + 5]
            nd = d + wt[b + 5]
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd << 18) | v)

        checksum += sum(dist)
        md = max(dist)
        if md > max_dist:
            max_dist = md

    print(f"RESULT={checksum} {max_dist}")


if __name__ == "__main__":
    main()
