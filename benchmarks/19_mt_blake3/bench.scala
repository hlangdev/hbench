object Bench {
  private val IV: Array[Int] = Array(
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19
  )

  private val MSG_PERM: Array[Int] = Array(2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8)

  private val FLAG_CHUNK_START = 1
  private val FLAG_CHUNK_END   = 2
  private val FLAG_PARENT      = 4
  private val FLAG_ROOT        = 8

  private val THREADS     = 16
  private val CHUNK_BYTES = 4 * 1024 * 1024
  private val NUM_TASKS   = 64

  private inline def loadU32Le(p: Array[Byte], off: Int): Int =
    (p(off) & 0xff) |
      ((p(off + 1) & 0xff) << 8) |
      ((p(off + 2) & 0xff) << 16) |
      ((p(off + 3) & 0xff) << 24)

  private inline def gFn(st: Array[Int], a: Int, b: Int, c: Int, d: Int, mx: Int, my: Int): Unit = {
    st(a) = st(a) + st(b) + mx
    st(d) = Integer.rotateRight(st(d) ^ st(a), 16)
    st(c) = st(c) + st(d)
    st(b) = Integer.rotateRight(st(b) ^ st(c), 12)
    st(a) = st(a) + st(b) + my
    st(d) = Integer.rotateRight(st(d) ^ st(a), 8)
    st(c) = st(c) + st(d)
    st(b) = Integer.rotateRight(st(b) ^ st(c), 7)
  }

  private final class WorkerScratch {
    val st = new Array[Int](16)
    val m = new Array[Int](16)
    val tmp = new Array[Int](16)
    val cv = new Array[Int](8)
    val words = new Array[Int](16)
    val out = new Array[Int](16)
    val newCv = new Array[Int](8)
    val cvStack = new Array[Int](32 * 8)

    def compress(
      cvIn: Array[Int],
      blockWords: Array[Int],
      counter: Long,
      blockLen: Int,
      flags: Int,
      outBuf: Array[Int]
    ): Unit = {
      val s = st
      val mm = m
      val tt = tmp
      val iv = IV
      val perm = MSG_PERM

      var i = 0
      while (i < 8) {
        s(i) = cvIn(i)
        i += 1
      }
      s(8) = iv(0); s(9) = iv(1); s(10) = iv(2); s(11) = iv(3)
      s(12) = counter.toInt
      s(13) = (counter >>> 32).toInt
      s(14) = blockLen
      s(15) = flags

      i = 0
      while (i < 16) {
        mm(i) = blockWords(i)
        i += 1
      }

      var r = 0
      while (r < 7) {
        gFn(s, 0, 4, 8,  12, mm(0),  mm(1))
        gFn(s, 1, 5, 9,  13, mm(2),  mm(3))
        gFn(s, 2, 6, 10, 14, mm(4),  mm(5))
        gFn(s, 3, 7, 11, 15, mm(6),  mm(7))
        gFn(s, 0, 5, 10, 15, mm(8),  mm(9))
        gFn(s, 1, 6, 11, 12, mm(10), mm(11))
        gFn(s, 2, 7, 8,  13, mm(12), mm(13))
        gFn(s, 3, 4, 9,  14, mm(14), mm(15))
        if (r < 6) {
          i = 0
          while (i < 16) {
            tt(i) = mm(perm(i))
            i += 1
          }
          i = 0
          while (i < 16) {
            mm(i) = tt(i)
            i += 1
          }
        }
        r += 1
      }

      i = 0
      while (i < 8) {
        outBuf(i) = s(i) ^ s(i + 8)
        outBuf(i + 8) = s(i + 8) ^ cvIn(i)
        i += 1
      }
    }

    def hashChunk1024(buf: Array[Byte], chunkOff: Int, chunkCounter: Long, outCv: Array[Int]): Unit = {
      val c = cv
      val w = words
      val o = out
      val iv = IV
      var i = 0
      while (i < 8) {
        c(i) = iv(i)
        i += 1
      }
      var b = 0
      while (b < 16) {
        val bp = chunkOff + (b << 6)
        i = 0
        while (i < 16) {
          w(i) = loadU32Le(buf, bp + (i << 2))
          i += 1
        }
        var fl = 0
        if (b == 0) fl |= FLAG_CHUNK_START
        if (b == 15) fl |= FLAG_CHUNK_END
        compress(c, w, chunkCounter, 64, fl, o)
        i = 0
        while (i < 8) {
          c(i) = o(i)
          i += 1
        }
        b += 1
      }
      i = 0
      while (i < 8) {
        outCv(i) = c(i)
        i += 1
      }
    }
  }

  def main(args: Array[String]): Unit = {
    val buf = new Array[Byte](CHUNK_BYTES)
    var i = 0
    while (i < CHUNK_BYTES) {
      buf(i) = (((i * 31 + 17) ^ (i >>> 7)) & 0xff).toByte
      i += 1
    }

    val digests = new Array[Byte](NUM_TASKS * 32)
    val threads = new Array[Thread](THREADS)

    var t = 0
    while (t < THREADS) {
      val tid = t
      val th = new Thread(() => {
        val sc = new WorkerScratch
        val cvStack = sc.cvStack
        val newCv = sc.newCv
        val words = sc.words
        val out = sc.out

        var taskId = tid
        while (taskId < NUM_TASKS) {
          var stackLen = 0
          var localChunks = 0L
          val baseCounter = taskId.toLong * 4096L

          var off = 0
          while (off < CHUNK_BYTES) {
            sc.hashChunk1024(buf, off, baseCounter + localChunks, newCv)
            localChunks += 1L
            var totalChunks = localChunks
            while ((totalChunks & 1L) == 0L) {
              stackLen -= 1
              val base = stackLen << 3
              var k = 0
              while (k < 8) {
                words(k) = cvStack(base + k)
                words(8 + k) = newCv(k)
                k += 1
              }
              var fl = FLAG_PARENT
              if (totalChunks == 4096L && stackLen == 0) fl |= FLAG_ROOT
              sc.compress(IV, words, 0L, 64, fl, out)
              k = 0
              while (k < 8) {
                newCv(k) = out(k)
                k += 1
              }
              totalChunks >>>= 1
            }
            val base = stackLen << 3
            var k = 0
            while (k < 8) {
              cvStack(base + k) = newCv(k)
              k += 1
            }
            stackLen += 1
            off += 1024
          }

          val dstOff = taskId * 32
          var k = 0
          while (k < 8) {
            val word = cvStack(k)
            digests(dstOff + k * 4 + 0) = (word & 0xff).toByte
            digests(dstOff + k * 4 + 1) = ((word >>> 8) & 0xff).toByte
            digests(dstOff + k * 4 + 2) = ((word >>> 16) & 0xff).toByte
            digests(dstOff + k * 4 + 3) = ((word >>> 24) & 0xff).toByte
            k += 1
          }
          taskId += THREADS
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

    val xorD = new Array[Byte](32)
    var fnv = 0xcbf29ce484222325L
    t = 0
    while (t < NUM_TASKS) {
      val base = t * 32
      var k = 0
      while (k < 32) {
        val b = digests(base + k)
        xorD(k) = (xorD(k) ^ b).toByte
        fnv = (fnv ^ (b & 0xffL)) * 1099511628211L
        k += 1
      }
      t += 1
    }

    val hex = "0123456789abcdef"
    val sb = new StringBuilder(100)
    sb.append("RESULT=")
    var k = 0
    while (k < 32) {
      val b = xorD(k) & 0xff
      sb.append(hex.charAt(b >>> 4))
      sb.append(hex.charAt(b & 15))
      k += 1
    }
    sb.append(':')
    sb.append(java.lang.Long.toUnsignedString(fnv))
    println(sb.toString)
  }
}
