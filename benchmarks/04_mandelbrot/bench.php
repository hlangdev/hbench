<?php
declare(strict_types=1);

function run_mandelbrot(int $w, int $h, int $max_iter): void {
    $row_bytes = $w >> 3;
    $total = $row_bytes * $h;
    $img = array_fill(0, $total, 0);

    $inside = 0;
    $inv_w = 2.0 / (float)$w;
    $inv_h = 2.0 / (float)$h;

    for ($y = 0; $y < $h; $y++) {
        $ci = (float)$y * $inv_h - 1.0;
        $row_off = $y * $row_bytes;
        $byte_acc = 0;
        for ($x = 0; $x < $w; $x++) {
            $cr = (float)$x * $inv_w - 1.5;
            $zr = 0.0;
            $zi = 0.0;
            $iter = 0;
            while ($iter < $max_iter) {
                $zr2 = $zr * $zr;
                $zi2 = $zi * $zi;
                if ($zr2 + $zi2 > 4.0) {
                    break;
                }
                $zi = 2.0 * $zr * $zi + $ci;
                $zr = $zr2 - $zi2 + $cr;
                $iter++;
            }
            $byte_acc <<= 1;
            if ($iter === $max_iter) {
                $byte_acc |= 1;
                $inside++;
            }
            if (($x & 7) === 7) {
                $img[$row_off + ($x >> 3)] = $byte_acc;
                $byte_acc = 0;
            }
        }
    }

    $hash = (0xCBF29CE4 << 32) | 0x84222325;
    for ($i = 0; $i < $total; $i++) {
        $hash ^= $img[$i];
        $lo = ($hash & 0xFFFFFFFF) * 435;
        $hi = (($hash >> 32) & 0xFFFFFFFF) * 435 + ($lo >> 32) + (($hash & 0xFFFFFF) << 8);
        $hash = ($hi << 32) | ($lo & 0xFFFFFFFF);
    }

    printf("RESULT=%u:%u\n", $inside, $hash);
}

run_mandelbrot(2048, 2048, 256);
