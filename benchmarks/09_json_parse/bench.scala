import java.nio.charset.StandardCharsets

object Bench {
  private final class Parser(val buf: Array[Byte], val len: Int) {
    var pos: Int = 0
    var objCount: Long = 0L
    var strBytes: Long = 0L
    var intSum: Long = 0L
    var decSum: Long = 0L
    var trueCount: Long = 0L

    private def skipWs(): Unit = {
      val b = buf
      val n = len
      var p = pos
      while (p < n) {
        val c = b(p)
        if (c == ' ' || c == '\n' || c == '\r' || c == '\t') {
          p += 1
        } else {
          pos = p
          return
        }
      }
      pos = p
    }

    private def parseString(): Unit = {
      val b = buf
      val n = len
      var p = pos + 1
      var sb = strBytes
      while (p < n) {
        val c = b(p)
        p += 1
        if (c == '"') {
          pos = p
          strBytes = sb
          return
        }
        if (c == '\\' && p < n) {
          p += 1
          sb += 1L
        } else {
          sb += 1L
        }
      }
      pos = p
      strBytes = sb
    }

    private def parseObject(): Unit = {
      objCount += 1L
      pos += 1
      skipWs()
      if (pos < len && buf(pos) == '}') {
        pos += 1
        return
      }
      while (pos < len) {
        skipWs()
        parseString()
        skipWs()
        if (pos < len && buf(pos) == ':') pos += 1
        parseValue()
        skipWs()
        if (pos < len && buf(pos) == ',') {
          pos += 1
        } else if (pos < len && buf(pos) == '}') {
          pos += 1
          return
        } else {
          return
        }
      }
    }

    private def parseArray(): Unit = {
      pos += 1
      skipWs()
      if (pos < len && buf(pos) == ']') {
        pos += 1
        return
      }
      while (pos < len) {
        parseValue()
        skipWs()
        if (pos < len && buf(pos) == ',') {
          pos += 1
        } else if (pos < len && buf(pos) == ']') {
          pos += 1
          return
        } else {
          return
        }
      }
    }

    private def parseNumber(): Unit = {
      val b = buf
      val n = len
      var p = pos
      var sign = 1L
      if (p < n && b(p) == '-') {
        sign = -1L
        p += 1
      }
      var iv = 0L
      while (p < n) {
        val c = b(p)
        if (c >= '0' && c <= '9') {
          iv = iv * 10L + (c - '0').toLong
          p += 1
        } else {
          if (c == '.') {
            p += 1
            var frac = 0L
            var digits = 0
            while (p < n) {
              val d = b(p)
              if (d >= '0' && d <= '9') {
                if (digits < 2) {
                  frac = frac * 10L + (d - '0').toLong
                  digits += 1
                }
                p += 1
              } else {
                while (digits < 2) {
                  frac *= 10L
                  digits += 1
                }
                decSum += sign * (iv * 100L + frac)
                pos = p
                return
              }
            }
            while (digits < 2) {
              frac *= 10L
              digits += 1
            }
            decSum += sign * (iv * 100L + frac)
            pos = p
            return
          } else {
            intSum += sign * iv
            pos = p
            return
          }
        }
      }
      intSum += sign * iv
      pos = p
    }

    def parseValue(): Unit = {
      skipWs()
      if (pos >= len) return
      val c = buf(pos)
      if (c == '{') {
        parseObject()
      } else if (c == '[') {
        parseArray()
      } else if (c == '"') {
        parseString()
      } else if (c == 't') {
        trueCount += 1L
        pos += 4
      } else if (c == 'f') {
        pos += 5
      } else if (c == 'n') {
        pos += 4
      } else {
        parseNumber()
      }
    }
  }

  private def appendBytes(dst: Array[Byte], pos: Int, src: Array[Byte]): Int = {
    System.arraycopy(src, 0, dst, pos, src.length)
    pos + src.length
  }

  private def appendLong(dst: Array[Byte], pos0: Int, v0: Long, tmp: Array[Byte]): Int = {
    var pos = pos0
    var v = v0
    if (v < 0L) {
      dst(pos) = '-'.toByte
      pos += 1
      v = -v
    }
    var n = 0
    if (v == 0L) {
      tmp(0) = '0'.toByte
      n = 1
    } else {
      while (v > 0L) {
        tmp(n) = ('0' + (v % 10L).toInt).toByte
        n += 1
        v /= 10L
      }
    }
    while (n > 0) {
      n -= 1
      dst(pos) = tmp(n)
      pos += 1
    }
    pos
  }

  def main(args: Array[String]): Unit = {
    val count = 100000
    val cap = count * 128 + 64
    val buf = new Array[Byte](cap)
    val tmp = new Array[Byte](32)

    val sId = "{\"id\":".getBytes(StandardCharsets.US_ASCII)
    val sTrue = ",\"active\":true,\"score\":".getBytes(StandardCharsets.US_ASCII)
    val sFalse = ",\"active\":false,\"score\":".getBytes(StandardCharsets.US_ASCII)
    val sAlpha = ",\"tags\":[\"alpha\",".getBytes(StandardCharsets.US_ASCII)
    val sGamma = ",\"tags\":[\"gamma\",".getBytes(StandardCharsets.US_ASCII)
    val sBeta = "\"beta\"],\"meta\":{\"x\":".getBytes(StandardCharsets.US_ASCII)
    val sDelta = "\"delta\"],\"meta\":{\"x\":".getBytes(StandardCharsets.US_ASCII)
    val sY = ",\"y\":".getBytes(StandardCharsets.US_ASCII)
    val sEnd = "}}".getBytes(StandardCharsets.US_ASCII)

    var pos = 0
    buf(pos) = '['.toByte
    pos += 1
    var i = 0L
    while (i < count.toLong) {
      if (i > 0L) {
        buf(pos) = ','.toByte
        pos += 1
      }
      pos = appendBytes(buf, pos, sId)
      pos = appendLong(buf, pos, i, tmp)
      pos = appendBytes(buf, pos, if (i % 3L != 0L) sTrue else sFalse)
      pos = appendLong(buf, pos, (i * 17L) % 1000L, tmp)
      buf(pos) = '.'.toByte
      pos += 1
      val frac = (i * 31L) % 100L
      if (frac < 10L) {
        buf(pos) = '0'.toByte
        pos += 1
      }
      pos = appendLong(buf, pos, frac, tmp)
      pos = appendBytes(buf, pos, if ((i & 1L) == 0L) sAlpha else sGamma)
      pos = appendBytes(buf, pos, if ((i & 2L) == 0L) sBeta else sDelta)
      pos = appendLong(buf, pos, (i * 13L) % 500L, tmp)
      pos = appendBytes(buf, pos, sY)
      pos = appendLong(buf, pos, -((i * 7L) % 500L), tmp)
      pos = appendBytes(buf, pos, sEnd)
      i += 1L
    }
    buf(pos) = ']'.toByte
    pos += 1

    val p = new Parser(buf, pos)
    p.parseValue()

    println(s"RESULT=${p.objCount}:${p.strBytes}:${p.intSum}:${p.decSum}:${p.trueCount}")
  }
}
