<?php
declare(strict_types=1);

function insertion_sort(array &$a, int $lo, int $hi): void {
    for ($i = $lo + 1; $i <= $hi; $i++) {
        $key = $a[$i];
        $j = $i;
        while ($j > $lo && $a[$j - 1] > $key) {
            $a[$j] = $a[$j - 1];
            $j--;
        }
        $a[$j] = $key;
    }
}

function quicksort(array &$a, int $n): void {
    if ($n <= 1) {
        return;
    }
    $stack_lo = array_fill(0, 128, 0);
    $stack_hi = array_fill(0, 128, 0);
    $sp = 0;
    $stack_lo[$sp] = 0;
    $stack_hi[$sp] = $n - 1;
    $sp++;

    while ($sp > 0) {
        $sp--;
        $lo = $stack_lo[$sp];
        $hi = $stack_hi[$sp];

        while ($hi > $lo) {
            if ($hi - $lo <= 16) {
                insertion_sort($a, $lo, $hi);
                break;
            }
            $mid = $lo + (($hi - $lo) >> 1);
            if ($a[$mid] < $a[$lo]) {
                $t = $a[$lo]; $a[$lo] = $a[$mid]; $a[$mid] = $t;
            }
            if ($a[$hi] < $a[$lo]) {
                $t = $a[$lo]; $a[$lo] = $a[$hi]; $a[$hi] = $t;
            }
            if ($a[$hi] < $a[$mid]) {
                $t = $a[$mid]; $a[$mid] = $a[$hi]; $a[$hi] = $t;
            }
            $pivot = $a[$mid];

            $i = $lo;
            $j = $hi;
            for (;;) {
                while ($a[$i] < $pivot) {
                    $i++;
                }
                while ($a[$j] > $pivot) {
                    $j--;
                }
                if ($i >= $j) {
                    break;
                }
                $t = $a[$i];
                $a[$i] = $a[$j];
                $a[$j] = $t;
                $i++;
                $j--;
            }

            if ($j - $lo < $hi - ($j + 1)) {
                if ($j + 1 < $hi) {
                    $stack_lo[$sp] = $j + 1;
                    $stack_hi[$sp] = $hi;
                    $sp++;
                }
                $hi = $j;
            } else {
                if ($lo < $j) {
                    $stack_lo[$sp] = $lo;
                    $stack_hi[$sp] = $j;
                    $sp++;
                }
                $lo = $j + 1;
            }
        }
    }
}

function run_quicksort(): void {
    $n = 2000000;
    $a = array_fill(0, $n, 0);

    $s = 0x123456789ABCDEF0;
    $inc_lo = 0x7F4A7C15;
    $inc_hi = 0x9E3779B9;

    // 0xBF58476D1CE4E5B9 split into 22/22/20 bits
    $c1_0 = 0x24E5B9;
    $c1_1 = 0x1DB473;
    $c1_2 = 0xBF584;

    // 0x94D049BB133111EB split into 22/22/20 bits
    $c2_0 = 0x3111EB;
    $c2_1 = 0x26EC4C;
    $c2_2 = 0x94D04;

    $sign_flip = PHP_INT_MIN;

    for ($i = 0; $i < $n; $i++) {
        $lo = ($s & 0xFFFFFFFF) + $inc_lo;
        $hi = (($s >> 32) & 0xFFFFFFFF) + $inc_hi + ($lo >> 32);
        $s = ($hi << 32) | ($lo & 0xFFFFFFFF);

        $z = $s ^ (($s >> 30) & 0x3FFFFFFFF);
        $a0 = $z & 0x3FFFFF;
        $a1 = ($z >> 22) & 0x3FFFFF;
        $a2 = ($z >> 44) & 0xFFFFF;
        $p0 = $a0 * $c1_0;
        $p1 = $a0 * $c1_1 + $a1 * $c1_0 + ($p0 >> 22);
        $p2 = $a0 * $c1_2 + $a1 * $c1_1 + $a2 * $c1_0 + ($p1 >> 22);
        $z = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

        $z = $z ^ (($z >> 27) & 0x1FFFFFFFFF);
        $a0 = $z & 0x3FFFFF;
        $a1 = ($z >> 22) & 0x3FFFFF;
        $a2 = ($z >> 44) & 0xFFFFF;
        $p0 = $a0 * $c2_0;
        $p1 = $a0 * $c2_1 + $a1 * $c2_0 + ($p0 >> 22);
        $p2 = $a0 * $c2_2 + $a1 * $c2_1 + $a2 * $c2_0 + ($p1 >> 22);
        $z = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

        $z = $z ^ (($z >> 31) & 0x1FFFFFFFF);
        $a[$i] = $z ^ $sign_flip;
    }

    quicksort($a, $n);

    $ok = 1;
    for ($i = 1; $i < $n; $i++) {
        if ($a[$i - 1] > $a[$i]) {
            $ok = 0;
            break;
        }
    }

    printf(
        "RESULT=%d:%u:%u:%u\n",
        $ok,
        $a[0] ^ $sign_flip,
        $a[$n >> 1] ^ $sign_flip,
        $a[$n - 1] ^ $sign_flip
    );
}

run_quicksort();
