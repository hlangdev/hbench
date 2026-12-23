<?php
declare(strict_types=1);

function mix64(int $x): int {
    $lo = ($x & 0xFFFFFFFF) + 0x7F4A7C15;
    $hi = (($x >> 32) & 0xFFFFFFFF) + 0x9E3779B9 + ($lo >> 32);
    $x = ($hi << 32) | ($lo & 0xFFFFFFFF);

    $x ^= ($x >> 30) & 0x3FFFFFFFF;
    $a0 = $x & 0x3FFFFF;
    $a1 = ($x >> 22) & 0x3FFFFF;
    $a2 = ($x >> 44) & 0xFFFFF;
    $p0 = $a0 * 0x24E5B9;
    $p1 = $a0 * 0x1DB473 + $a1 * 0x24E5B9 + ($p0 >> 22);
    $p2 = $a0 * 0xBF584 + $a1 * 0x1DB473 + $a2 * 0x24E5B9 + ($p1 >> 22);
    $x = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

    $x ^= ($x >> 27) & 0x1FFFFFFFFF;
    $a0 = $x & 0x3FFFFF;
    $a1 = ($x >> 22) & 0x3FFFFF;
    $a2 = ($x >> 44) & 0xFFFFF;
    $p0 = $a0 * 0x3111EB;
    $p1 = $a0 * 0x26EC4C + $a1 * 0x3111EB + ($p0 >> 22);
    $p2 = $a0 * 0x94D04 + $a1 * 0x26EC4C + $a2 * 0x3111EB + ($p1 >> 22);
    $x = ($p2 << 44) | (($p1 & 0x3FFFFF) << 22) | ($p0 & 0x3FFFFF);

    return $x ^ (($x >> 31) & 0x1FFFFFFFF);
}

final class HashMap {
    /** @var list<int> */
    public array $keys;
    /** @var list<int> */
    public array $vals;
    /** @var list<int> */
    public array $states;
    public int $cap;
    public int $count;
    public int $used;

    public function __construct(int $cap) {
        $this->alloc($cap);
    }

    private function alloc(int $cap): void {
        $this->keys = array_fill(0, $cap, 0);
        $this->vals = array_fill(0, $cap, 0);
        $this->states = array_fill(0, $cap, 0);
        $this->cap = $cap;
        $this->count = 0;
        $this->used = 0;
    }

    private function rehash(int $new_cap): void {
        $ok = $this->keys;
        $ov = $this->vals;
        $os = $this->states;
        $ocap = $this->cap;
        $this->alloc($new_cap);
        for ($i = 0; $i < $ocap; $i++) {
            if ($os[$i] === 1) {
                $this->put($ok[$i], $ov[$i]);
            }
        }
    }

    public function put(int $key, int $val): void {
        if (($this->used + 1) * 10 >= $this->cap * 7) {
            $next_cap = ($this->count * 2 < $this->cap) ? $this->cap : ($this->cap * 2);
            $this->rehash($next_cap);
        }
        $mask = $this->cap - 1;
        $idx = mix64($key) & $mask;
        $first_tomb = -1;
        $states = &$this->states;
        $keys = &$this->keys;
        $vals = &$this->vals;

        for (;;) {
            $st = $states[$idx];
            if ($st === 0) {
                $target = ($first_tomb !== -1) ? $first_tomb : $idx;
                if ($first_tomb === -1) {
                    $this->used++;
                }
                $keys[$target] = $key;
                $vals[$target] = $val;
                $states[$target] = 1;
                $this->count++;
                return;
            }
            if ($st === 1 && $keys[$idx] === $key) {
                $vals[$idx] = $val;
                return;
            }
            if ($st === 2 && $first_tomb === -1) {
                $first_tomb = $idx;
            }
            $idx = ($idx + 1) & $mask;
        }
    }

    public function get(int $key, int &$out): bool {
        $mask = $this->cap - 1;
        $idx = mix64($key) & $mask;
        $states = &$this->states;
        $keys = &$this->keys;

        for (;;) {
            $st = $states[$idx];
            if ($st === 0) {
                return false;
            }
            if ($st === 1 && $keys[$idx] === $key) {
                $out = $this->vals[$idx];
                return true;
            }
            $idx = ($idx + 1) & $mask;
        }
    }

    public function del(int $key): bool {
        $mask = $this->cap - 1;
        $idx = mix64($key) & $mask;
        $states = &$this->states;
        $keys = &$this->keys;

        for (;;) {
            $st = $states[$idx];
            if ($st === 0) {
                return false;
            }
            if ($st === 1 && $keys[$idx] === $key) {
                $states[$idx] = 2;
                $this->count--;
                return true;
            }
            $idx = ($idx + 1) & $mask;
        }
    }
}

function run_hashmap(): void {
    $m = new HashMap(16);

    for ($i = 0; $i < 1500000; $i++) {
        $m->put(mix64($i + 1), $i * 3 + 7);
    }
    for ($i = 0; $i < 500000; $i++) {
        $m->del(mix64($i + 1));
    }
    for ($i = 1500000; $i < 2000000; $i++) {
        $m->put(mix64($i + 1), $i * 3 + 7);
    }

    $found = 0;
    $vsum = 0;
    $v = 0;
    for ($i = 0; $i < 2000000; $i++) {
        if ($m->get(mix64($i + 1), $v)) {
            $found++;
            $vsum += $v;
        }
    }

    printf("RESULT=%d:%d:%d\n", $m->count, $found, $vsum);
}

run_hashmap();
