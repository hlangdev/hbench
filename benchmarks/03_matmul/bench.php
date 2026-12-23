<?php
declare(strict_types=1);

function run_matmul(int $n): void {
    $a = [];
    $b = [];
    $zero_row = array_fill(0, $n, 0.0);
    $c = [];

    for ($i = 0; $i < $n; $i++) {
        $arow = $zero_row;
        $brow = $zero_row;
        $i131 = $i * 131;
        $i37 = $i * 37;
        for ($j = 0; $j < $n; $j++) {
            $arow[$j] = ((float)(($i131 + $j * 17) & 1023) - 512.0) / 512.0;
            $brow[$j] = ((float)(($i37 + $j * 97) & 1023) - 512.0) / 512.0;
        }
        $a[$i] = $arow;
        $b[$i] = $brow;
        $c[$i] = $zero_row;
    }

    for ($i = 0; $i < $n; $i++) {
        $ci = $c[$i];
        $ai = $a[$i];
        for ($k = 0; $k < $n; $k++) {
            $aik = $ai[$k];
            $bk = $b[$k];
            for ($j = 0; $j < $n; $j++) {
                $ci[$j] += $aik * $bk[$j];
            }
        }
        $c[$i] = $ci;
    }

    $trace = 0.0;
    for ($i = 0; $i < $n; $i++) {
        $trace += $c[$i][$i];
    }
    $sample = 0.0;
    $nn = $n * $n;
    for ($idx = 0; $idx < $nn; $idx += 7) {
        $sample += $c[$idx >> 9][$idx & 511];
    }

    $tr = (int)($trace * 1000000.0 + ($trace < 0.0 ? -0.5 : 0.5));
    $sp = (int)($sample * 1000000.0 + ($sample < 0.0 ? -0.5 : 0.5));
    printf("RESULT=%d:%d\n", $tr, $sp);
}

run_matmul(512);
