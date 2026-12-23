<?php
declare(strict_types=1);

const B3_IV0 = 0x6A09E667;
const B3_IV1 = 0xBB67AE85;
const B3_IV2 = 0x3C6EF372;
const B3_IV3 = 0xA54FF53A;
const B3_IV4 = 0x510E527F;
const B3_IV5 = 0x9B05688C;
const B3_IV6 = 0x1F83D9AB;
const B3_IV7 = 0x5BE0CD19;

const FLAG_CHUNK_START = 1;
const FLAG_CHUNK_END = 2;
const FLAG_PARENT = 4;
const FLAG_ROOT = 8;

function blake3_compress_into(
    array &$cv,
    int $m0, int $m1, int $m2, int $m3,
    int $m4, int $m5, int $m6, int $m7,
    int $m8, int $m9, int $m10, int $m11,
    int $m12, int $m13, int $m14, int $m15,
    int $counter_lo,
    int $counter_hi,
    int $block_len,
    int $flags
): void {
    $s0 = $cv[0]; $s1 = $cv[1]; $s2 = $cv[2]; $s3 = $cv[3];
    $s4 = $cv[4]; $s5 = $cv[5]; $s6 = $cv[6]; $s7 = $cv[7];
    $s8 = B3_IV0; $s9 = B3_IV1; $s10 = B3_IV2; $s11 = B3_IV3;
    $s12 = $counter_lo;
    $s13 = $counter_hi;
    $s14 = $block_len;
    $s15 = $flags;

    for ($r = 0; $r < 7; $r++) {
        $s0 = ($s0 + $s4 + $m0) & 0xFFFFFFFF; $x = $s12 ^ $s0; $s12 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s8 = ($s8 + $s12) & 0xFFFFFFFF; $x = $s4 ^ $s8; $s4 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s0 = ($s0 + $s4 + $m1) & 0xFFFFFFFF; $x = $s12 ^ $s0; $s12 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s8 = ($s8 + $s12) & 0xFFFFFFFF; $x = $s4 ^ $s8; $s4 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        $s1 = ($s1 + $s5 + $m2) & 0xFFFFFFFF; $x = $s13 ^ $s1; $s13 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s9 = ($s9 + $s13) & 0xFFFFFFFF; $x = $s5 ^ $s9; $s5 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s1 = ($s1 + $s5 + $m3) & 0xFFFFFFFF; $x = $s13 ^ $s1; $s13 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s9 = ($s9 + $s13) & 0xFFFFFFFF; $x = $s5 ^ $s9; $s5 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        $s2 = ($s2 + $s6 + $m4) & 0xFFFFFFFF; $x = $s14 ^ $s2; $s14 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s10 = ($s10 + $s14) & 0xFFFFFFFF; $x = $s6 ^ $s10; $s6 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s2 = ($s2 + $s6 + $m5) & 0xFFFFFFFF; $x = $s14 ^ $s2; $s14 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s10 = ($s10 + $s14) & 0xFFFFFFFF; $x = $s6 ^ $s10; $s6 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        $s3 = ($s3 + $s7 + $m6) & 0xFFFFFFFF; $x = $s15 ^ $s3; $s15 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s11 = ($s11 + $s15) & 0xFFFFFFFF; $x = $s7 ^ $s11; $s7 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s3 = ($s3 + $s7 + $m7) & 0xFFFFFFFF; $x = $s15 ^ $s3; $s15 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s11 = ($s11 + $s15) & 0xFFFFFFFF; $x = $s7 ^ $s11; $s7 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        $s0 = ($s0 + $s5 + $m8) & 0xFFFFFFFF; $x = $s15 ^ $s0; $s15 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s10 = ($s10 + $s15) & 0xFFFFFFFF; $x = $s5 ^ $s10; $s5 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s0 = ($s0 + $s5 + $m9) & 0xFFFFFFFF; $x = $s15 ^ $s0; $s15 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s10 = ($s10 + $s15) & 0xFFFFFFFF; $x = $s5 ^ $s10; $s5 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        $s1 = ($s1 + $s6 + $m10) & 0xFFFFFFFF; $x = $s12 ^ $s1; $s12 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s11 = ($s11 + $s12) & 0xFFFFFFFF; $x = $s6 ^ $s11; $s6 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s1 = ($s1 + $s6 + $m11) & 0xFFFFFFFF; $x = $s12 ^ $s1; $s12 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s11 = ($s11 + $s12) & 0xFFFFFFFF; $x = $s6 ^ $s11; $s6 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        $s2 = ($s2 + $s7 + $m12) & 0xFFFFFFFF; $x = $s13 ^ $s2; $s13 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s8 = ($s8 + $s13) & 0xFFFFFFFF; $x = $s7 ^ $s8; $s7 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s2 = ($s2 + $s7 + $m13) & 0xFFFFFFFF; $x = $s13 ^ $s2; $s13 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s8 = ($s8 + $s13) & 0xFFFFFFFF; $x = $s7 ^ $s8; $s7 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        $s3 = ($s3 + $s4 + $m14) & 0xFFFFFFFF; $x = $s14 ^ $s3; $s14 = ($x >> 16) | (($x << 16) & 0xFFFFFFFF);
        $s9 = ($s9 + $s14) & 0xFFFFFFFF; $x = $s4 ^ $s9; $s4 = ($x >> 12) | (($x << 20) & 0xFFFFFFFF);
        $s3 = ($s3 + $s4 + $m15) & 0xFFFFFFFF; $x = $s14 ^ $s3; $s14 = ($x >> 8) | (($x << 24) & 0xFFFFFFFF);
        $s9 = ($s9 + $s14) & 0xFFFFFFFF; $x = $s4 ^ $s9; $s4 = ($x >> 7) | (($x << 25) & 0xFFFFFFFF);

        if ($r < 6) {
            $t0 = $m2;  $t1 = $m6;  $t2 = $m3;  $t3 = $m10;
            $t4 = $m7;  $t5 = $m0;  $t6 = $m4;  $t7 = $m13;
            $t8 = $m1;  $t9 = $m11; $t10 = $m12; $t11 = $m5;
            $t12 = $m9; $t13 = $m14; $t14 = $m15; $t15 = $m8;
            $m0 = $t0;  $m1 = $t1;  $m2 = $t2;  $m3 = $t3;
            $m4 = $t4;  $m5 = $t5;  $m6 = $t6;  $m7 = $t7;
            $m8 = $t8;  $m9 = $t9;  $m10 = $t10; $m11 = $t11;
            $m12 = $t12; $m13 = $t13; $m14 = $t14; $m15 = $t15;
        }
    }

    $cv[0] = $s0 ^ $s8;
    $cv[1] = $s1 ^ $s9;
    $cv[2] = $s2 ^ $s10;
    $cv[3] = $s3 ^ $s11;
    $cv[4] = $s4 ^ $s12;
    $cv[5] = $s5 ^ $s13;
    $cv[6] = $s6 ^ $s14;
    $cv[7] = $s7 ^ $s15;
}

