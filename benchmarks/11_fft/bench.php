<?php
declare(strict_types=1);

const FFT_N = 262144;
const FFT_PASSES = 12;
const FFT_PI = 3.14159265358979323846;

function fft_inplace(array &$re, array &$im, int $n): void {
    $j = 0;
    for ($i = 1; $i < $n; $i++) {
        $bit = $n >> 1;
        while (($j & $bit) !== 0) {
            $j ^= $bit;
            $bit >>= 1;
        }
        $j ^= $bit;
        if ($i < $j) {
            $tr = $re[$i]; $re[$i] = $re[$j]; $re[$j] = $tr;
            $ti = $im[$i]; $im[$i] = $im[$j]; $im[$j] = $ti;
        }
    }

    for ($len = 2; $len <= $n; $len <<= 1) {
        $half = $len >> 1;
        $ang = -2.0 * FFT_PI / (float)$len;
        $wlen_r = cos($ang);
        $wlen_i = sin($ang);
        for ($i = 0; $i < $n; $i += $len) {
            $wr = 1.0;
            $wi = 0.0;
            for ($k = 0; $k < $half; $k++) {
                $u = $i + $k;
                $v = $u + $half;
                $rv = $re[$v];
                $iv = $im[$v];
                $vr = $rv * $wr - $iv * $wi;
                $vi = $rv * $wi + $iv * $wr;
                $ur = $re[$u];
                $ui = $im[$u];
                $re[$u] = $ur + $vr;
                $im[$u] = $ui + $vi;
                $re[$v] = $ur - $vr;
                $im[$v] = $ui - $vi;
                $nwr = $wr * $wlen_r - $wi * $wlen_i;
                $nwi = $wr * $wlen_i + $wi * $wlen_r;
                $wr = $nwr;
                $wi = $nwi;
            }
        }
    }
}

function run_fft(): void {
    $re = array_fill(0, FFT_N, 0.0);
    $im = array_fill(0, FFT_N, 0.0);

    $sum_r = 0.0;
    $sum_i = 0.0;
    for ($p = 0; $p < FFT_PASSES; $p++) {
        $p31 = $p * 31 + 19;
        $p97 = $p * 97 + 7;
        for ($i = 0; $i < FFT_N; $i++) {
            $v1 = ($i * 73 + $p31) & 1023;
            $v2 = ($i * 19 + $p97) & 1023;
            $re[$i] = ((float)$v1 - 512.0) / 512.0;
            $im[$i] = ((float)$v2 - 512.0) / 1024.0;
        }
        fft_inplace($re, $im, FFT_N);
        for ($i = 0; $i < FFT_N; $i += 17) {
            $sum_r += $re[$i];
            $sum_i += $im[$i];
        }
    }

    $qr = (int)($sum_r * 100.0 + ($sum_r < 0.0 ? -0.5 : 0.5));
    $qi = (int)($sum_i * 100.0 + ($sum_i < 0.0 ? -0.5 : 0.5));
    printf("RESULT=%d:%d\n", $qr, $qi);
}

run_fft();
