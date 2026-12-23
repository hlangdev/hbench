<?php
declare(strict_types=1);

function run_mt_mandelbrot(): void {
    $width = 4096;
    $height = 4096;
    $max_iter = 256;
    $threads = 16;

    $worker = static function (int $tid, int $w, int $h, int $max_iter, int $threads): array {
        $row_bytes = $w >> 3;
        $inv_w = 2.0 / (float)$w;
        $inv_h = 2.0 / (float)$h;
        $fnv_offset = (0xCBF29CE4 << 32) | 0x84222325;
        $row = array_fill(0, $row_bytes, 0);

        $inside = 0;
        $total_iters = 0;
        $xor_hash = 0;

        for ($y = $tid; $y < $h; $y += $threads) {
            $ci = (float)$y * $inv_h - 1.0;
            $byte_acc = 0;

            $yp1 = $y + 1;
            $mlo = $yp1 * 0x7F4A7C15;
            $mhi = $yp1 * 0x9E3779B9 + ($mlo >> 32);
            $rh = $fnv_offset ^ (($mhi << 32) | ($mlo & 0xFFFFFFFF));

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
                $total_iters += $iter;
                $byte_acc <<= 1;
                if ($iter === $max_iter) {
                    $byte_acc |= 1;
                    $inside++;
                }
                if (($x & 7) === 7) {
                    $row[$x >> 3] = $byte_acc;
                    $rh ^= $byte_acc;
                    $lo = ($rh & 0xFFFFFFFF) * 435;
                    $hi = (($rh >> 32) & 0xFFFFFFFF) * 435 + ($lo >> 32) + (($rh & 0xFFFFFF) << 8);
                    $rh = ($hi << 32) | ($lo & 0xFFFFFFFF);
                    $byte_acc = 0;
                }
            }
            $xor_hash ^= $rh;
        }

        return [$inside, $total_iters, $xor_hash];
    };

    $inside = 0;
    $iters = 0;
    $hash = 0;

    if (class_exists(\parallel\Runtime::class)) {
        $runtimes = [];
        $futures = [];
        for ($t = 0; $t < $threads; $t++) {
            $rt = new \parallel\Runtime();
            $runtimes[] = $rt;
            $futures[] = $rt->run($worker, [$t, $width, $height, $max_iter, $threads]);
        }
        for ($t = 0; $t < $threads; $t++) {
            [$w_in, $w_it, $w_h] = $futures[$t]->value();
            $inside += $w_in;
            $iters += $w_it;
            $hash ^= $w_h;
        }
        foreach ($runtimes as $rt) {
            $rt->close();
        }
    } else {
        for ($t = 0; $t < $threads; $t++) {
            [$w_in, $w_it, $w_h] = $worker($t, $width, $height, $max_iter, $threads);
            $inside += $w_in;
            $iters += $w_it;
            $hash ^= $w_h;
        }
    }

    printf("RESULT=%u:%u:%u\n", $inside, $iters, $hash);
}

run_mt_mandelbrot();