function run_blake3(): void {
    $buf_len = 1048576;
    $buf = str_repeat("\0", $buf_len);
    for ($i = 0; $i < $buf_len; $i++) {
        $buf[$i] = chr((($i * 31 + 17) ^ ($i >> 7)) & 0xFF);
    }

    $cv_stack = [];
    $stack_len = 0;
    $chunk_counter = 0;
    $cv = [0, 0, 0, 0, 0, 0, 0, 0];

    for ($rep = 0; $rep < 128; $rep++) {
        for ($off = 0; $off < $buf_len; $off += 1024) {
            $cv[0] = B3_IV0; $cv[1] = B3_IV1; $cv[2] = B3_IV2; $cv[3] = B3_IV3;
            $cv[4] = B3_IV4; $cv[5] = B3_IV5; $cv[6] = B3_IV6; $cv[7] = B3_IV7;
            $clo = $chunk_counter & 0xFFFFFFFF;
            $chi = ($chunk_counter >> 32) & 0xFFFFFFFF;

            for ($b = 0; $b < 16; $b++) {
                $p = $off + ($b << 6);
                $m0  = ord($buf[$p])      | (ord($buf[$p + 1]) << 8)  | (ord($buf[$p + 2]) << 16)  | (ord($buf[$p + 3]) << 24);
                $m1  = ord($buf[$p + 4])  | (ord($buf[$p + 5]) << 8)  | (ord($buf[$p + 6]) << 16)  | (ord($buf[$p + 7]) << 24);
                $m2  = ord($buf[$p + 8])  | (ord($buf[$p + 9]) << 8)  | (ord($buf[$p + 10]) << 16) | (ord($buf[$p + 11]) << 24);
                $m3  = ord($buf[$p + 12]) | (ord($buf[$p + 13]) << 8) | (ord($buf[$p + 14]) << 16) | (ord($buf[$p + 15]) << 24);
                $m4  = ord($buf[$p + 16]) | (ord($buf[$p + 17]) << 8) | (ord($buf[$p + 18]) << 16) | (ord($buf[$p + 19]) << 24);
                $m5  = ord($buf[$p + 20]) | (ord($buf[$p + 21]) << 8) | (ord($buf[$p + 22]) << 16) | (ord($buf[$p + 23]) << 24);
                $m6  = ord($buf[$p + 24]) | (ord($buf[$p + 25]) << 8) | (ord($buf[$p + 26]) << 16) | (ord($buf[$p + 27]) << 24);
                $m7  = ord($buf[$p + 28]) | (ord($buf[$p + 29]) << 8) | (ord($buf[$p + 30]) << 16) | (ord($buf[$p + 31]) << 24);
                $m8  = ord($buf[$p + 32]) | (ord($buf[$p + 33]) << 8) | (ord($buf[$p + 34]) << 16) | (ord($buf[$p + 35]) << 24);
                $m9  = ord($buf[$p + 36]) | (ord($buf[$p + 37]) << 8) | (ord($buf[$p + 38]) << 16) | (ord($buf[$p + 39]) << 24);
                $m10 = ord($buf[$p + 40]) | (ord($buf[$p + 41]) << 8) | (ord($buf[$p + 42]) << 16) | (ord($buf[$p + 43]) << 24);
                $m11 = ord($buf[$p + 44]) | (ord($buf[$p + 45]) << 8) | (ord($buf[$p + 46]) << 16) | (ord($buf[$p + 47]) << 24);
                $m12 = ord($buf[$p + 48]) | (ord($buf[$p + 49]) << 8) | (ord($buf[$p + 50]) << 16) | (ord($buf[$p + 51]) << 24);
                $m13 = ord($buf[$p + 52]) | (ord($buf[$p + 53]) << 8) | (ord($buf[$p + 54]) << 16) | (ord($buf[$p + 55]) << 24);
                $m14 = ord($buf[$p + 56]) | (ord($buf[$p + 57]) << 8) | (ord($buf[$p + 58]) << 16) | (ord($buf[$p + 59]) << 24);
                $m15 = ord($buf[$p + 60]) | (ord($buf[$p + 61]) << 8) | (ord($buf[$p + 62]) << 16) | (ord($buf[$p + 63]) << 24);

                $fl = ($b === 0 ? FLAG_CHUNK_START : 0) | ($b === 15 ? FLAG_CHUNK_END : 0);
                blake3_compress_into(
                    $cv,
                    $m0, $m1, $m2, $m3, $m4, $m5, $m6, $m7,
                    $m8, $m9, $m10, $m11, $m12, $m13, $m14, $m15,
                    $clo, $chi, 64, $fl
                );
            }

            $chunk_counter++;
            $total_chunks = $chunk_counter;
            while (($total_chunks & 1) === 0) {
                $stack_len--;
                $left = $cv_stack[$stack_len];
                $fl = FLAG_PARENT;
                if ($total_chunks === 131072 && $stack_len === 0) {
                    $fl |= FLAG_ROOT;
                }
                $r0 = $cv[0]; $r1 = $cv[1]; $r2 = $cv[2]; $r3 = $cv[3];
                $r4 = $cv[4]; $r5 = $cv[5]; $r6 = $cv[6]; $r7 = $cv[7];
                $cv[0] = B3_IV0; $cv[1] = B3_IV1; $cv[2] = B3_IV2; $cv[3] = B3_IV3;
                $cv[4] = B3_IV4; $cv[5] = B3_IV5; $cv[6] = B3_IV6; $cv[7] = B3_IV7;
                blake3_compress_into(
                    $cv,
                    $left[0], $left[1], $left[2], $left[3],
                    $left[4], $left[5], $left[6], $left[7],
                    $r0, $r1, $r2, $r3, $r4, $r5, $r6, $r7,
                    0, 0, 64, $fl
                );
                $total_chunks >>= 1;
            }
            $cv_stack[$stack_len] = $cv;
            $stack_len++;
        }
    }

    $out = '';
    $root = $cv_stack[0];
    for ($i = 0; $i < 8; $i++) {
        $w = $root[$i];
        $out .= sprintf(
            '%02x%02x%02x%02x',
            $w & 0xFF,
            ($w >> 8) & 0xFF,
            ($w >> 16) & 0xFF,
            ($w >> 24) & 0xFF
        );
    }
    echo "RESULT={$out}\n";
}

run_blake3();
