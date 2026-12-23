object Bench {
  private def mix64(x0: Long): Long = {
    var x = x0 + 0x9E3779B97F4A7C15L
    x = (x ^ (x >>> 30)) * 0xBF58476D1CE4E5B9L
    x = (x ^ (x >>> 27)) * 0x94D049BB133111EBL
    x ^ (x >>> 31)
  }

  private final class HashMap(initialCap: Int) {
    var keys: Array[Long] = new Array[Long](initialCap)
    var vals: Array[Long] = new Array[Long](initialCap)
    var states: Array[Byte] = new Array[Byte](initialCap)
    var cap: Int = initialCap
    var count: Int = 0
    var used: Int = 0
    var lastVal: Long = 0L

    private def rehash(newCap: Int): Unit = {
      val ok = keys
      val ov = vals
      val os = states
      val ocap = cap
      keys = new Array[Long](newCap)
      vals = new Array[Long](newCap)
      states = new Array[Byte](newCap)
      cap = newCap
      count = 0
      used = 0
      var i = 0
      while (i < ocap) {
        if (os(i) == 1) {
          put(ok(i), ov(i))
        }
        i += 1
      }
    }

    def put(key: Long, value: Long): Unit = {
      if ((used + 1).toLong * 10L >= cap.toLong * 7L) {
        val nextCap = if (count * 2 < cap) cap else cap * 2
        rehash(nextCap)
      }
      val mask = cap - 1
      var idx = (mix64(key) & mask.toLong).toInt
      var firstTomb = -1
      val stArr = states
      val kArr = keys
      val vArr = vals
      while (true) {
        val st = stArr(idx)
        if (st == 0) {
          val target = if (firstTomb != -1) firstTomb else idx
          if (firstTomb == -1) used += 1
          kArr(target) = key
          vArr(target) = value
          stArr(target) = 1
          count += 1
          return
        }
        if (st == 1 && kArr(idx) == key) {
          vArr(idx) = value
          return
        }
        if (st == 2 && firstTomb == -1) {
          firstTomb = idx
        }
        idx = (idx + 1) & mask
      }
    }

    def get(key: Long): Boolean = {
      val mask = cap - 1
      var idx = (mix64(key) & mask.toLong).toInt
      val stArr = states
      val kArr = keys
      while (true) {
        val st = stArr(idx)
        if (st == 0) return false
        if (st == 1 && kArr(idx) == key) {
          lastVal = vals(idx)
          return true
        }
        idx = (idx + 1) & mask
      }
      false
    }

    def del(key: Long): Boolean = {
      val mask = cap - 1
      var idx = (mix64(key) & mask.toLong).toInt
      val stArr = states
      val kArr = keys
      while (true) {
        val st = stArr(idx)
        if (st == 0) return false
        if (st == 1 && kArr(idx) == key) {
          stArr(idx) = 2
          count -= 1
          return true
        }
        idx = (idx + 1) & mask
      }
      false
    }
  }

  def main(args: Array[String]): Unit = {
    val m = new HashMap(16)

    var i = 0L
    while (i < 1500000L) {
      m.put(mix64(i + 1L), i * 3L + 7L)
      i += 1L
    }
    i = 0L
    while (i < 500000L) {
      m.del(mix64(i + 1L))
      i += 1L
    }
    i = 1500000L
    while (i < 2000000L) {
      m.put(mix64(i + 1L), i * 3L + 7L)
      i += 1L
    }

    var found = 0L
    var vsum = 0L
    i = 0L
    while (i < 2000000L) {
      if (m.get(mix64(i + 1L))) {
        found += 1L
        vsum += m.lastVal
      }
      i += 1L
    }

    println(s"RESULT=${m.count}:$found:${java.lang.Long.toUnsignedString(vsum)}")
  }
}
