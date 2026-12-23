# frozen_string_literal: true

class Node
  attr_reader :left, :right

  def initialize(left, right)
    @left = left
    @right = right
  end
end

def make_tree(depth)
  if depth > 0
    d = depth - 1
    Node.new(make_tree(d), make_tree(d))
  else
    Node.new(nil, nil)
  end
end

def check_tree(node)
  l = node.left
  return 1 if l.nil?
  1 + check_tree(l) + check_tree(node.right)
end

min_depth = 4
max_depth = 16
stretch_depth = max_depth + 1

stretch = make_tree(stretch_depth)
stretch_check = check_tree(stretch)
stretch = nil

long_lived = make_tree(max_depth)

total_check = 0
depth = min_depth
while depth <= max_depth
  iterations = 1 << (max_depth - depth + min_depth)
  check = 0
  i = 0
  while i < iterations
    check += check_tree(make_tree(depth))
    i += 1
  end
  total_check += check
  depth += 2
end

long_check = check_tree(long_lived)
puts "RESULT=#{stretch_check}:#{total_check}:#{long_check}"
