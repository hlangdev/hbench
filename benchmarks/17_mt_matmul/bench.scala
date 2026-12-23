object Bench {
  private val MAT_N = 1024
  private val THREADS = 16

  def main(args: Array[String]): Unit = {
    val n = MAT_N
    val nn = n * n
    val a = new Array[Double](nn)
    val b = new Array[Double](nn)
    val c = new Array[Double](nn)

    var i = 0
    while (i < n) {
      val row = i * n
      var j = 0
      while (j < n) {
        a(row + j) = (((i * 131 + j * 17) % 1024).toDouble - 512.0) / 512.0
        b(row + j) = (((i * 37 + j * 97) % 1024).toDouble - 512.0) / 512.0
        j += 1
      }
      i += 1
    }

    val threads = new Array[Thread](THREADS)
    val rowsPer = n / THREADS
    var t = 0
    while (t < THREADS) {
      val r0 = t * rowsPer
      val r1 = r0 + rowsPer
      val th = new Thread(() => {
        var row = r0
        while (row < r1) {
          val cOff = row * n
          var k = 0
          while (k < n) {
            val aik = a(cOff + k)
            val bOff = k * n
            var j = 0
            while (j < n) {
              c(cOff + j) += aik * b(bOff + j)
              j += 1
            }
            k += 1
          }
          row += 1
        }
      })
      threads(t) = th
      th.start()
      t += 1
    }

    t = 0
    while (t < THREADS) {
      threads(t).join()
      t += 1
    }

    var trace = 0.0
    i = 0
    while (i < n) {
      trace += c(i * n + i)
      i += 1
    }
    var sample = 0.0
    var idx = 0
    while (idx < nn) {
      sample += c(idx)
      idx += 7
    }

    val tr = (trace * 1000000.0 + (if (trace < 0.0) -0.5 else 0.5)).toLong
    val sp = (sample * 1000000.0 + (if (sample < 0.0) -0.5 else 0.5)).toLong
    println(s"RESULT=$tr:$sp")
  }
}
