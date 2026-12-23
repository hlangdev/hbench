<?php
declare(strict_types=1);

const NUM_NODES = 200000;
const DEG = 6;
const NUM_EDGES = NUM_NODES * DEG;
const INF_DIST = 0x3FFFFFFFFFFFFFFF;

function splitmix64(int &$state): int {
    $lo = ($state & 0xFFFFFFFF) + 0x7F4A7C15;
    $hi = (($state >> 32) & 0xFFFFFFFF) + 0x9E3779B9 + ($lo >> 32);
    $state = ($hi << 32) | ($lo & 0xFFFFFFFF);
    $z = $state;

    $z ^= ($z >> 30) & 0x3FFFFFFFF;
    $a0 = $z & 0x3FFFFF;
    $a1 = ($z >> 22) & 0x3FFFFF;
    $a2 = ($z >> 44) & 0xFFFFF;
    $p0 = $a0 * 0x24E5B9;
    $p1 = $a0 * 0x1DB473 + $a1 * 0x24E5B9 + ($p0 >> 22);
    $p2 = $a0 * 0xBF584 + $a1 * 0x1DB473 + $a2 * 0x24E5B9 + ($p1 >> 22);
    $z = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

    $z ^= ($z >> 27) & 0x1FFFFFFFFF;
    $a0 = $z & 0x3FFFFF;
    $a1 = ($z >> 22) & 0x3FFFFF;
    $a2 = ($z >> 44) & 0xFFFFF;
    $p0 = $a0 * 0x3111EB;
    $p1 = $a0 * 0x26EC4C + $a1 * 0x3111EB + ($p0 >> 22);
    $p2 = $a0 * 0x94D04 + $a1 * 0x26EC4C + $a2 * 0x3111EB + ($p1 >> 22);
    $z = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

    return $z ^ (($z >> 31) & 0x1FFFFFFFF);
}

function run_dijkstra(): void {
    $to = array_fill(0, NUM_EDGES, 0);
    $wt = array_fill(0, NUM_EDGES, 0);

    $mod997_hi = (PHP_INT_MAX % 997) + 1;
    $modnodes_hi = (PHP_INT_MAX % NUM_NODES) + 1;

    $rng = 0x123456789ABCDEF0;
    for ($u = 0; $u < NUM_NODES; $u++) {
        $base = $u * DEG;
        $to[$base] = ($u + 1 < NUM_NODES) ? ($u + 1) : 0;
        $r = splitmix64($rng);
        $mod997 = ($r >= 0) ? ($r % 997) : (((($r & PHP_INT_MAX) % 997) + $mod997_hi) % 997);
        $wt[$base] = $mod997 + 1;
        for ($k = 1; $k < DEG; $k++) {
            $r1 = splitmix64($rng);
            $r2 = splitmix64($rng);
            $to[$base + $k] = ($r1 >= 0) ? ($r1 % NUM_NODES) : (((($r1 & PHP_INT_MAX) % NUM_NODES) + $modnodes_hi) % NUM_NODES);
            $wt[$base + $k] = (($r2 >= 0) ? ($r2 % 997) : (((($r2 & PHP_INT_MAX) % 997) + $mod997_hi) % 997)) + 1;
        }
    }

    $h_dist = [];
    $h_node = [];
    $checksum = 0;
    $max_dist = 0;

    for ($src = 0; $src < 3; $src++) {
        $dist = array_fill(0, NUM_NODES, INF_DIST);
        $hlen = 0;
        $dist[$src] = 0;

        $h_dist[0] = 0;
        $h_node[0] = $src;
        $hlen = 1;

        while ($hlen > 0) {
            $cur_dist = $h_dist[0];
            $cur_node = $h_node[0];
            $hlen--;
            if ($hlen > 0) {
                $last_dist = $h_dist[$hlen];
                $last_node = $h_node[$hlen];
                $i = 0;
                for (;;) {
                    $l = ($i << 1) + 1;
                    if ($l >= $hlen) {
                        break;
                    }
                    $r = $l + 1;
                    $c = ($r < $hlen && $h_dist[$r] < $h_dist[$l]) ? $r : $l;
                    if ($last_dist <= $h_dist[$c]) {
                        break;
                    }
                    $h_dist[$i] = $h_dist[$c];
                    $h_node[$i] = $h_node[$c];
                    $i = $c;
                }
                $h_dist[$i] = $last_dist;
                $h_node[$i] = $last_node;
            }

            if ($cur_dist > $dist[$cur_node]) {
                continue;
            }

            $base = $cur_node * DEG;
            for ($k = 0; $k < DEG; $k++) {
                $v = $to[$base + $k];
                $nd = $cur_dist + $wt[$base + $k];
                if ($nd < $dist[$v]) {
                    $dist[$v] = $nd;
                    $i = $hlen++;
                    while ($i > 0) {
                        $p = ($i - 1) >> 1;
                        if ($h_dist[$p] <= $nd) {
                            break;
                        }
                        $h_dist[$i] = $h_dist[$p];
                        $h_node[$i] = $h_node[$p];
                        $i = $p;
                    }
                    $h_dist[$i] = $nd;
                    $h_node[$i] = $v;
                }
            }
        }

        for ($i = 0; $i < NUM_NODES; $i++) {
            $d = $dist[$i];
            $checksum += $d;
            if ($d > $max_dist) {
                $max_dist = $d;
            }
        }
    }

    printf("RESULT=%d %d\n", $checksum, $max_dist);
}

run_dijkstra();
