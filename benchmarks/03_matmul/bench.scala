object Bench {
  private def runMatmul(n: Int): (Long, Long) = {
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

    i = 0
    while (i < n) {
      val cRow = i * n
      var k = 0
      while (k < n) {
        val aik = a(cRow + k)
        val bRow = k * n
        var j = 0
        while (j < n) {
          c(cRow + j) += aik * b(bRow + j)
          j += 1
        }
        k += 1
      }
      i += 1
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
    (tr, sp)
  }

  def main(args: Array[String]): Unit = {
    val (tr, sp) = runMatmul(512)
    println(s"RESULT=$tr:$sp")
  }
}
