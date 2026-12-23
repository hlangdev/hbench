object Bench {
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
    val minDepth = 4
    val maxDepth = 16
    val stretchDepth = maxDepth + 1

    val stretch = makeTree(stretchDepth)
    val stretchCheck = checkTree(stretch)

    val longLived = makeTree(maxDepth)

    var totalCheck = 0L
    var depth = minDepth
    while (depth <= maxDepth) {
      val iterations = 1 << (maxDepth - depth + minDepth)
      var check = 0L
      var i = 0
      while (i < iterations) {
        val t = makeTree(depth)
        check += checkTree(t)
        i += 1
      }
      totalCheck += check
      depth += 2
    }

    val longCheck = checkTree(longLived)
    println(s"RESULT=$stretchCheck:$totalCheck:$longCheck")
  }
}
