<?php
declare(strict_types=1);

const OP_CHAR = 0;
const OP_RANGE = 1;
const OP_ANY = 2;
const OP_SPLIT = 3;
const OP_JMP = 4;
const OP_MATCH = 5;

const NUM_STATES = 29;
const NUM_LINES = 400000;
const LINE_LEN = 64;

const PROG_OP = [
    OP_SPLIT, OP_ANY, OP_JMP,
    OP_SPLIT, OP_CHAR, OP_CHAR, OP_CHAR, OP_JMP, OP_CHAR, OP_CHAR, OP_CHAR, OP_CHAR,
    OP_RANGE, OP_SPLIT,
    OP_CHAR,
    OP_RANGE, OP_SPLIT,
    OP_SPLIT, OP_CHAR, OP_CHAR, OP_JMP, OP_CHAR, OP_CHAR,
    OP_SPLIT, OP_RANGE, OP_JMP, OP_RANGE, OP_SPLIT,
    OP_MATCH,
];

const PROG_C1 = [
    0, 0, 0,
    0, 101, 114, 114, 0, 119, 97, 114, 110,
    48, 0,
    58,
    97, 0,
    0, 100, 120, 0, 118, 107,
    0, 48, 0, 97, 0,
    0,
];

const PROG_C2 = [
    0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0,
    57, 0,
    0,
    122, 0,
    0, 0, 0, 0, 0, 0,
    0, 57, 0, 102, 0,
    0,
];

const PROG_X = [
    3, 0, 0,
    4, 0, 0, 0, 12, 0, 0, 0, 0,
    0, 12,
    0,
    0, 15,
    18, 0, 0, 23, 0, 0,
    24, 0, 27, 0, 23,
    0,
];

const PROG_Y = [
    1, 0, 0,
    8, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 14,
    0,
    0, 17,
    21, 0, 0, 0, 0, 0,
    26, 0, 0, 0, 28,
    0,
];

function add_state(
    array &$list,
    int &$len,
    array &$visited,
    array &$stack,
    int $gen,
    int $pc
): void {
    $stack[0] = $pc;
    $sp = 1;
    while ($sp > 0) {
        $s = $stack[--$sp];
        if ($visited[$s] === $gen) {
            continue;
        }
        $visited[$s] = $gen;
        $op = PROG_OP[$s];
        if ($op === OP_SPLIT) {
            $stack[$sp++] = PROG_Y[$s];
            $stack[$sp++] = PROG_X[$s];
        } elseif ($op === OP_JMP) {
            $stack[$sp++] = PROG_X[$s];
        } else {
            $list[$len++] = $s;
        }
    }
}

function nfa_match(
    array $line,
    int $len,
    array &$visited,
    array &$cur,
    array &$nxt,
    array &$stack,
    int &$gen_io
): bool {
    $cur_len = 0;
    $gen = ++$gen_io;
    add_state($cur, $cur_len, $visited, $stack, $gen, 0);

    for ($i = 0; $i < $len; $i++) {
        $ch = $line[$i];
        $nxt_len = 0;
        $gen = ++$gen_io;
        for ($k = 0; $k < $cur_len; $k++) {
            $s = $cur[$k];
            $op = PROG_OP[$s];
            if ($op === OP_MATCH) {
                return true;
            } elseif ($op === OP_CHAR) {
                if ($ch === PROG_C1[$s]) {
                    add_state($nxt, $nxt_len, $visited, $stack, $gen, $s + 1);
                }
            } elseif ($op === OP_RANGE) {
                if ($ch >= PROG_C1[$s] && $ch <= PROG_C2[$s]) {
                    add_state($nxt, $nxt_len, $visited, $stack, $gen, $s + 1);
                }
            } elseif ($op === OP_ANY) {
                add_state($nxt, $nxt_len, $visited, $stack, $gen, $s + 1);
            }
        }
        $cur_len = $nxt_len;
        if ($cur_len === 0) {
            return false;
        }
        for ($k = 0; $k < $cur_len; $k++) {
            $cur[$k] = $nxt[$k];
        }
    }

    for ($k = 0; $k < $cur_len; $k++) {
        if (PROG_OP[$cur[$k]] === OP_MATCH) {
            return true;
        }
    }
    return false;
}

