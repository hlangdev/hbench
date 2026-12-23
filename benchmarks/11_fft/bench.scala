object Bench {
  private val FFT_N = 262144
  private val FFT_PASSES = 12
  private val PI = 3.14159265358979323846

  private def fftInplace(re: Array[Double], im: Array[Double], n: Int): Unit = {
    var j = 0
    var i = 1
    while (i < n) {
      var bit = n >>> 1
      while ((j & bit) != 0) {
        j ^= bit
        bit >>>= 1
      }
      j ^= bit
      if (i < j) {
        val tr = re(i); re(i) = re(j); re(j) = tr
        val ti = im(i); im(i) = im(j); im(j) = ti
      }
      i += 1
    }

    var len = 2
    while (len <= n) {
      val half = len >>> 1
      val ang = -2.0 * PI / len.toDouble
      val wlenR = math.cos(ang)
      val wlenI = math.sin(ang)
      var idx = 0
      while (idx < n) {
        var wr = 1.0
        var wi = 0.0
        var k = 0
        while (k < half) {
          val u = idx + k
          val v = u + half
          val vr = re(v) * wr - im(v) * wi
          val vi = re(v) * wi + im(v) * wr
          val ur = re(u)
          val ui = im(u)
          re(u) = ur + vr
          im(u) = ui + vi
          re(v) = ur - vr
          im(v) = ui - vi
          val nwr = wr * wlenR - wi * wlenI
          val nwi = wr * wlenI + wi * wlenR
          wr = nwr
          wi = nwi
          k += 1
        }
        idx += len
      }
      len <<= 1
    }
  }

  def main(args: Array[String]): Unit = {
    val re = new Array[Double](FFT_N)
    val im = new Array[Double](FFT_N)

    var sumR = 0.0
    var sumI = 0.0
    var p = 0
    while (p < FFT_PASSES) {
      var i = 0
      while (i < FFT_N) {
        val v1 = (i * 73 + p * 31 + 19) & 1023
        val v2 = (i * 19 + p * 97 + 7) & 1023
        re(i) = (v1.toDouble - 512.0) / 512.0
        im(i) = (v2.toDouble - 512.0) / 1024.0
        i += 1
      }
      fftInplace(re, im, FFT_N)
      i = 0
      while (i < FFT_N) {
        sumR += re(i)
        sumI += im(i)
        i += 17
      }
      p += 1
    }

    val qr = (sumR * 100.0 + (if (sumR < 0.0) -0.5 else 0.5)).toLong
    val qi = (sumI * 100.0 + (if (sumI < 0.0) -0.5 else 0.5)).toLong
    println(s"RESULT=$qr:$qi")
  }
}
