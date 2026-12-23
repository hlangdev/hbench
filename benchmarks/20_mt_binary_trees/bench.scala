object Bench {
  private val MIN_DEPTH = 4
  private val MAX_DEPTH = 16
  private val ROUNDS    = 2
  private val THREADS   = 16

  private final class Node(val left: Node, val right: Node)

  private def makeTree(depth: Int): Node = {
    if (depth > 0) {
      new Node(makeTree(depth - 1), makeTree(depth - 1))
    } else {
      new Node(null, null)
    }
  }

  private def checkTree(n: Node): Long = {
    if (n.left == null) 1L
    else 1L + checkTree(n.left) + checkTree(n.right)
  }

  def main(args: Array[String]): Unit = {
    val stretchDepth = MAX_DEPTH + 1
    val stretch = makeTree(stretchDepth)
    val stretchCheck = checkTree(stretch)

    val longLived = makeTree(MAX_DEPTH)

    val sums = new Array[Long](THREADS)
    val threads = new Array[Thread](THREADS)
    var t = 0
    while (t < THREADS) {
      val tid = t
      val th = new Thread(() => {
        var sum = 0L
        var r = 0
        while (r < ROUNDS) {
          var depth = MIN_DEPTH
          while (depth <= MAX_DEPTH) {
            val iters = (1 << (MAX_DEPTH - depth + MIN_DEPTH)) / THREADS
            var i = 0
            while (i < iters) {
              val tree = makeTree(depth)
              sum += checkTree(tree)
              i += 1
            }
            depth += 2
          }
          r += 1
        }
        sums(tid) = sum
      })
      threads(t) = th
      th.start()
      t += 1
    }

    var totalCheck = 0L
    t = 0
    while (t < THREADS) {
      threads(t).join()
      totalCheck += sums(t)
      t += 1
    }

    val longCheck = checkTree(longLived)
    println(s"RESULT=$stretchCheck:$totalCheck:$longCheck")
  }
}
