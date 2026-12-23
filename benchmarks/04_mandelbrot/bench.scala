object Bench {
  private def runMandelbrot(w: Int, h: Int, maxIter: Int): (Long, Long) = {
    val rowBytes = w >>> 3
    val total = rowBytes * h
    val img = new Array[Byte](total)

    var inside = 0L
    val invW = 2.0 / w.toDouble
    val invH = 2.0 / h.toDouble

    var y = 0
    while (y < h) {
      val ci = y.toDouble * invH - 1.0
      val rowOff = y * rowBytes
      var byteAcc = 0
      var x = 0
      while (x < w) {
        val cr = x.toDouble * invW - 1.5
        var zr = 0.0
        var zi = 0.0
        var iter = 0
        while (iter < maxIter) {
          val zr2 = zr * zr
          val zi2 = zi * zi
          if (zr2 + zi2 > 4.0) {
            iter = maxIter + 1
          } else {
            zi = 2.0 * zr * zi + ci
            zr = zr2 - zi2 + cr
            iter += 1
          }
        }
        byteAcc <<= 1
        if (iter == maxIter) {
          byteAcc |= 1
          inside += 1L
        }
        if ((x & 7) == 7) {
          img(rowOff + (x >>> 3)) = byteAcc.toByte
          byteAcc = 0
        }
        x += 1
      }
      y += 1
    }

    var hash = 0xcbf29ce484222325L
    var i = 0
    while (i < total) {
      hash = (hash ^ (img(i) & 0xffL)) * 1099511628211L
      i += 1
    }

    (inside, hash)
  }

  def main(args: Array[String]): Unit = {
    val (inside, hash) = runMandelbrot(2048, 2048, 256)
    println(s"RESULT=$inside:${java.lang.Long.toUnsignedString(hash)}")
  }
}
