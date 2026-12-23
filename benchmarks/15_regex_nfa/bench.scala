object Bench {
  private val OP_CHAR  = 0
  private val OP_RANGE = 1
  private val OP_ANY   = 2
  private val OP_SPLIT = 3
  private val OP_JMP   = 4
  private val OP_MATCH = 5

  private val PROG_OP: Array[Int] = Array(
    OP_SPLIT, OP_ANY, OP_JMP,
    OP_SPLIT, OP_CHAR, OP_CHAR, OP_CHAR, OP_JMP, OP_CHAR, OP_CHAR, OP_CHAR, OP_CHAR,
    OP_RANGE, OP_SPLIT,
    OP_CHAR,
    OP_RANGE, OP_SPLIT,
    OP_SPLIT, OP_CHAR, OP_CHAR, OP_JMP, OP_CHAR, OP_CHAR,
    OP_SPLIT, OP_RANGE, OP_JMP, OP_RANGE, OP_SPLIT,
    OP_MATCH
  )
  private val PROG_C1: Array[Byte] = Array(
    0, 0, 0,
    0, 'e', 'r', 'r', 0, 'w', 'a', 'r', 'n',
    '0', 0,
    ':',
    'a', 0,
    0, 'd', 'x', 0, 'v', 'k',
    0, '0', 0, 'a', 0,
    0
  )
  private val PROG_C2: Array[Byte] = Array(
    0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0,
    '9', 0,
    0,
    'z', 0,
    0, 0, 0, 0, 0, 0,
    0, '9', 0, 'f', 0,
    0
  )
  private val PROG_X: Array[Int] = Array(
    3, 0, 0,
    4, 0, 0, 0, 12, 0, 0, 0, 0,
    0, 12,
    0,
    0, 15,
    18, 0, 0, 23, 0, 0,
    24, 0, 27, 0, 23,
    0
  )
  private val PROG_Y: Array[Int] = Array(
    1, 0, 0,
    8, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 14,
    0,
    0, 17,
    21, 0, 0, 0, 0, 0,
    26, 0, 0, 0, 28,
    0
  )

  private val NUM_STATES = 29
  private val NUM_LINES = 400000
  private val LINE_LEN = 64

  private val stack = new Array[Int](64)
  private val curBuf = new Array[Int](NUM_STATES)
  private val nxtBuf = new Array[Int](NUM_STATES)
  private val visited = new Array[Int](NUM_STATES)
  private var gen: Int = 0

  private def addState(list: Array[Int], len0: Int, g: Int, pc: Int): Int = {
    var len = len0
    val stk = stack
    val vis = visited
    val ops = PROG_OP
    val px = PROG_X
    val py = PROG_Y
    var sp = 0
    stk(sp) = pc
    sp += 1
    while (sp > 0) {
      sp -= 1
      val s = stk(sp)
      if (vis(s) != g) {
        vis(s) = g
        val op = ops(s)
        if (op == OP_SPLIT) {
          stk(sp) = py(s); sp += 1
          stk(sp) = px(s); sp += 1
        } else if (op == OP_JMP) {
          stk(sp) = px(s); sp += 1
        } else {
          list(len) = s
          len += 1
        }
      }
    }
    len
  }

  private def nfaMatch(line: Array[Byte], len: Int): Boolean = {
    val cur = curBuf
    val nxt = nxtBuf
    val ops = PROG_OP
    val c1 = PROG_C1
    val c2 = PROG_C2

    gen += 1
    var curLen = addState(cur, 0, gen, 0)

    var i = 0
    while (i < len) {
      val ch = line(i)
      var nxtLen = 0
      gen += 1
      val g = gen
      var k = 0
      while (k < curLen) {
        val s = cur(k)
        val op = ops(s)
        if (op == OP_MATCH) {
          return true
        } else if (op == OP_CHAR) {
          if (ch == c1(s)) nxtLen = addState(nxt, nxtLen, g, s + 1)
        } else if (op == OP_RANGE) {
          if (ch >= c1(s) && ch <= c2(s)) nxtLen = addState(nxt, nxtLen, g, s + 1)
        } else if (op == OP_ANY) {
          nxtLen = addState(nxt, nxtLen, g, s + 1)
        }
        k += 1
      }
      curLen = nxtLen
      if (curLen == 0) return false
      k = 0
      while (k < curLen) {
        cur(k) = nxt(k)
        k += 1
      }
      i += 1
    }

    var k = 0
    while (k < curLen) {
      if (ops(cur(k)) == OP_MATCH) return true
      k += 1
    }
    false
  }

  private var rngState: Long = 0xCAFEBABE12345678L

  private def splitmix64(): Long = {
    rngState += 0x9E3779B97F4A7C15L
    var z = rngState
    z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L
    z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL
    z ^ (z >>> 31)
  }

  def main(args: Array[String]): Unit = {
    val line = new Array[Byte](LINE_LEN)
    val hex: Array[Byte] = Array(
      '0', '1', '2', '3', '4', '5', '6', '7',
      '8', '9', 'a', 'b', 'c', 'd', 'e', 'f'
    )

    var matches = 0L
    var checksum = 0xcbf29ce484222325L

    var idx = 0
    while (idx < NUM_LINES) {
      val r0 = splitmix64()
      val r1 = splitmix64()
      val idxL = idx.toLong
      var i = 0
      while (i < LINE_LEN) {
        val rem = java.lang.Long.remainderUnsigned(r0 + (i * 7).toLong + idxL, 26L).toInt
        line(i) = ('a' + rem).toByte
        i += 1
      }

      var pos = (r0 & 31L).toInt
      val kind = ((r0 >>> 8) & 7L).toInt
      if (kind < 5) {
        if ((kind & 1) == 0) {
          line(pos) = 'e'; pos += 1
          line(pos) = 'r'; pos += 1
          line(pos) = 'r'; pos += 1
        } else {
          line(pos) = 'w'; pos += 1
          line(pos) = 'a'; pos += 1
          line(pos) = 'r'; pos += 1
          line(pos) = 'n'; pos += 1
        }
        line(pos) = ('0' + java.lang.Long.remainderUnsigned(r1, 10L).toInt).toByte; pos += 1
        line(pos) = ('0' + java.lang.Long.remainderUnsigned(r1 >>> 4, 10L).toInt).toByte; pos += 1
        line(pos) = if (kind == 4) '_'.toByte else ':'.toByte; pos += 1
        line(pos) = 's'; pos += 1
        line(pos) = 'h'; pos += 1
        line(pos) = 'd'; pos += 1
        val sel = (r1 & 3L).toInt
        if (sel == 0) {
          line(pos) = 'd'; pos += 1; line(pos) = 'x'; pos += 1
        } else if (sel == 1) {
          line(pos) = 'v'; pos += 1; line(pos) = 'k'; pos += 1
        } else {
          line(pos) = 'g'; pos += 1; line(pos) = 'l'; pos += 1
        }
        line(pos) = hex(((r1 >>> 8) & 15L).toInt); pos += 1
        line(pos) = hex(((r1 >>> 12) & 15L).toInt); pos += 1
      }

      if (nfaMatch(line, LINE_LEN)) {
        matches += 1L
        checksum = (checksum ^ idxL) * 1099511628211L
      }
      idx += 1
    }

    println(s"RESULT=$matches:${java.lang.Long.toUnsignedString(checksum)}")
  }
}
