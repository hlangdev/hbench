<?php
declare(strict_types=1);

function make_tree_main(int $depth): \stdClass {
    $n = new \stdClass();
    if ($depth > 0) {
        $n->left = make_tree_main($depth - 1);
        $n->right = make_tree_main($depth - 1);
    } else {
        $n->left = null;
        $n->right = null;
    }
    return $n;
}

function check_tree_main(\stdClass $n): int {
    if ($n->left === null) {
        return 1;
    }
    return 1 + check_tree_main($n->left) + check_tree_main($n->right);
}

function run_mt_binary_trees(): void {
    $min_depth = 4;
    $max_depth = 16;
    $rounds = 2;
    $threads = 16;

    $stretch_depth = $max_depth + 1;
    $stretch = make_tree_main($stretch_depth);
    $stretch_check = check_tree_main($stretch);
    $stretch = null;

    $long_lived = make_tree_main($max_depth);

    $worker = static function (int $min_depth, int $max_depth, int $rounds, int $threads): int {
        $make_tree = null;
        $make_tree = static function (int $depth) use (&$make_tree): \stdClass {
            $n = new \stdClass();
            if ($depth > 0) {
                $n->left = $make_tree($depth - 1);
                $n->right = $make_tree($depth - 1);
            } else {
                $n->left = null;
                $n->right = null;
            }
            return $n;
        };

        $check_tree = null;
        $check_tree = static function (\stdClass $n) use (&$check_tree): int {
            if ($n->left === null) {
                return 1;
            }
            return 1 + $check_tree($n->left) + $check_tree($n->right);
        };

        $sum = 0;
        for ($r = 0; $r < $rounds; $r++) {
            for ($depth = $min_depth; $depth <= $max_depth; $depth += 2) {
                $iters = intdiv(1 << ($max_depth - $depth + $min_depth), $threads);
                for ($i = 0; $i < $iters; $i++) {
                    $t = $make_tree($depth);
                    $sum += $check_tree($t);
                    $t = null;
                }
            }
        }
        return $sum;
    };

    $total_check = 0;
    if (class_exists(\parallel\Runtime::class)) {
        $runtimes = [];
        $futures = [];
        for ($t = 0; $t < $threads; $t++) {
            $rt = new \parallel\Runtime();
            $runtimes[] = $rt;
            $futures[] = $rt->run($worker, [$min_depth, $max_depth, $rounds, $threads]);
        }
        for ($t = 0; $t < $threads; $t++) {
            $total_check += $futures[$t]->value();
        }
        foreach ($runtimes as $rt) {
            $rt->close();
        }
    } else {
        for ($t = 0; $t < $threads; $t++) {
            $total_check += $worker($min_depth, $max_depth, $rounds, $threads);
        }
    }

    $long_check = check_tree_main($long_lived);
    $long_lived = null;

    printf("RESULT=%d:%d:%d\n", $stretch_check, $total_check, $long_check);
}

run_mt_binary_trees();
