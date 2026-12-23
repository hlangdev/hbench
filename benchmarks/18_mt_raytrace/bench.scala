object Bench {
  private val WIDTH = 1024
  private val HEIGHT = 1024
  private val AA = 4
  private val THREADS = 16

  private val SCX = Array( 0.0, -2.1,  2.0, -0.8,  1.1, -1.2 )
  private val SCY = Array( 0.0, -0.2,  0.1,  1.2, -0.4, -0.55)
  private val SCZ = Array(-4.5, -5.2, -5.0, -6.2, -3.2, -3.4 )
  private val SR  = Array( 1.0,  0.8,  0.9,  0.7,  0.45, 0.35)
  private val SCR = Array(0.90, 0.20, 0.20, 0.95, 0.85, 0.25 )
  private val SCG = Array(0.25, 0.85, 0.45, 0.85, 0.30, 0.90 )
  private val SCB = Array(0.20, 0.30, 0.95, 0.20, 0.90, 0.90 )
  private val SREFL = Array(0.35, 0.25, 0.45, 0.30, 0.50, 0.40)

  private final class Hit {
    var t: Double = 0.0
    var nx: Double = 0.0
    var ny: Double = 0.0
    var nz: Double = 0.0
    var cr: Double = 0.0
    var cg: Double = 0.0
    var cb: Double = 0.0
    var refl: Double = 0.0
    var rx: Double = 0.0
    var ry: Double = 0.0
    var rz: Double = 0.0
  }

  private def intersectScene(
    rox: Double, roy: Double, roz: Double,
    rdx: Double, rdy: Double, rdz: Double,
    hit: Hit
  ): Boolean = {
    var bestT = 1e30
    var found = false

    var i = 0
    while (i < 6) {
      val ocx = rox - SCX(i)
      val ocy = roy - SCY(i)
      val ocz = roz - SCZ(i)
      val b = ocx * rdx + ocy * rdy + ocz * rdz
      val r = SR(i)
      val c = (ocx * ocx + ocy * ocy + ocz * ocz) - r * r
      val disc = b * b - c
      if (disc > 0.0) {
        val s = math.sqrt(disc)
        var t = -b - s
        if (t < 1e-4) t = -b + s
        if (t > 1e-4 && t < bestT) {
          bestT = t
          val px = rox + rdx * t
          val py = roy + rdy * t
          val pz = roz + rdz * t
          val invR = 1.0 / r
          hit.nx = (px - SCX(i)) * invR
          hit.ny = (py - SCY(i)) * invR
          hit.nz = (pz - SCZ(i)) * invR
          hit.cr = SCR(i)
          hit.cg = SCG(i)
          hit.cb = SCB(i)
          hit.refl = SREFL(i)
          found = true
        }
      }
      i += 1
    }

    if (rdy < -1e-6 || rdy > 1e-6) {
      val t = (-1.0 - roy) / rdy
      if (t > 1e-4 && t < bestT) {
        bestT = t
        val px = rox + rdx * t
        val pz = roz + rdz * t
        val cx = math.floor(px * 1.5).toInt
        val cz = math.floor(pz * 1.5).toInt
        val chk = (cx + cz) & 1
        hit.nx = 0.0
        hit.ny = 1.0
        hit.nz = 0.0
        if (chk != 0) {
          hit.cr = 0.85; hit.cg = 0.85; hit.cb = 0.85
        } else {
          hit.cr = 0.20; hit.cg = 0.22; hit.cb = 0.26
        }
        hit.refl = 0.20
        found = true
      }
    }

    hit.t = bestT
    found
  }

  private def inShadow(
    px: Double, py: Double, pz: Double,
    ldx: Double, ldy: Double, ldz: Double,
    maxD: Double
  ): Boolean = {
    var i = 0
    while (i < 6) {
      val ocx = px - SCX(i)
      val ocy = py - SCY(i)
      val ocz = pz - SCZ(i)
      val b = ocx * ldx + ocy * ldy + ocz * ldz
      val r = SR(i)
      val c = (ocx * ocx + ocy * ocy + ocz * ocz) - r * r
      val disc = b * b - c
      if (disc > 0.0) {
        val s = math.sqrt(disc)
        val t = -b - s
        if (t > 1e-4 && t < maxD) return true
      }
      i += 1
    }
    false
  }

  private def traceRay(
    ro0x: Double, ro0y: Double, ro0z: Double,
    rd0x: Double, rd0y: Double, rd0z: Double,
    hit: Hit
  ): Unit = {
    var rox = ro0x; var roy = ro0y; var roz = ro0z
    var rdx = rd0x; var rdy = rd0y; var rdz = rd0z
    var ax = 0.0; var ay = 0.0; var az = 0.0
    var weight = 1.0

    var bounce = 0
    while (bounce < 4) {
      if (!intersectScene(rox, roy, roz, rdx, rdy, rdz, hit)) {
        val sky = 0.5 * (rdy + 1.0)
        ax += (0.15 + 0.35 * sky) * weight
        ay += (0.25 + 0.45 * sky) * weight
        az += (0.45 + 0.50 * sky) * weight
        bounce = 4
      } else {
        val t = hit.t
        val nx = hit.nx; val ny = hit.ny; val nz = hit.nz
        val px = rox + rdx * t
        val py = roy + rdy * t
        val pz = roz + rdz * t

        val tlx = 4.0 - px
        val tly = 6.0 - py
        val tlz = -1.0 - pz
        val ldist = math.sqrt(tlx * tlx + tly * tly + tlz * tlz)
        val invLd = 1.0 / ldist
        val ldx = tlx * invLd
        val ldy = tly * invLd
        val ldz = tlz * invLd

        var diff = 0.0
        var spec = 0.0
        if (!inShadow(px + nx * 1e-4, py + ny * 1e-4, pz + nz * 1e-4, ldx, ldy, ldz, ldist)) {
          val ndl = nx * ldx + ny * ldy + nz * ldz
          if (ndl > 0.0) {
            diff = ndl
            val hx = ldx - rdx
            val hy = ldy - rdy
            val hz = ldz - rdz
            val invH = 1.0 / math.sqrt(hx * hx + hy * hy + hz * hz)
            val ndh = nx * (hx * invH) + ny * (hy * invH) + nz * (hz * invH)
            if (ndh > 0.0) {
              val p2 = ndh * ndh
              val p4 = p2 * p2
              val p8 = p4 * p4
              val p16 = p8 * p8
              spec = p16 * p16 * 0.6
            }
          }
        }

        val shade = 0.14 + 0.86 * diff
        val wLocal = weight * (1.0 - hit.refl)
        ax += (hit.cr * shade + spec) * wLocal
        ay += (hit.cg * shade + spec) * wLocal
        az += (hit.cb * shade + spec) * wLocal
        weight *= hit.refl
        if (weight < 0.01) {
          bounce = 4
        } else {
          val rdn2 = 2.0 * (rdx * nx + rdy * ny + rdz * nz)
          val nrx = rdx - nx * rdn2
          val nry = rdy - ny * rdn2
          val nrz = rdz - nz * rdn2
          val invNr = 1.0 / math.sqrt(nrx * nrx + nry * nry + nrz * nrz)
          rdx = nrx * invNr
          rdy = nry * invNr
          rdz = nrz * invNr
          rox = px + nx * 1e-4
          roy = py + ny * 1e-4
          roz = pz + nz * 1e-4
          bounce += 1
        }
      }
    }

    hit.rx = ax
    hit.ry = ay
    hit.rz = az
  }

  def main(args: Array[String]): Unit = {
    val rowR = new Array[Double](HEIGHT)
    val rowG = new Array[Double](HEIGHT)
    val rowB = new Array[Double](HEIGHT)
    val invAa = 1.0 / (AA * AA).toDouble

    val threads = new Array[Thread](THREADS)
    var t = 0
    while (t < THREADS) {
      val tid = t
      val th = new Thread(() => {
        val hit = new Hit
        var y = tid
        while (y < HEIGHT) {
          var rr = 0.0
          var rg = 0.0
          var rb = 0.0
          var x = 0
          while (x < WIDTH) {
            var pr = 0.0
            var pg = 0.0
            var pb = 0.0
            var sy = 0
            while (sy < AA) {
              val v = 1.0 - 2.0 * (y.toDouble + (sy.toDouble + 0.5) / AA.toDouble) / HEIGHT.toDouble
              var sx = 0
              while (sx < AA) {
                val u = 2.0 * (x.toDouble + (sx.toDouble + 0.5) / AA.toDouble) / WIDTH.toDouble - 1.0
                val inv = 1.0 / math.sqrt(u * u + v * v + (-1.6) * (-1.6))
                traceRay(0.0, 0.35, 1.2, u * inv, v * inv, -1.6 * inv, hit)
                val cx = hit.rx
                val cy = hit.ry
                val cz = hit.rz
                pr += (if (cx > 1.0) 1.0 else if (cx < 0.0) 0.0 else cx)
                pg += (if (cy > 1.0) 1.0 else if (cy < 0.0) 0.0 else cy)
                pb += (if (cz > 1.0) 1.0 else if (cz < 0.0) 0.0 else cz)
                sx += 1
              }
              sy += 1
            }
            rr += pr * invAa
            rg += pg * invAa
            rb += pb * invAa
            x += 1
          }
          rowR(y) = rr
          rowG(y) = rg
          rowB(y) = rb
          y += THREADS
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

    var sumR = 0.0
    var sumG = 0.0
    var sumB = 0.0
    var y = 0
    while (y < HEIGHT) {
      sumR += rowR(y)
      sumG += rowG(y)
      sumB += rowB(y)
      y += 1
    }

    val qr = (sumR * 100.0 + 0.5).toLong
    val qg = (sumG * 100.0 + 0.5).toLong
    val qb = (sumB * 100.0 + 0.5).toLong
    println(s"RESULT=$qr:$qg:$qb")
  }
}