function splitmix64(int &$state): int {
    $lo = ($state & 0xFFFFFFFF) + 0x7F4A7C15;
    $hi = (($state >> 32) & 0xFFFFFFFF) + 0x9E3779B9 + ($lo >> 32);
    $state = ($hi << 32) | ($lo & 0xFFFFFFFF);
    $z = $state;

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

    return $z ^ (($z >> 31) & 0x1FFFFFFFF);
}

function run_regex_nfa(): void {
    $line = array_fill(0, LINE_LEN, 0);
    $visited = array_fill(0, NUM_STATES, 0);
    $cur = array_fill(0, NUM_STATES, 0);
    $nxt = array_fill(0, NUM_STATES, 0);
    $stack = array_fill(0, 64, 0);
    $gen = 0;
    $rng = (0xCAFEBABE << 32) | 0x12345678;
    $matches = 0;
    $checksum = (0xCBF29CE4 << 32) | 0x84222325;

    $hex = [48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 97, 98, 99, 100, 101, 102];

    for ($idx = 0; $idx < NUM_LINES; $idx++) {
        $r0 = splitmix64($rng);
        $r1 = splitmix64($rng);

        $lo = ($r0 & 0xFFFFFFFF) + $idx;
        $hi = (($r0 >> 32) & 0xFFFFFFFF) + ($lo >> 32);
        $base = ($hi << 32) | ($lo & 0xFFFFFFFF);

        for ($i = 0; $i < LINE_LEN; $i++) {
            $inc = $i * 7;
            if ($base <= PHP_INT_MAX - $inc) {
                $v = $base + $inc;
            } else {
                $vlo = ($base & 0xFFFFFFFF) + $inc;
                $vhi = (($base >> 32) & 0xFFFFFFFF) + ($vlo >> 32);
                $v = ($vhi << 32) | ($vlo & 0xFFFFFFFF);
            }
            $mod26 = ($v >= 0) ? ($v % 26) : (((($v & PHP_INT_MAX) % 26) + 8) % 26);
            $line[$i] = 97 + $mod26;
        }

        $pos = $r0 & 31;
        $kind = ($r0 >> 8) & 7;
        if ($kind < 5) {
            if (($kind & 1) === 0) {
                $line[$pos++] = 101;
                $line[$pos++] = 114;
                $line[$pos++] = 114;
            } else {
                $line[$pos++] = 119;
                $line[$pos++] = 97;
                $line[$pos++] = 114;
                $line[$pos++] = 110;
            }
            $d0 = ($r1 >= 0) ? ($r1 % 10) : (((($r1 & PHP_INT_MAX) % 10) + 8) % 10);
            $d1 = (($r1 >> 4) & 0x0FFFFFFFFFFFFFFF) % 10;
            $line[$pos++] = 48 + $d0;
            $line[$pos++] = 48 + $d1;
            $line[$pos++] = ($kind === 4) ? 95 : 58;
            $line[$pos++] = 115;
            $line[$pos++] = 104;
            $line[$pos++] = 100;
            $tag = $r1 & 3;
            if ($tag === 0) {
                $line[$pos++] = 100;
                $line[$pos++] = 120;
            } elseif ($tag === 1) {
                $line[$pos++] = 118;
                $line[$pos++] = 107;
            } else {
                $line[$pos++] = 103;
                $line[$pos++] = 108;
            }
            $line[$pos++] = $hex[($r1 >> 8) & 15];
            $line[$pos++] = $hex[($r1 >> 12) & 15];
        }

        if (nfa_match($line, LINE_LEN, $visited, $cur, $nxt, $stack, $gen)) {
            $matches++;
            $checksum ^= $idx;
            $lo = ($checksum & 0xFFFFFFFF) * 435;
            $hi = (($checksum >> 32) & 0xFFFFFFFF) * 435 + ($lo >> 32) + (($checksum & 0xFFFFFF) << 8);
            $checksum = ($hi << 32) | ($lo & 0xFFFFFFFF);
        }
    }

    printf("RESULT=%d:%u\n", $matches, $checksum);
}

run_regex_nfa();
