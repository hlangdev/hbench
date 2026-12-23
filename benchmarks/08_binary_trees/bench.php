<?php
declare(strict_types=1);

final class Node {
    public function __construct(
        public ?Node $left,
        public ?Node $right,
    ) {}
}

function make_tree(int $depth): Node {
    if ($depth > 0) {
        return new Node(make_tree($depth - 1), make_tree($depth - 1));
    }
    return new Node(null, null);
}

function check_tree(Node $n): int {
    if ($n->left === null) {
        return 1;
    }
    return 1 + check_tree($n->left) + check_tree($n->right);
}

function run_binary_trees(): void {
    $min_depth = 4;
    $max_depth = 16;
    $stretch_depth = $max_depth + 1;

    $stretch = make_tree($stretch_depth);
    $stretch_check = check_tree($stretch);
    $stretch = null;

    $long_lived = make_tree($max_depth);

    $total_check = 0;
    for ($depth = $min_depth; $depth <= $max_depth; $depth += 2) {
        $iterations = 1 << ($max_depth - $depth + $min_depth);
        $check = 0;
        for ($i = 0; $i < $iterations; $i++) {
            $t = make_tree($depth);
            $check += check_tree($t);
            $t = null;
        }
        $total_check += $check;
    }

    $long_check = check_tree($long_lived);
    $long_lived = null;

    printf("RESULT=%d:%d:%d\n", $stretch_check, $total_check, $long_check);
}

run_binary_trees();
