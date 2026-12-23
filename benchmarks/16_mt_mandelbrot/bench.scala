object Bench {
  private val WIDTH = 4096
  private val HEIGHT = 4096
  private val MAX_ITER = 256
  private val THREADS = 16

  def main(args: Array[String]): Unit = {
    val rowBytes = WIDTH >>> 3
    val img = new Array[Byte](rowBytes * HEIGHT)
    val invW = 2.0 / WIDTH.toDouble
    val invH = 2.0 / HEIGHT.toDouble

    val resInside = new Array[Long](THREADS)
    val resIters = new Array[Long](THREADS)
    val resHash = new Array[Long](THREADS)
    val threads = new Array[Thread](THREADS)

    var t = 0
    while (t < THREADS) {
      val tid = t
      val th = new Thread(() => {
        var inside = 0L
        var totalIters = 0L
        var xorHash = 0L
        var y = tid
        while (y < HEIGHT) {
          val ci = y.toDouble * invH - 1.0
          val rowOff = y * rowBytes
          var byteAcc = 0
          var rh = 0xcbf29ce484222325L ^ ((y + 1).toLong * 0x9E3779B97F4A7C15L)
          var x = 0
          while (x < WIDTH) {
            val cr = x.toDouble * invW - 1.5
            var zr = 0.0
            var zi = 0.0
            var iter = 0
            while (iter < MAX_ITER) {
              val zr2 = zr * zr
              val zi2 = zi * zi
              if (zr2 + zi2 > 4.0) {
                // break
                totalIters += iter.toLong
                iter = MAX_ITER + 1
              } else {
                zi = 2.0 * zr * zi + ci
                zr = zr2 - zi2 + cr
                iter += 1
              }
            }
            byteAcc <<= 1
            if (iter == MAX_ITER) {
              totalIters += MAX_ITER.toLong
              byteAcc |= 1
              inside += 1L
            }
            if ((x & 7) == 7) {
              img(rowOff + (x >>> 3)) = byteAcc.toByte
              rh = (rh ^ (byteAcc & 0xffL)) * 1099511628211L
              byteAcc = 0
            }
            x += 1
          }
          xorHash ^= rh
          y += THREADS
        }
        resInside(tid) = inside
        resIters(tid) = totalIters
        resHash(tid) = xorHash
      })
      threads(t) = th
      th.start()
      t += 1
    }

    var inside = 0L
    var iters = 0L
    var hash = 0L
    t = 0
    while (t < THREADS) {
      threads(t).join()
      inside += resInside(t)
      iters += resIters(t)
      hash ^= resHash(t)
      t += 1
    }

    println(s"RESULT=$inside:$iters:${java.lang.Long.toUnsignedString(hash)}")
  }
}
