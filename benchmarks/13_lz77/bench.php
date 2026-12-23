<?php
declare(strict_types=1);

const CORPUS_LEN = 16 * 1024 * 1024;
const HASH_SIZE = 65536;
const MAX_DIST = 32767;
const MAX_MATCH = 131;

function lz77_compress(string $src, int $n): string {
    $ht = array_fill(0, HASH_SIZE, -1);
    $out = [];
    $ip = 0;
    $lit_start = 0;
    $limit = $n - 4;

    while ($ip <= $limit) {
        $v_lo = ord($src[$ip]) | (ord($src[$ip + 1]) << 8);
        $v_hi = ord($src[$ip + 2]) | (ord($src[$ip + 3]) << 8);
        $h = ((($v_lo * 2654435761) >> 16) + $v_hi * 0x79B1) & 0xFFFF;
        $cand = $ht[$h];
        $ht[$h] = $ip;

        $best_len = 0;
        $best_dist = 0;
        if ($cand !== -1 && $ip > $cand && ($ip - $cand) <= MAX_DIST) {
            $dist = $ip - $cand;
            $max_l = $n - $ip;
            if ($max_l > MAX_MATCH) {
                $max_l = MAX_MATCH;
            }
            $mlen = 0;
            while ($mlen < $max_l && $src[$cand + $mlen] === $src[$ip + $mlen]) {
                $mlen++;
            }
            if ($mlen >= 4) {
                $best_len = $mlen;
                $best_dist = $dist;
            }
        }

        if ($best_len >= 4) {
            while ($lit_start < $ip) {
                $chunk = $ip - $lit_start;
                if ($chunk > 128) {
                    $chunk = 128;
                }
                $out[] = chr($chunk - 1) . substr($src, $lit_start, $chunk);
                $lit_start += $chunk;
            }
            $out[] = chr(128 + ($best_len - 4))
                . chr($best_dist & 0xFF)
                . chr(($best_dist >> 8) & 0xFF);

            $next_ip = $ip + $best_len;
            $cur = $ip + 1;
            $cur_limit = ($next_ip - 1 < $limit) ? ($next_ip - 1) : $limit;
            while ($cur <= $cur_limit) {
                $v_lo = ord($src[$cur]) | (ord($src[$cur + 1]) << 8);
                $v_hi = ord($src[$cur + 2]) | (ord($src[$cur + 3]) << 8);
                $ht[((($v_lo * 2654435761) >> 16) + $v_hi * 0x79B1) & 0xFFFF] = $cur;
                $cur++;
            }
            $ip = $next_ip;
            $lit_start = $ip;
        } else {
            $ip++;
        }
    }

    while ($lit_start < $n) {
        $chunk = $n - $lit_start;
        if ($chunk > 128) {
            $chunk = 128;
        }
        $out[] = chr($chunk - 1) . substr($src, $lit_start, $chunk);
        $lit_start += $chunk;
    }

    return implode('', $out);
}

function lz77_decompress(string $src, int $comp_len): string {
    $dst = '';
    $ip = 0;
    $op = 0;

    while ($ip < $comp_len) {
        $tag = ord($src[$ip++]);
        if ($tag < 128) {
            $len = $tag + 1;
            $dst .= substr($src, $ip, $len);
            $ip += $len;
            $op += $len;
        } else {
            $len = ($tag - 128) + 4;
            $dist = ord($src[$ip]) | (ord($src[$ip + 1]) << 8);
            $ip += 2;
            $match_pos = $op - $dist;
            if ($dist >= $len) {
                $dst .= substr($dst, $match_pos, $len);
            } else {
                $rem = $len;
                $cur_pos = $match_pos;
                while ($rem > 0) {
                    $take = ($rem < $dist) ? $rem : $dist;
                    $dst .= substr($dst, $cur_pos, $take);
                    $cur_pos += $take;
                    $rem -= $take;
                }
            }
            $op += $len;
        }
    }

    return $dst;
}

function run_lz77(): void {
    $phrase = "GET /api/v2/telemetry/frame?engine=bitters&shader=spirv16&pass=deferred HTTP/1.1\n";
    $plen = strlen($phrase);

    $rng = 0x123456789ABCDEF0;
    $pos = 0;
    $parts = [];

    while ($pos < CORPUS_LEN) {
        $lo = ($rng & 0xFFFFFFFF) + 0x7F4A7C15;
        $hi = (($rng >> 32) & 0xFFFFFFFF) + 0x9E3779B9 + ($lo >> 32);
        $rng = ($hi << 32) | ($lo & 0xFFFFFFFF);
        $z = $rng;

        $z ^= ($z >> 30) & 0x3FFFFFFFF;
        $a0 = $z & 0x3FFFFF;
        $a1 = ($z >> 22) & 0x3FFFFF;
        $a2 = ($z >> 44) & 0xFFFFF;
        $p0 = $a0 * 0x24E5B9;
        $p1 = $a0 * 0x1DB473 + $a1 * 0x24E5B9 + ($p0 >> 22);
        $p2 = $a0 * 0xBF584 + $a1 * 0x1DB473 + $a2 * 0x24E5B9 + ($p1 >> 22);
        $z = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

        $z ^= ($z >> 27) & 0x1FFFFFFFFF;
        $a0 = $z & 0x3FFFFF;
        $a1 = ($z >> 22) & 0x3FFFFF;
        $a2 = ($z >> 44) & 0xFFFFF;
        $p0 = $a0 * 0x3111EB;
        $p1 = $a0 * 0x26EC4C + $a1 * 0x3111EB + ($p0 >> 22);
        $p2 = $a0 * 0x94D04 + $a1 * 0x26EC4C + $a2 * 0x3111EB + ($p1 >> 22);
        $z = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

        $z ^= ($z >> 31) & 0x1FFFFFFFF;

        if (($z & 3) !== 0) {
            $take = CORPUS_LEN - $pos;
            if ($take > $plen) {
                $take = $plen;
            }
            $s = ($take === $plen) ? $phrase : substr($phrase, 0, $take);
            if ($take > 12) {
                $s[11] = chr(48 + (($z >> 4) & 7));
            }
            $parts[] = $s;
            $pos += $take;
        } else {
            $run = 8 + (($z >> 8) & 15);
            if ($run > CORPUS_LEN - $pos) {
                $run = CORPUS_LEN - $pos;
            }
            $chunk = str_repeat("\0", $run);
            for ($k = 0; $k < $run; $k++) {
                $chunk[$k] = chr((($z >> (($k & 7) << 3)) ^ ($pos + $k)) & 0xFF);
            }
            $parts[] = $chunk;
            $pos += $run;
        }
    }

    $src = implode('', $parts);
    $parts = null;

    $comp = lz77_compress($src, CORPUS_LEN);
    $comp_len = strlen($comp);
    $dec = lz77_decompress($comp, $comp_len);
    if (strlen($dec) !== CORPUS_LEN || $dec !== $src) {
        fwrite(STDERR, "LZ77 round-trip mismatch\n");
        exit(1);
    }

    $h = (0xCBF29CE4 << 32) | 0x84222325;
    for ($i = 0; $i < CORPUS_LEN; $i++) {
        $h ^= ord($dec[$i]);
        $lo = ($h & 0xFFFFFFFF) * 435;
        $hi = (($h >> 32) & 0xFFFFFFFF) * 435 + ($lo >> 32) + (($h & 0xFFFFFF) << 8);
        $h = ($hi << 32) | ($lo & 0xFFFFFFFF);
    }

    printf("RESULT=%d:%u\n", $comp_len, $h);
}

run_lz77();
