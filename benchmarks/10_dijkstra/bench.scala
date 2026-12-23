object Bench {
  private val NUM_NODES = 200000
  private val DEG = 6
  private val NUM_EDGES = NUM_NODES * DEG
  private val INF_DIST = 0x3fffffffffffffffL

  private var rngState: Long = 0x123456789abcdef0L

  private def splitmix64(): Long = {
    rngState += 0x9e3779b97f4a7c15L
    var z = rngState
    z = (z ^ (z >>> 30)) * 0xbf58476d1ce4e5b9L
    z = (z ^ (z >>> 27)) * 0x94d049bb133111ebL
    z ^ (z >>> 31)
  }

  private final class MinHeap(initialCap: Int) {
    var dists: Array[Long] = new Array[Long](initialCap)
    var nodes: Array[Int] = new Array[Int](initialCap)
    var len: Int = 0
    var poppedDist: Long = 0L
    var poppedNode: Int = 0

    def push(d: Long, node: Int): Unit = {
      if (len == dists.length) {
        val ncap = dists.length * 2
        val nd = new Array[Long](ncap)
        val nn = new Array[Int](ncap)
        System.arraycopy(dists, 0, nd, 0, len)
        System.arraycopy(nodes, 0, nn, 0, len)
        dists = nd
        nodes = nn
      }
      var i = len
      len = i + 1
      val dd = dists
      val nn = nodes
      while (i > 0) {
        val p = (i - 1) >>> 1
        if (dd(p) <= d) {
          dd(i) = d
          nn(i) = node
          return
        }
        dd(i) = dd(p)
        nn(i) = nn(p)
        i = p
      }
      dd(0) = d
      nn(0) = node
    }

    def pop(): Unit = {
      val dd = dists
      val nn = nodes
      poppedDist = dd(0)
      poppedNode = nn(0)
      len -= 1
      val n = len
      if (n > 0) {
        val lastD = dd(n)
        val lastN = nn(n)
        var i = 0
        var done = false
        while (!done) {
          val l = (i << 1) + 1
          if (l >= n) {
            done = true
          } else {
            val r = l + 1
            val c = if (r < n && dd(r) < dd(l)) r else l
            if (lastD <= dd(c)) {
              done = true
            } else {
              dd(i) = dd(c)
              nn(i) = nn(c)
              i = c
            }
          }
        }
        dd(i) = lastD
        nn(i) = lastN
      }
    }
  }

  def main(args: Array[String]): Unit = {
    val to = new Array[Int](NUM_EDGES)
    val wt = new Array[Int](NUM_EDGES)
    val dist = new Array[Long](NUM_NODES)

    var u = 0
    while (u < NUM_NODES) {
      val base = u * DEG
      to(base) = if (u + 1 < NUM_NODES) u + 1 else 0
      wt(base) = java.lang.Long.remainderUnsigned(splitmix64(), 997L).toInt + 1
      var k = 1
      while (k < DEG) {
        val r1 = splitmix64()
        val r2 = splitmix64()
        to(base + k) = java.lang.Long.remainderUnsigned(r1, NUM_NODES.toLong).toInt
        wt(base + k) = java.lang.Long.remainderUnsigned(r2, 997L).toInt + 1
        k += 1
      }
      u += 1
    }

    val heap = new MinHeap(1024)
    var checksum = 0L
    var maxDist = 0L

    var src = 0
    while (src < 3) {
      java.util.Arrays.fill(dist, INF_DIST)
      heap.len = 0
      dist(src) = 0L
      heap.push(0L, src)

      while (heap.len > 0) {
        heap.pop()
        val curDist = heap.poppedDist
        val curNode = heap.poppedNode
        if (curDist <= dist(curNode)) {
          val base = curNode * DEG
          var k = 0
          while (k < DEG) {
            val v = to(base + k)
            val nd = curDist + wt(base + k).toLong
            if (nd < dist(v)) {
              dist(v) = nd
              heap.push(nd, v)
            }
            k += 1
          }
        }
      }

      var i = 0
      while (i < NUM_NODES) {
        val d = dist(i)
        checksum += d
        if (d > maxDist) maxDist = d
        i += 1
      }
      src += 1
    }

    println(s"RESULT=$checksum $maxDist")
  }
}
