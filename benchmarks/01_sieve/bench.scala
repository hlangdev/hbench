object Bench {
  private def runSieve(limit: Int): (Long, Long) = {
    val maxK = (limit - 1) >>> 1
    val nbytes = (maxK >>> 3) + 1
    val bits = new Array[Byte](nbytes)

    var k = 1
    var done = false
    while (!done) {
      val p = (k << 1) + 1
      val p2 = p.toLong * p.toLong
      if (p2 > limit.toLong) {
        done = true
      } else {
        if (((bits(k >>> 3) >>> (k & 7)) & 1) == 0) {
          var j = ((p2 - 1L) >>> 1).toInt
          while (j <= maxK) {
            bits(j >>> 3) = (bits(j >>> 3) | (1 << (j & 7))).toByte
            j += p
          }
        }
        k += 1
      }
    }

    var count = 1L
    var xsum = 2L
    var i = 1
    while (i <= maxK) {
      if (((bits(i >>> 3) >>> (i & 7)) & 1) == 0) {
        count += 1L
        xsum ^= ((i << 1) + 1).toLong
      }
      i += 1
    }

    (count, xsum)
  }

  def main(args: Array[String]): Unit = {
    val (count, xsum) = runSieve(100000000)
    println(s"RESULT=$count:$xsum")
  }
}
