<?php
declare(strict_types=1);

function run_mt_matmul(): void {
    $n = 1024;
    $threads = 16;
    $rows_per = intdiv($n, $threads);
    $zero_row = array_fill(0, $n, 0.0);

    $a = [];
    $b = [];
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
    }

    $worker = static function (int $r0, int $r1, array $a_slice, array $b, int $n): array {
        $zero = array_fill(0, $n, 0.0);
        $c_slice = [];
        $count = $r1 - $r0;
        for ($li = 0; $li < $count; $li++) {
            $ci = $zero;
            $ai = $a_slice[$li];
            for ($k = 0; $k < $n; $k++) {
                $aik = $ai[$k];
                $bk = $b[$k];
                for ($j = 0; $j < $n; $j++) {
                    $ci[$j] += $aik * $bk[$j];
                }
            }
            $c_slice[$li] = $ci;
        }
        return $c_slice;
    };

    $c = [];
    if (class_exists(\parallel\Runtime::class)) {
        $runtimes = [];
        $futures = [];
        for ($t = 0; $t < $threads; $t++) {
            $r0 = $t * $rows_per;
            $r1 = $r0 + $rows_per;
            $rt = new \parallel\Runtime();
            $runtimes[] = $rt;
            $futures[] = $rt->run($worker, [$r0, $r1, array_slice($a, $r0, $rows_per), $b, $n]);
        }
        for ($t = 0; $t < $threads; $t++) {
            $slice = $futures[$t]->value();
            $r0 = $t * $rows_per;
            for ($li = 0; $li < $rows_per; $li++) {
                $c[$r0 + $li] = $slice[$li];
            }
        }
        foreach ($runtimes as $rt) {
            $rt->close();
        }
    } else {
        for ($t = 0; $t < $threads; $t++) {
            $r0 = $t * $rows_per;
            $r1 = $r0 + $rows_per;
            $slice = $worker($r0, $r1, array_slice($a, $r0, $rows_per), $b, $n);
            for ($li = 0; $li < $rows_per; $li++) {
                $c[$r0 + $li] = $slice[$li];
            }
        }
    }

    $trace = 0.0;
    for ($i = 0; $i < $n; $i++) {
        $trace += $c[$i][$i];
    }
    $sample = 0.0;
    $nn = $n * $n;
    for ($idx = 0; $idx < $nn; $idx += 7) {
        $sample += $c[$idx >> 10][$idx & 1023];
    }

    $tr = (int)($trace * 1000000.0 + ($trace < 0.0 ? -0.5 : 0.5));
    $sp = (int)($sample * 1000000.0 + ($sample < 0.0 ? -0.5 : 0.5));
    printf("RESULT=%d:%d\n", $tr, $sp);
}

run_mt_matmul();
