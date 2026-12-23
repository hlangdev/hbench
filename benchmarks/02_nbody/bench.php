<?php
declare(strict_types=1);

function energy(
    array $px, array $py, array $pz,
    array $vx, array $vy, array $vz,
    array $m
): float {
    $e = 0.0;
    for ($i = 0; $i < 5; $i++) {
        $mi = $m[$i];
        $vxi = $vx[$i];
        $vyi = $vy[$i];
        $vzi = $vz[$i];
        $e += 0.5 * $mi * ($vxi * $vxi + $vyi * $vyi + $vzi * $vzi);
        $pxi = $px[$i];
        $pyi = $py[$i];
        $pzi = $pz[$i];
        for ($j = $i + 1; $j < 5; $j++) {
            $dx = $pxi - $px[$j];
            $dy = $pyi - $py[$j];
            $dz = $pzi - $pz[$j];
            $e -= ($mi * $m[$j]) / sqrt($dx * $dx + $dy * $dy + $dz * $dz);
        }
    }
    return $e;
}

function run_nbody(): void {
    $pi = 3.141592653589793;
    $solar = 4.0 * $pi * $pi;
    $days = 365.24;

    $px = [
        0.0,
        4.8414314424647209,
        8.34336671824457987,
        12.894369562139131,
        15.3796971148509165,
    ];
    $py = [
        0.0,
        -1.16032004402742839,
        4.12479856412430479,
        -15.1111514016986312,
        -25.9193146099879641,
    ];
    $pz = [
        0.0,
        -0.103622044471123109,
        -0.403523417114321381,
        -0.223307578892655734,
        0.179258772950371181,
    ];
    $vx = [
        0.0,
        0.00166007664274403694 * $days,
        -0.00276742510726862411 * $days,
        0.00296460137564761618 * $days,
        0.00268067772490389322 * $days,
    ];
    $vy = [
        0.0,
        0.00769901118419740425 * $days,
        0.00499852801234917238 * $days,
        0.0023784717395948095 * $days,
        0.00162824170038242295 * $days,
    ];
    $vz = [
        0.0,
        -0.0000690460016972063023 * $days,
        0.0000230417297573763929 * $days,
        -0.0000296589568540237556 * $days,
        -0.000095159225451971587 * $days,
    ];
    $m = [
        $solar,
        0.000954791938424326609 * $solar,
        0.000285885980666130812 * $solar,
        0.0000436624404335156298 * $solar,
        0.0000515138902046611451 * $solar,
    ];

    $mx = 0.0;
    $my = 0.0;
    $mz = 0.0;
    for ($i = 0; $i < 5; $i++) {
        $mx += $vx[$i] * $m[$i];
        $my += $vy[$i] * $m[$i];
        $mz += $vz[$i] * $m[$i];
    }
    $vx[0] = -$mx / $solar;
    $vy[0] = -$my / $solar;
    $vz[0] = -$mz / $solar;

    $dt = 0.01;
    for ($step = 0; $step < 20000000; $step++) {
        for ($i = 0; $i < 5; $i++) {
            $pxi = $px[$i];
            $pyi = $py[$i];
            $pzi = $pz[$i];
            $vxi = $vx[$i];
            $vyi = $vy[$i];
            $vzi = $vz[$i];
            $mi = $m[$i];
            for ($j = $i + 1; $j < 5; $j++) {
                $dx = $pxi - $px[$j];
                $dy = $pyi - $py[$j];
                $dz = $pzi - $pz[$j];
                $dist2 = $dx * $dx + $dy * $dy + $dz * $dz;
                $mag = $dt / ($dist2 * sqrt($dist2));
                $mj = $m[$j] * $mag;
                $mim = $mi * $mag;
                $vxi -= $dx * $mj;
                $vyi -= $dy * $mj;
                $vzi -= $dz * $mj;
                $vx[$j] += $dx * $mim;
                $vy[$j] += $dy * $mim;
                $vz[$j] += $dz * $mim;
            }
            $vx[$i] = $vxi;
            $vy[$i] = $vyi;
            $vz[$i] = $vzi;
        }
        for ($i = 0; $i < 5; $i++) {
            $px[$i] += $vx[$i] * $dt;
            $py[$i] += $vy[$i] * $dt;
            $pz[$i] += $vz[$i] * $dt;
        }
    }

    $e = energy($px, $py, $pz, $vx, $vy, $vz, $m);
    $scaled = (int)($e * 1000000000.0 + ($e < 0.0 ? -0.5 : 0.5));
    printf("RESULT=%d\n", $scaled);
}

run_nbody();
