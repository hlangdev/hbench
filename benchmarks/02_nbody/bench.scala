object Bench {
  private val N = 5

  private def advance(
    px: Array[Double], py: Array[Double], pz: Array[Double],
    vx: Array[Double], vy: Array[Double], vz: Array[Double],
    mass: Array[Double], dt: Double
  ): Unit = {
    var i = 0
    while (i < N) {
      val bix = px(i)
      val biy = py(i)
      val biz = pz(i)
      var ivx = vx(i)
      var ivy = vy(i)
      var ivz = vz(i)
      val im = mass(i)
      var j = i + 1
      while (j < N) {
        val dx = bix - px(j)
        val dy = biy - py(j)
        val dz = biz - pz(j)
        val dist2 = dx * dx + dy * dy + dz * dz
        val dist = math.sqrt(dist2)
        val mag = dt / (dist2 * dist)
        val mj = mass(j) * mag
        val mi = im * mag
        ivx -= dx * mj
        ivy -= dy * mj
        ivz -= dz * mj
        vx(j) += dx * mi
        vy(j) += dy * mi
        vz(j) += dz * mi
        j += 1
      }
      vx(i) = ivx
      vy(i) = ivy
      vz(i) = ivz
      i += 1
    }
    var k = 0
    while (k < N) {
      px(k) += vx(k) * dt
      py(k) += vy(k) * dt
      pz(k) += vz(k) * dt
      k += 1
    }
  }

  private def energy(
    px: Array[Double], py: Array[Double], pz: Array[Double],
    vx: Array[Double], vy: Array[Double], vz: Array[Double],
    mass: Array[Double]
  ): Double = {
    var e = 0.0
    var i = 0
    while (i < N) {
      val ivx = vx(i)
      val ivy = vy(i)
      val ivz = vz(i)
      e += 0.5 * mass(i) * (ivx * ivx + ivy * ivy + ivz * ivz)
      var j = i + 1
      while (j < N) {
        val dx = px(i) - px(j)
        val dy = py(i) - py(j)
        val dz = pz(i) - pz(j)
        e -= (mass(i) * mass(j)) / math.sqrt(dx * dx + dy * dy + dz * dz)
        j += 1
      }
      i += 1
    }
    e
  }

  def main(args: Array[String]): Unit = {
    val pi = 3.141592653589793
    val solar = 4.0 * pi * pi
    val days = 365.24

    val px = Array(
      0.0,
      4.8414314424647209,
      8.34336671824457987,
      12.894369562139131,
      15.3796971148509165
    )
    val py = Array(
      0.0,
      -1.16032004402742839,
      4.12479856412430479,
      -15.1111514016986312,
      -25.9193146099879641
    )
    val pz = Array(
      0.0,
      -0.103622044471123109,
      -0.403523417114321381,
      -0.223307578892655734,
      0.179258772950371181
    )
    val vx = Array(
      0.0,
      0.00166007664274403694 * days,
      -0.00276742510726862411 * days,
      0.00296460137564761618 * days,
      0.00268067772490389322 * days
    )
    val vy = Array(
      0.0,
      0.00769901118419740425 * days,
      0.00499852801234917238 * days,
      0.0023784717395948095 * days,
      0.00162824170038242295 * days
    )
    val vz = Array(
      0.0,
      -0.0000690460016972063023 * days,
      0.0000230417297573763929 * days,
      -0.0000296589568540237556 * days,
      -0.000095159225451971587 * days
    )
    val mass = Array(
      solar,
      0.000954791938424326609 * solar,
      0.000285885980666130812 * solar,
      0.0000436624404335156298 * solar,
      0.0000515138902046611451 * solar
    )

    var ppx = 0.0
    var ppy = 0.0
    var ppz = 0.0
    var i = 0
    while (i < N) {
      ppx += vx(i) * mass(i)
      ppy += vy(i) * mass(i)
      ppz += vz(i) * mass(i)
      i += 1
    }
    vx(0) = -ppx / solar
    vy(0) = -ppy / solar
    vz(0) = -ppz / solar

    var step = 0
    while (step < 20000000) {
      advance(px, py, pz, vx, vy, vz, mass, 0.01)
      step += 1
    }

    val e = energy(px, py, pz, vx, vy, vz, mass)
    val scaled = (e * 1000000000.0 + (if (e < 0.0) -0.5 else 0.5)).toLong
    println(s"RESULT=$scaled")
  }
}
