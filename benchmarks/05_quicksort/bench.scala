object Bench {
  private def insertionSort(a: Array[Long], lo: Int, hi: Int): Unit = {
    var i = lo + 1
    while (i <= hi) {
      val key = a(i)
      var j = i
      while (j > lo && java.lang.Long.compareUnsigned(a(j - 1), key) > 0) {
        a(j) = a(j - 1)
        j -= 1
      }
      a(j) = key
      i += 1
    }
  }

  private def quicksort(a: Array[Long], n: Int): Unit = {
    if (n <= 1) return
    val stackLo = new Array[Int](128)
    val stackHi = new Array[Int](128)
    var sp = 0
    stackLo(sp) = 0
    stackHi(sp) = n - 1
    sp += 1

    while (sp > 0) {
      sp -= 1
      var lo = stackLo(sp)
      var hi = stackHi(sp)

      var keepGoing = true
      while (hi > lo && keepGoing) {
        if (hi - lo <= 16) {
          insertionSort(a, lo, hi)
          keepGoing = false
        } else {
          val mid = lo + ((hi - lo) >>> 1)
          if (java.lang.Long.compareUnsigned(a(mid), a(lo)) < 0) {
            val t = a(lo); a(lo) = a(mid); a(mid) = t
          }
          if (java.lang.Long.compareUnsigned(a(hi), a(lo)) < 0) {
            val t = a(lo); a(lo) = a(hi); a(hi) = t
          }
          if (java.lang.Long.compareUnsigned(a(hi), a(mid)) < 0) {
            val t = a(mid); a(mid) = a(hi); a(hi) = t
          }
          val pivot = a(mid)

          var i = lo
          var j = hi
          var partitioning = true
          while (partitioning) {
            while (java.lang.Long.compareUnsigned(a(i), pivot) < 0) i += 1
            while (java.lang.Long.compareUnsigned(a(j), pivot) > 0) j -= 1
            if (i >= j) {
              partitioning = false
            } else {
              val t = a(i); a(i) = a(j); a(j) = t
              i += 1
              j -= 1
            }
          }

          if (j - lo < hi - (j + 1)) {
            if (j + 1 < hi) {
              stackLo(sp) = j + 1
              stackHi(sp) = hi
              sp += 1
            }
            hi = j
          } else {
            if (lo < j) {
              stackLo(sp) = lo
              stackHi(sp) = j
              sp += 1
            }
            lo = j + 1
          }
        }
      }
    }
  }

  def main(args: Array[String]): Unit = {
    val n = 2000000
    val a = new Array[Long](n)

    var s = 0x123456789ABCDEF0L
    var i = 0
    while (i < n) {
      s += 0x9E3779B97F4A7C15L
      var z = s
      z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L
      z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL
      a(i) = z ^ (z >>> 31)
      i += 1
    }

    quicksort(a, n)

    var ok = 1
    i = 1
    while (i < n) {
      if (java.lang.Long.compareUnsigned(a(i - 1), a(i)) > 0) {
        ok = 0
        i = n
      } else {
        i += 1
      }
    }

    val first = java.lang.Long.toUnsignedString(a(0))
    val mid = java.lang.Long.toUnsignedString(a(n >>> 1))
    val last = java.lang.Long.toUnsignedString(a(n - 1))
    println(s"RESULT=$ok:$first:$mid:$last")
  }
}
