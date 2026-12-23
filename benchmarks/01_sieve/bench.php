<?php
declare(strict_types=1);

function run_sieve(int $limit): array {
    $max_k = ($limit - 1) >> 1;
    $nwords = ($max_k >> 6) + 1;
    $bits = array_fill(0, $nwords, 0);

    for ($k = 1; ; $k++) {
        $p = ($k << 1) + 1;
        if ($p * $p > $limit) {
            break;
        }
        if ((($bits[$k >> 6] >> ($k & 63)) & 1) === 0) {
            $j = ($p * $p - 1) >> 1;
            while ($j <= $max_k) {
                $bits[$j >> 6] |= 1 << ($j & 63);
                $j += $p;
            }
        }
    }

    $count = 1;
    $xsum = 2;
    for ($k = 1; $k <= $max_k; $k++) {
        if ((($bits[$k >> 6] >> ($k & 63)) & 1) === 0) {
            $count++;
            $xsum ^= ($k << 1) + 1;
        }
    }

    return [$count, $xsum];
}

[$count, $xsum] = run_sieve(100000000);
printf("RESULT=%d:%d\n", $count, $xsum);
