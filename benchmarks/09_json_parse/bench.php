<?php
declare(strict_types=1);

final class JsonParser {
    public string $buf;
    public int $len;
    public int $pos = 0;
    public int $obj_count = 0;
    public int $str_bytes = 0;
    public int $int_sum = 0;
    public int $dec_sum = 0;
    public int $true_count = 0;

    public function __construct(string $buf) {
        $this->buf = $buf;
        $this->len = strlen($buf);
    }

    public function skipWs(): void {
        $buf = $this->buf;
        $len = $this->len;
        $pos = $this->pos;
        while ($pos < $len) {
            $c = $buf[$pos];
            if ($c === ' ' || $c === "\n" || $c === "\r" || $c === "\t") {
                $pos++;
            } else {
                break;
            }
        }
        $this->pos = $pos;
    }

    public function parseString(): void {
        $buf = $this->buf;
        $len = $this->len;
        $pos = $this->pos + 1;
        $bytes = 0;
        while ($pos < $len) {
            $c = $buf[$pos++];
            if ($c === '"') {
                break;
            }
            if ($c === '\\' && $pos < $len) {
                $pos++;
                $bytes++;
            } else {
                $bytes++;
            }
        }
        $this->pos = $pos;
        $this->str_bytes += $bytes;
    }

    public function parseObject(): void {
        $this->obj_count++;
        $this->pos++;
        $this->skipWs();
        $buf = $this->buf;
        $len = $this->len;
        if ($this->pos < $len && $buf[$this->pos] === '}') {
            $this->pos++;
            return;
        }
        while ($this->pos < $len) {
            $this->skipWs();
            $this->parseString();
            $this->skipWs();
            if ($this->pos < $len && $buf[$this->pos] === ':') {
                $this->pos++;
            }
            $this->parseValue();
            $this->skipWs();
            if ($this->pos < $len && $buf[$this->pos] === ',') {
                $this->pos++;
            } elseif ($this->pos < $len && $buf[$this->pos] === '}') {
                $this->pos++;
                return;
            } else {
                return;
            }
        }
    }

    public function parseArray(): void {
        $this->pos++;
        $this->skipWs();
        $buf = $this->buf;
        $len = $this->len;
        if ($this->pos < $len && $buf[$this->pos] === ']') {
            $this->pos++;
            return;
        }
        while ($this->pos < $len) {
            $this->parseValue();
            $this->skipWs();
            if ($this->pos < $len && $buf[$this->pos] === ',') {
                $this->pos++;
            } elseif ($this->pos < $len && $buf[$this->pos] === ']') {
                $this->pos++;
                return;
            } else {
                return;
            }
        }
    }

    public function parseNumber(): void {
        $buf = $this->buf;
        $len = $this->len;
        $pos = $this->pos;
        $sign = 1;
        if ($pos < $len && $buf[$pos] === '-') {
            $sign = -1;
            $pos++;
        }
        $iv = 0;
        while ($pos < $len) {
            $b = ord($buf[$pos]);
            if ($b >= 48 && $b <= 57) {
                $iv = $iv * 10 + ($b - 48);
                $pos++;
            } else {
                break;
            }
        }
        if ($pos < $len && $buf[$pos] === '.') {
            $pos++;
            $frac = 0;
            $digits = 0;
            while ($pos < $len) {
                $b = ord($buf[$pos]);
                if ($b >= 48 && $b <= 57) {
                    if ($digits < 2) {
                        $frac = $frac * 10 + ($b - 48);
                        $digits++;
                    }
                    $pos++;
                } else {
                    break;
                }
            }
            while ($digits < 2) {
                $frac *= 10;
                $digits++;
            }
            $this->dec_sum += $sign * ($iv * 100 + $frac);
        } else {
            $this->int_sum += $sign * $iv;
        }
        $this->pos = $pos;
    }

    public function parseValue(): void {
        $this->skipWs();
        if ($this->pos >= $this->len) {
            return;
        }
        $c = $this->buf[$this->pos];
        if ($c === '{') {
            $this->parseObject();
        } elseif ($c === '[') {
            $this->parseArray();
        } elseif ($c === '"') {
            $this->parseString();
        } elseif ($c === 't') {
            $this->true_count++;
            $this->pos += 4;
        } elseif ($c === 'f') {
            $this->pos += 5;
        } elseif ($c === 'n') {
            $this->pos += 4;
        } else {
            $this->parseNumber();
        }
    }
}

function run_json_parse(): void {
    $count = 100000;
    $parts = ['['];
    for ($i = 0; $i < $count; $i++) {
        $sep = ($i > 0) ? ',' : '';
        $active = ($i % 3 !== 0) ? 'true' : 'false';
        $score_int = ($i * 17) % 1000;
        $frac = ($i * 31) % 100;
        $frac_str = ($frac < 10) ? ('0' . $frac) : (string)$frac;
        $t1 = (($i & 1) === 0) ? 'alpha' : 'gamma';
        $t2 = (($i & 2) === 0) ? 'beta' : 'delta';
        $mx = ($i * 13) % 500;
        $my = -(($i * 7) % 500);
        $parts[] = $sep . '{"id":' . $i
            . ',"active":' . $active
            . ',"score":' . $score_int . '.' . $frac_str
            . ',"tags":["' . $t1 . '","' . $t2 . '"]'
            . ',"meta":{"x":' . $mx . ',"y":' . $my . '}}';
    }
    $parts[] = ']';
    $buf = implode('', $parts);
    $parts = null;

    $p = new JsonParser($buf);
    $p->parseValue();

    printf(
        "RESULT=%d:%d:%d:%d:%d\n",
        $p->obj_count,
        $p->str_bytes,
        $p->int_sum,
        $p->dec_sum,
        $p->true_count
    );
}

run_json_parse();
