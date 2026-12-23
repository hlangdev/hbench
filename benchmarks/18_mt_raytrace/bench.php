<?php
declare(strict_types=1);

function run_mt_raytrace(): void {
    $width = 1024;
    $height = 1024;
    $aa = 4;
    $threads = 16;

    $worker = static function (int $tid, int $w, int $h, int $aa, int $threads): array {
        $sx = [0.0, -2.1, 2.0, -0.8, 1.1, -1.2];
        $sy = [0.0, -0.2, 0.1, 1.2, -0.4, -0.55];
        $sz = [-4.5, -5.2, -5.0, -6.2, -3.2, -3.4];
        $sr2 = [1.0, 0.64, 0.81, 0.49, 0.2025, 0.1225];
        $sinvr = [1.0, 1.0 / 0.8, 1.0 / 0.9, 1.0 / 0.7, 1.0 / 0.45, 1.0 / 0.35];
        $scr = [0.90, 0.20, 0.20, 0.95, 0.85, 0.25];
        $scg = [0.25, 0.85, 0.45, 0.85, 0.30, 0.90];
        $scb = [0.20, 0.30, 0.95, 0.20, 0.90, 0.90];
        $srefl = [0.35, 0.25, 0.45, 0.30, 0.50, 0.40];

        $inv_aa = 1.0 / (float)($aa * $aa);
        $inv_aa_1 = 1.0 / (float)$aa;
        $inv_w = 2.0 / (float)$w;
        $inv_h = 2.0 / (float)$h;

        $rows_r = [];
        $rows_g = [];
        $rows_b = [];

        for ($y = $tid; $y < $h; $y += $threads) {
            $rr = 0.0;
            $rg = 0.0;
            $rb = 0.0;
            for ($x = 0; $x < $w; $x++) {
                $pr = 0.0;
                $pg = 0.0;
                $pb = 0.0;
                for ($sub_y = 0; $sub_y < $aa; $sub_y++) {
                    $v = 1.0 - ((float)$y + ((float)$sub_y + 0.5) * $inv_aa_1) * $inv_h;
                    for ($sub_x = 0; $sub_x < $aa; $sub_x++) {
                        $u = ((float)$x + ((float)$sub_x + 0.5) * $inv_aa_1) * $inv_w - 1.0;
                        $inv = 1.0 / sqrt($u * $u + $v * $v + 2.56);
                        $rdx = $u * $inv;
                        $rdy = $v * $inv;
                        $rdz = -1.6 * $inv;

                        $rox = 0.0;
                        $roy = 0.35;
                        $roz = 1.2;

                        $acc_r = 0.0;
                        $acc_g = 0.0;
                        $acc_b = 0.0;
                        $weight = 1.0;

                        for ($bounce = 0; $bounce < 4; $bounce++) {
                            $best_t = 1e30;
                            $hit = false;
                            $nx = 0.0;
                            $ny = 0.0;
                            $nz = 0.0;
                            $col_r = 0.0;
                            $col_g = 0.0;
                            $col_b = 0.0;
                            $refl = 0.0;

                            for ($i = 0; $i < 6; $i++) {
                                $ocx = $rox - $sx[$i];
                                $ocy = $roy - $sy[$i];
                                $ocz = $roz - $sz[$i];
                                $b = $ocx * $rdx + $ocy * $rdy + $ocz * $rdz;
                                $c = $ocx * $ocx + $ocy * $ocy + $ocz * $ocz - $sr2[$i];
                                $disc = $b * $b - $c;
                                if ($disc > 0.0) {
                                    $s = sqrt($disc);
                                    $t = -$b - $s;
                                    if ($t < 1e-4) {
                                        $t = -$b + $s;
                                    }
                                    if ($t > 1e-4 && $t < $best_t) {
                                        $best_t = $t;
                                        $ir = $sinvr[$i];
                                        $nx = ($rox + $rdx * $t - $sx[$i]) * $ir;
                                        $ny = ($roy + $rdy * $t - $sy[$i]) * $ir;
                                        $nz = ($roz + $rdz * $t - $sz[$i]) * $ir;
                                        $col_r = $scr[$i];
                                        $col_g = $scg[$i];
                                        $col_b = $scb[$i];
                                        $refl = $srefl[$i];
                                        $hit = true;
                                    }
                                }
                            }

                            if ($rdy < -1e-6 || $rdy > 1e-6) {
                                $t = (-1.0 - $roy) / $rdy;
                                if ($t > 1e-4 && $t < $best_t) {
                                    $best_t = $t;
                                    $px = $rox + $rdx * $t;
                                    $pz = $roz + $rdz * $t;
                                    $chk = ((int)floor($px * 1.5) + (int)floor($pz * 1.5)) & 1;
                                    $nx = 0.0;
                                    $ny = 1.0;
                                    $nz = 0.0;
                                    if ($chk !== 0) {
                                        $col_r = 0.85;
                                        $col_g = 0.85;
                                        $col_b = 0.85;
                                    } else {
                                        $col_r = 0.20;
                                        $col_g = 0.22;
                                        $col_b = 0.26;
                                    }
                                    $refl = 0.20;
                                    $hit = true;
                                }
                            }

                            if (!$hit) {
                                $sky = 0.5 * ($rdy + 1.0);
                                $acc_r += (0.15 + 0.35 * $sky) * $weight;
                                $acc_g += (0.25 + 0.45 * $sky) * $weight;
                                $acc_b += (0.45 + 0.50 * $sky) * $weight;
                                break;
                            }

                            $px = $rox + $rdx * $best_t;
                            $py = $roy + $rdy * $best_t;
                            $pz = $roz + $rdz * $best_t;

                            $tlx = 4.0 - $px;
                            $tly = 6.0 - $py;
                            $tlz = -1.0 - $pz;
                            $ldist = sqrt($tlx * $tlx + $tly * $tly + $tlz * $tlz);
                            $inv_ld = 1.0 / $ldist;
                            $ldx = $tlx * $inv_ld;
                            $ldy = $tly * $inv_ld;
                            $ldz = $tlz * $inv_ld;

                            $spx = $px + $nx * 1e-4;
                            $spy = $py + $ny * 1e-4;
                            $spz = $pz + $nz * 1e-4;
                            $shadowed = false;
                            for ($i = 0; $i < 6; $i++) {
                                $ocx = $spx - $sx[$i];
                                $ocy = $spy - $sy[$i];
                                $ocz = $spz - $sz[$i];
                                $b = $ocx * $ldx + $ocy * $ldy + $ocz * $ldz;
                                $c = $ocx * $ocx + $ocy * $ocy + $ocz * $ocz - $sr2[$i];
                                $disc = $b * $b - $c;
                                if ($disc > 0.0) {
                                    $t = -$b - sqrt($disc);
                                    if ($t > 1e-4 && $t < $ldist) {
                                        $shadowed = true;
                                        break;
                                    }
                                }
                            }

                            $diff = 0.0;
                            $spec = 0.0;
                            if (!$shadowed) {
                                $ndl = $nx * $ldx + $ny * $ldy + $nz * $ldz;
                                if ($ndl > 0.0) {
                                    $diff = $ndl;
                                    $hx = $ldx - $rdx;
                                    $hy = $ldy - $rdy;
                                    $hz = $ldz - $rdz;
                                    $hinv = 1.0 / sqrt($hx * $hx + $hy * $hy + $hz * $hz);
                                    $ndh = ($nx * $hx + $ny * $hy + $nz * $hz) * $hinv;
                                    if ($ndh > 0.0) {
                                        $p2 = $ndh * $ndh;
                                        $p4 = $p2 * $p2;
                                        $p8 = $p4 * $p4;
                                        $p16 = $p8 * $p8;
                                        $spec = $p16 * $p16 * 0.6;
                                    }
                                }
                            }

                            $shade = 0.14 + 0.86 * $diff;
                            $wlocal = $weight * (1.0 - $refl);
                            $acc_r += ($col_r * $shade + $spec) * $wlocal;
                            $acc_g += ($col_g * $shade + $spec) * $wlocal;
                            $acc_b += ($col_b * $shade + $spec) * $wlocal;

                            $weight *= $refl;
                            if ($weight < 0.01) {
                                break;
                            }

                            $rdn2 = 2.0 * ($rdx * $nx + $rdy * $ny + $rdz * $nz);
                            $rx = $rdx - $nx * $rdn2;
                            $ry = $rdy - $ny * $rdn2;
                            $rz = $rdz - $nz * $rdn2;
                            $rinv = 1.0 / sqrt($rx * $rx + $ry * $ry + $rz * $rz);
                            $rdx = $rx * $rinv;
                            $rdy = $ry * $rinv;
                            $rdz = $rz * $rinv;
                            $rox = $spx;
                            $roy = $spy;
                            $roz = $spz;
                        }

                        $pr += $acc_r > 1.0 ? 1.0 : ($acc_r < 0.0 ? 0.0 : $acc_r);
                        $pg += $acc_g > 1.0 ? 1.0 : ($acc_g < 0.0 ? 0.0 : $acc_g);
                        $pb += $acc_b > 1.0 ? 1.0 : ($acc_b < 0.0 ? 0.0 : $acc_b);
                    }
                }
                $rr += $pr * $inv_aa;
                $rg += $pg * $inv_aa;
                $rb += $pb * $inv_aa;
            }
            $rows_r[$y] = $rr;
            $rows_g[$y] = $rg;
            $rows_b[$y] = $rb;
        }

        return [$rows_r, $rows_g, $rows_b];
    };

    $rr = array_fill(0, $height, 0.0);
    $rg = array_fill(0, $height, 0.0);
    $rb = array_fill(0, $height, 0.0);

    if (class_exists(\parallel\Runtime::class)) {
        $runtimes = [];
        $futures = [];
        for ($t = 0; $t < $threads; $t++) {
            $rt = new \parallel\Runtime();
            $runtimes[] = $rt;
            $futures[] = $rt->run($worker, [$t, $width, $height, $aa, $threads]);
        }
        for ($t = 0; $t < $threads; $t++) {
            [$wr, $wg, $wb] = $futures[$t]->value();
            foreach ($wr as $y => $val) {
                $rr[$y] = $val;
                $rg[$y] = $wg[$y];
                $rb[$y] = $wb[$y];
            }
        }
        foreach ($runtimes as $rt) {
            $rt->close();
        }
    } else {
        for ($t = 0; $t < $threads; $t++) {
            [$wr, $wg, $wb] = $worker($t, $width, $height, $aa, $threads);
            foreach ($wr as $y => $val) {
                $rr[$y] = $val;
                $rg[$y] = $wg[$y];
                $rb[$y] = $wb[$y];
            }
        }
    }

    $sum_r = 0.0;
    $sum_g = 0.0;
    $sum_b = 0.0;
    for ($y = 0; $y < $height; $y++) {
        $sum_r += $rr[$y];
        $sum_g += $rg[$y];
        $sum_b += $rb[$y];
    }

    $qr = (int)($sum_r * 100.0 + 0.5);
    $qg = (int)($sum_g * 100.0 + 0.5);
    $qb = (int)($sum_b * 100.0 + 0.5);
    printf("RESULT=%d:%d:%d\n", $qr, $qg, $qb);
}

run_mt_raytrace();
