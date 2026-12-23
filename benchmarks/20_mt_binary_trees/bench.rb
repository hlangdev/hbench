# frozen_string_literal: true

MIN_DEPTH = 4
MAX_DEPTH = 16
ROUNDS = 2
THREADS = 16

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

def bt_worker
  sum = 0
  r = 0
  while r < ROUNDS
    depth = MIN_DEPTH
    while depth <= MAX_DEPTH
      iters = (1 << (MAX_DEPTH - depth + MIN_DEPTH)) / THREADS
      i = 0
      while i < iters
        sum += check_tree(make_tree(depth))
        i += 1
      end
      depth += 2
    end
    r += 1
  end
  sum
end

stretch_depth = MAX_DEPTH + 1
stretch = make_tree(stretch_depth)
stretch_check = check_tree(stretch)
stretch = nil

long_lived = make_tree(MAX_DEPTH)

total_check = 0
if Process.respond_to?(:fork)
  $stdout.flush
  readers = Array.new(THREADS)
  pids = Array.new(THREADS)
  t = 0
  while t < THREADS
    r, w = IO.pipe
    r.binmode
    w.binmode
    pid = Process.fork do
      r.close
      readers.each { |rd| rd.close if rd }
      w.write(bt_worker.to_s)
      w.close
      exit!(0)
    end
    w.close
    readers[t] = r
    pids[t] = pid
    t += 1
  end
  t = 0
  while t < THREADS
    total_check += readers[t].read.to_i
    readers[t].close
    t += 1
  end
  pids.each { |pid| Process.waitpid(pid) }
else
  sums = Array.new(THREADS, 0)
  threads = Array.new(THREADS) do |tid|
    Thread.new(tid) { |id| sums[id] = bt_worker }
  end
  threads.each(&:join)
  sums.each { |s| total_check += s }
end

long_check = check_tree(long_lived)
puts "RESULT=#{stretch_check}:#{total_check}:#{long_check}"
