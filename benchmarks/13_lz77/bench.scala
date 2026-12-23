import java.nio.charset.StandardCharsets

object Bench {
  private val CORPUS_LEN = 16 * 1024 * 1024
  private val HASH_SIZE = 65536
  private val MAX_DIST = 32767
  private val MAX_MATCH = 131

  private inline def loadU32Le(p: Array[Byte], off: Int): Int =
    (p(off) & 0xff) |
      ((p(off + 1) & 0xff) << 8) |
      ((p(off + 2) & 0xff) << 16) |
      ((p(off + 3) & 0xff) << 24)

  private inline def hash4(v: Int): Int =
    (v * 0x9e3779b1) >>> 16

  private def lz77Compress(src: Array[Byte], n: Int, dst: Array[Byte]): Int = {
    val ht = new Array[Int](HASH_SIZE)
    java.util.Arrays.fill(ht, -1)

    var ip = 0
    var op = 0
    var litStart = 0

    while (ip + 4 <= n) {
      val h = hash4(loadU32Le(src, ip))
      val cand = ht(h)
      ht(h) = ip

      var bestLen = 0
      var bestDist = 0
      if (cand != -1 && ip > cand && (ip - cand) <= MAX_DIST) {
        val dist = ip - cand
        var maxL = n - ip
        if (maxL > MAX_MATCH) maxL = MAX_MATCH
        var mlen = 0
        while (mlen < maxL && src(cand + mlen) == src(ip + mlen)) {
          mlen += 1
        }
        if (mlen >= 4) {
          bestLen = mlen
          bestDist = dist
        }
      }

      if (bestLen >= 4) {
        while (litStart < ip) {
          var chunk = ip - litStart
          if (chunk > 128) chunk = 128
          dst(op) = (chunk - 1).toByte
          op += 1
          System.arraycopy(src, litStart, dst, op, chunk)
          op += chunk
          litStart += chunk
        }
        dst(op) = (128 + (bestLen - 4)).toByte
        dst(op + 1) = (bestDist & 0xff).toByte
        dst(op + 2) = ((bestDist >>> 8) & 0xff).toByte
        op += 3

        val nextIp = ip + bestLen
        var cur = ip + 1
        while (cur < nextIp && cur + 4 <= n) {
          ht(hash4(loadU32Le(src, cur))) = cur
          cur += 1
        }
        ip = nextIp
        litStart = ip
      } else {
        ip += 1
      }
    }

    while (litStart < n) {
      var chunk = n - litStart
      if (chunk > 128) chunk = 128
      dst(op) = (chunk - 1).toByte
      op += 1
      System.arraycopy(src, litStart, dst, op, chunk)
      op += chunk
      litStart += chunk
    }

    op
  }

  private def lz77Decompress(src: Array[Byte], compLen: Int, dst: Array[Byte]): Int = {
    var ip = 0
    var op = 0
    while (ip < compLen) {
      val tag = src(ip) & 0xff
      ip += 1
      if (tag < 128) {
        val len = tag + 1
        System.arraycopy(src, ip, dst, op, len)
        ip += len
        op += len
      } else {
        val len = (tag - 128) + 4
        val dist = (src(ip) & 0xff) | ((src(ip + 1) & 0xff) << 8)
        ip += 2
        val matchPos = op - dist
        var k = 0
        while (k < len) {
          dst(op + k) = dst(matchPos + k)
          k += 1
        }
        op += len
      }
    }
    op
  }

  def main(args: Array[String]): Unit = {
    val src = new Array[Byte](CORPUS_LEN)
    val comp = new Array[Byte](CORPUS_LEN + CORPUS_LEN / 32 + 64)
    val dec = new Array[Byte](CORPUS_LEN)

    val phrase = "GET /api/v2/telemetry/frame?engine=bitters&shader=spirv16&pass=deferred HTTP/1.1\n"
      .getBytes(StandardCharsets.US_ASCII)
    val plen = phrase.length
    var rng = 0x123456789ABCDEF0L
    var pos = 0
    while (pos < CORPUS_LEN) {
      rng += 0x9E3779B97F4A7C15L
      var z = rng
      z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L
      z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL
      z = z ^ (z >>> 31)
      if ((z & 3L) != 0L) {
        var take = CORPUS_LEN - pos
        if (take > plen) take = plen
        System.arraycopy(phrase, 0, src, pos, take)
        if (take > 12) src(pos + 11) = ('0' + ((z >>> 4) & 7L).toInt).toByte
        pos += take
      } else {
        var run = 8 + ((z >>> 8) & 15L).toInt
        if (run > CORPUS_LEN - pos) run = CORPUS_LEN - pos
        var k = 0
        while (k < run) {
          src(pos + k) = (((z >>> ((k & 7) * 8)) ^ (pos + k).toLong) & 0xffL).toByte
          k += 1
        }
        pos += run
      }
    }

    val compLen = lz77Compress(src, CORPUS_LEN, comp)
    val decLen = lz77Decompress(comp, compLen, dec)
    if (decLen != CORPUS_LEN || !java.util.Arrays.equals(src, dec)) {
      throw new RuntimeException("LZ77 roundtrip mismatch")
    }

    var h = 0xcbf29ce484222325L
    var i = 0
    while (i < CORPUS_LEN) {
      h = (h ^ (dec(i) & 0xffL)) * 1099511628211L
      i += 1
    }

    println(s"RESULT=$compLen:${java.lang.Long.toUnsignedString(h)}")
  }
}
