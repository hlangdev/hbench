interface ShutterState {
  dir: "forward" | "backward" | "drill-in" | "drill-out";
  color: string;
  label: string;
  t: number;
}

const SHUTTER_KEY = "lb_shutter_v1";
const MOTION_KEY = "langbench_motion_paused";
const NAV_ORDER = ["/", "/memory/", "/conciseness/", "/workloads/", "/archive/", "/methodology/", "/submit/"];

const PAGE_LABELS: Record<string, string> = {
  "/": "SPEED",
  "/memory/": "MEMORY",
  "/conciseness/": "CONCISENESS",
  "/workloads/": "WORKLOADS",
  "/archive/": "ARCHIVE",
  "/methodology/": "METHODOLOGY",
  "/submit/": "SUBMIT",
};

const PAGE_COLORS: Record<string, [string, string]> = {
  "/": ["#2563eb", "#38bdf8"],
  "/memory/": ["#0d9488", "#34d399"],
  "/conciseness/": ["#7c3aed", "#c084fc"],
  "/workloads/": ["#0284c7", "#22d3ee"],
  "/archive/": ["#d97706", "#fbbf24"],
  "/methodology/": ["#4f46e5", "#60a5fa"],
  "/submit/": ["#db2777", "#f472b6"],
};

function normPath(p: string): string {
  return p.endsWith("/") ? p : `${p}/`;
}

function isDetailPath(p: string): boolean {
  return p.startsWith("/languages/") || (p.startsWith("/workloads/") && p !== "/workloads/");
}

function isMotionDisabled(): boolean {
  return (
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
    document.documentElement.classList.contains("motion-paused")
  );
}

function parseHexVec3(hex: string): [number, number, number] {
  const clean = hex.trim().replace("#", "");
  if (clean.length === 3) {
    return [
      (parseInt(clean[0] + clean[0], 16) || 37) / 255,
      (parseInt(clean[1] + clean[1], 16) || 99) / 255,
      (parseInt(clean[2] + clean[2], 16) || 235) / 255,
    ];
  }
  if (clean.length >= 6) {
    return [
      (parseInt(clean.slice(0, 2), 16) || 37) / 255,
      (parseInt(clean.slice(2, 4), 16) || 99) / 255,
      (parseInt(clean.slice(4, 6), 16) || 235) / 255,
    ];
  }
  return [0.15, 0.39, 0.92];
}

const VERT_SRC = `
attribute vec2 a_pos;
void main() {
  gl_Position = vec4(a_pos, 0.0, 1.0);
}
`;

const FRAG_SRC = `
precision highp float;

uniform vec2 u_res;
uniform float u_time;
uniform vec2 u_mouse;
uniform float u_scroll;
uniform float u_pulse;
uniform vec3 u_accent;
uniform vec3 u_accent2;
uniform float u_dark;

float hash21(vec2 p) {
  p = fract(p * vec2(234.34, 435.345));
  p += dot(p, p + 34.23);
  return fract(p.x * p.y);
}

float waveHeight(float x, float t, float freq, float phase, float amp, float mouseX, float mouseLift) {
  float w = sin(x * freq + t + phase) * amp
          + sin(x * freq * 1.92 - t * 0.72 + phase * 1.7) * (amp * 0.42)
          + cos(x * freq * 0.54 + t * 0.46 - phase) * (amp * 0.35);
  float d = x - mouseX;
  w += exp(-d * d * 7.5) * mouseLift;
  return w;
}

float ribbonLayer(vec2 uv, float yBase, float freq, float phase, float amp, float t, float mouseX, float mouseLift, float thickness) {
  float y = yBase + waveHeight(uv.x, t, freq, phase, amp, mouseX, mouseLift);
  float d = uv.y - y;
  float edge = exp(-abs(d) * (155.0 / thickness));
  float silk = smoothstep(-thickness * 0.22, 0.0, d) * exp(-max(d, 0.0) * (11.0 / thickness));
  float under = smoothstep(thickness * 0.26, 0.0, -d) * exp(-max(-d, 0.0) * (16.0 / thickness)) * 0.48;
  return edge * 0.72 + silk * 0.55 + under;
}

float bokehField(vec2 uv, float aspect, float t, vec2 mouse, float scale, float speed) {
  vec2 p = vec2(uv.x * aspect, uv.y) * scale;
  p.x += (mouse.x - 0.5) * 0.45;
  p.y -= t * speed;
  vec2 gv = fract(p) - 0.5;
  vec2 id = floor(p);
  float rnd = hash21(id);
  if (rnd < 0.78) return 0.0;
  float rnd2 = hash21(id + 19.7);
  vec2 offs = vec2(sin(t * (0.4 + rnd) + rnd2 * 6.2831) * 0.26, cos(t * 0.35 + rnd * 6.2831) * 0.22);
  float dist = length(gv - offs);
  float size = 0.055 + 0.085 * fract(rnd * 13.7);
  float twinkle = 0.45 + 0.55 * sin(t * (1.4 + rnd2 * 2.4) + rnd * 12.0);
  return smoothstep(size, size * 0.15, dist) * twinkle * (0.4 + 0.6 * rnd2);
}

void main() {
  vec2 uv = gl_FragCoord.xy / u_res;
  float aspect = u_res.x / max(u_res.y, 1.0);
  float t = u_time * 0.52;
  float mx = u_mouse.x;
  float my = (u_mouse.y - 0.5) * 0.12;
  float sc = u_scroll * 0.16;

  vec3 darkTop = mix(vec3(0.012, 0.020, 0.052), u_accent * 0.14, 0.30);
  vec3 darkMid = mix(vec3(0.018, 0.042, 0.105), u_accent * 0.22, 0.34);
  vec3 darkBot = vec3(0.008, 0.013, 0.032);

  vec3 lightTop = mix(vec3(0.952, 0.964, 0.988), u_accent * 0.09 + vec3(0.90), 0.28);
  vec3 lightMid = mix(vec3(0.922, 0.946, 0.986), u_accent2 * 0.12 + vec3(0.87), 0.26);
  vec3 lightBot = vec3(0.968, 0.976, 0.994);

  float gradCurve = smoothstep(0.0, 0.58, uv.y) * (1.0 - smoothstep(0.58, 1.0, uv.y) * 0.45);
  vec3 bgDark = mix(darkBot, mix(darkTop, darkMid, gradCurve), smoothstep(0.0, 0.95, uv.y));
  vec3 bgLight = mix(lightBot, mix(lightTop, lightMid, gradCurve), smoothstep(0.0, 0.95, uv.y));

  vec2 hOff = (uv - vec2(0.5 + (mx - 0.5) * 0.2, 0.42 + my * 0.4)) * vec2(aspect * 0.65, 1.0);
  float radialHalo = exp(-dot(hOff, hOff) * 2.4);
  bgDark += mix(u_accent, u_accent2, 0.45) * radialHalo * 0.12;
  bgLight = mix(bgLight, mix(u_accent2, vec3(1.0), 0.78), radialHalo * 0.14);

  float pulseBoost = u_pulse > 0.0 ? exp(-u_pulse * 1.8) * 0.05 * sin(uv.x * 10.0 - u_pulse * 9.0) : 0.0;

  float r1 = ribbonLayer(uv, 0.46 - sc * 0.12, 3.1, 0.2, 0.075, t * 0.85, mx, my * 0.50 + pulseBoost, 1.25);
  float r2 = ribbonLayer(uv, 0.39 - sc * 0.09, 2.5, 1.9, 0.085, -t * 0.68, mx, my * 0.72 - pulseBoost, 1.08);
  float r3 = ribbonLayer(uv, 0.32 - sc * 0.06, 3.8, 3.6, 0.064, t * 1.05, mx, my * 0.88 + pulseBoost * 1.1, 0.88);
  float r4 = ribbonLayer(uv, 0.24 - sc * 0.03, 2.1, 5.1, 0.058, -t * 0.52, mx, my * 0.42, 1.38);

  vec3 silk1Dark = mix(u_accent, u_accent2, 0.35);
  vec3 silk2Dark = mix(u_accent2, vec3(0.70, 0.88, 1.0), 0.32);
  vec3 silk3Dark = mix(u_accent, vec3(0.85, 0.94, 1.0), 0.42);

  vec3 waveDark = silk1Dark * r4 * 0.15
                + silk1Dark * r1 * 0.20
                + silk2Dark * r2 * 0.22
                + silk3Dark * r3 * 0.24;
  waveDark = waveDark / (1.0 + waveDark * 1.6);
  vec3 colDark = bgDark + waveDark;

  vec3 colLight = bgLight;
  colLight = mix(colLight, mix(u_accent, vec3(1.0), 0.62), clamp(r4 * 0.20 + r1 * 0.22, 0.0, 0.34));
  colLight = mix(colLight, mix(u_accent2, vec3(1.0), 0.56), clamp(r2 * 0.22 + r3 * 0.18, 0.0, 0.32));

  float dustNear = bokehField(uv, aspect, u_time * 0.32, u_mouse, 8.5, 0.15);
  float dustFar = bokehField(uv + vec2(0.37, 0.19), aspect, u_time * 0.24, u_mouse, 14.0, 0.09);
  float dust = dustNear * 0.72 + dustFar * 0.44;

  vec3 dustColDark = mix(vec3(0.78, 0.90, 1.0), u_accent2, 0.38);
  vec3 dustColLight = mix(u_accent, vec3(1.0), 0.55);
  colDark += dustColDark * dust * 0.28;
  colLight = mix(colLight, dustColLight, clamp(dust * 0.16, 0.0, 0.22));

  vec3 col = mix(colLight, colDark, u_dark);
  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
`;

function initShaderBackdrop(): { kick: () => void; pause: () => void } {
  const canvas = document.getElementById("bg-stage");
  if (!(canvas instanceof HTMLCanvasElement)) return { kick: () => {}, pause: () => {} };

  const gl = canvas.getContext("webgl", {
    alpha: false,
    antialias: false,
    depth: false,
    stencil: false,
    powerPreference: "high-performance",
  });
  if (!gl) return { kick: () => {}, pause: () => {} };

  const compile = (type: number, src: string): WebGLShader | null => {
    const sh = gl.createShader(type);
    if (!sh) return null;
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      gl.deleteShader(sh);
      return null;
    }
    return sh;
  };

  const vs = compile(gl.VERTEX_SHADER, VERT_SRC);
  const fs = compile(gl.FRAGMENT_SHADER, FRAG_SRC);
  if (!vs || !fs) return { kick: () => {}, pause: () => {} };

  const prog = gl.createProgram();
  if (!prog) return { kick: () => {}, pause: () => {} };
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return { kick: () => {}, pause: () => {} };
  gl.useProgram(prog);

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const locPos = gl.getAttribLocation(prog, "a_pos");
  gl.enableVertexAttribArray(locPos);
  gl.vertexAttribPointer(locPos, 2, gl.FLOAT, false, 0, 0);

  const uRes = gl.getUniformLocation(prog, "u_res");
  const uTime = gl.getUniformLocation(prog, "u_time");
  const uMouse = gl.getUniformLocation(prog, "u_mouse");
  const uScroll = gl.getUniformLocation(prog, "u_scroll");
  const uPulse = gl.getUniformLocation(prog, "u_pulse");
  const uAccent = gl.getUniformLocation(prog, "u_accent");
  const uAccent2 = gl.getUniformLocation(prog, "u_accent2");
  const uDark = gl.getUniformLocation(prog, "u_dark");

  const langTheme = document.documentElement.style.getPropertyValue("--lang-theme").trim();
  const pagePair = PAGE_COLORS[normPath(location.pathname)] || ["#2563eb", "#38bdf8"];
  const c1 = parseHexVec3(langTheme || pagePair[0]);
  const c2 = langTheme
    ? [Math.min(1, c1[0] * 0.55 + 0.35), Math.min(1, c1[1] * 0.65 + 0.35), Math.min(1, c1[2] * 0.65 + 0.4)]
    : parseHexVec3(pagePair[1]);

  let w = 1;
  let h = 1;
  const resize = () => {
    const scale = Math.min(window.devicePixelRatio || 1, 1.5);
    w = Math.max(1, Math.floor(window.innerWidth * scale));
    h = Math.max(1, Math.floor(window.innerHeight * scale));
    canvas.width = w;
    canvas.height = h;
    gl.viewport(0, 0, w, h);
  };
  resize();
  window.addEventListener("resize", resize, { passive: true });

  const targetMouse = { x: 0.5, y: 0.5 };
  const smoothMouse = { x: 0.5, y: 0.5 };
  let scrollTarget = window.scrollY / Math.max(1, window.innerHeight);
  let scrollSmooth = scrollTarget;
  let pulseBorn = -10;
  let manuallyPaused = false;

  window.addEventListener("pointermove", (ev) => {
    targetMouse.x = ev.clientX / Math.max(1, window.innerWidth);
    targetMouse.y = 1.0 - ev.clientY / Math.max(1, window.innerHeight);
  }, { passive: true });

  window.addEventListener("pointerdown", () => {
    if (!isMotionDisabled()) pulseBorn = performance.now() * 0.001;
  }, { passive: true });

  window.addEventListener("scroll", () => {
    scrollTarget = window.scrollY / Math.max(1, window.innerHeight);
  }, { passive: true });

  const isDark = () => {
    const c = (document.querySelector('meta[name="color-scheme"]') as HTMLMetaElement | null)?.content;
    if (c === "dark") return true;
    if (c === "light") return false;
    return window.matchMedia("(prefers-color-scheme: dark)").matches;
  };

  let darkSmooth = isDark() ? 1 : 0;
  let rafId = 0;
  const tStart = performance.now() * 0.001;

  const draw = (nowMs: number) => {
    const paused = manuallyPaused || isMotionDisabled() || document.hidden;
    const now = nowMs * 0.001;
    const elapsed = paused ? 2.4 : now - tStart;

    smoothMouse.x += (targetMouse.x - smoothMouse.x) * 0.055;
    smoothMouse.y += (targetMouse.y - smoothMouse.y) * 0.055;
    scrollSmooth += (scrollTarget - scrollSmooth) * 0.08;
    darkSmooth += ((isDark() ? 1 : 0) - darkSmooth) * 0.16;

    gl.uniform2f(uRes, w, h);
    gl.uniform1f(uTime, elapsed);
    gl.uniform2f(uMouse, smoothMouse.x, smoothMouse.y);
    gl.uniform1f(uScroll, scrollSmooth);
    gl.uniform1f(uPulse, pulseBorn > 0 ? now - pulseBorn : -1);
    gl.uniform3f(uAccent, c1[0], c1[1], c1[2]);
    gl.uniform3f(uAccent2, c2[0], c2[1], c2[2]);
    gl.uniform1f(uDark, darkSmooth);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    if (!paused) {
      rafId = requestAnimationFrame(draw);
    }
  };

  const kick = () => {
    manuallyPaused = false;
    cancelAnimationFrame(rafId);
    rafId = requestAnimationFrame(draw);
  };

  const pause = () => {
    manuallyPaused = true;
    cancelAnimationFrame(rafId);
  };

  kick();
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && !manuallyPaused) kick();
  });

  return { kick, pause };
}

function initPrismShutter(pauseBackdrop: () => void): void {
  const shutter = document.getElementById("page-shutter");
  const stampEl = document.getElementById("shutter-stamp");
  if (!shutter || !stampEl) return;

  const langMapEl = document.getElementById("lb-lang-meta");
  let langColors: Record<string, { name: string; color: string }> = {};
  if (langMapEl?.textContent) {
    try {
      langColors = JSON.parse(langMapEl.textContent);
    } catch (_) {}
  }

  const prefetched = new Set<string>();
  const warmUrl = (href: string) => {
    if (prefetched.has(href)) return;
    prefetched.add(href);
    const link = document.createElement("link");
    link.rel = "prefetch";
    link.href = href;
    document.head.appendChild(link);
  };

  document.addEventListener("pointerenter", (ev) => {
    const a = (ev.target as Element | null)?.closest?.("a[href]") as HTMLAnchorElement | null;
    if (!a || a.target === "_blank") return;
    try {
      const u = new URL(a.href, location.origin);
      if (u.origin === location.origin && u.pathname !== location.pathname) warmUrl(u.href);
    } catch (_) {}
  }, true);

  const resetShutter = () => {
    shutter.classList.remove("is-entering", "is-leaving", "is-locked");
    document.documentElement.classList.remove("shutter-locked");
  };

  const resolveDestination = (destPath: string) => {
    const p = normPath(destPath);
    if (PAGE_LABELS[p]) {
      return { label: PAGE_LABELS[p], color: PAGE_COLORS[p][0] };
    }
    const langMatch = p.match(/^\/languages\/([^/]+)\/$/);
    if (langMatch) {
      const info = langColors[langMatch[1]];
      return {
        label: (info?.name || langMatch[1]).toUpperCase(),
        color: info?.color || "#2563eb",
      };
    }
    const wlMatch = p.match(/^\/workloads\/([^/]+)\/$/);
    if (wlMatch) {
      return {
        label: wlMatch[1].replace(/_/g, " ").toUpperCase(),
        color: "#06b6d4",
      };
    }
    return { label: "LANGBENCH", color: "#2563eb" };
  };

  const computeDir = (fromPath: string, toPath: string): ShutterState["dir"] => {
    const a = normPath(fromPath);
    const b = normPath(toPath);
    if (!isDetailPath(a) && isDetailPath(b)) return "drill-in";
    if (isDetailPath(a) && !isDetailPath(b)) return "drill-out";
    const ia = NAV_ORDER.indexOf(a);
    const ib = NAV_ORDER.indexOf(b);
    if (ia !== -1 && ib !== -1) return ib >= ia ? "forward" : "backward";
    return "forward";
  };

  const playReveal = () => {
    let raw: string | null = null;
    try {
      raw = sessionStorage.getItem(SHUTTER_KEY);
      sessionStorage.removeItem(SHUTTER_KEY);
    } catch (_) {}

    if (!raw || isMotionDisabled()) {
      resetShutter();
      return;
    }

    try {
      const st = JSON.parse(raw) as ShutterState;
      if (Date.now() - st.t > 3500) {
        resetShutter();
        return;
      }
      shutter.dataset.dir = st.dir;
      shutter.style.setProperty("--shutter-accent", st.color);
      stampEl.textContent = st.label;
      shutter.classList.add("is-locked");

      requestAnimationFrame(() => {
        document.documentElement.classList.remove("shutter-locked");
        shutter.classList.remove("is-locked");
        shutter.classList.add("is-leaving");
        document.querySelector("main.page")?.classList.add("page-warp-in");
        window.setTimeout(() => {
          shutter.classList.remove("is-leaving");
          document.querySelector("main.page")?.classList.remove("page-warp-in");
        }, 430);
      });
    } catch (_) {
      resetShutter();
    }
  };

  playReveal();

  window.addEventListener("pageshow", (ev) => {
    if (ev.persisted) resetShutter();
  });

  let navigating = false;
  document.addEventListener("click", (ev) => {
    if (navigating || ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) {
      return;
    }
    const anchor = (ev.target as Element | null)?.closest?.("a[href]") as HTMLAnchorElement | null;
    if (!anchor || anchor.target === "_blank" || anchor.hasAttribute("download")) return;

    let dest: URL;
    try {
      dest = new URL(anchor.href, location.origin);
    } catch (_) {
      return;
    }
    if (dest.origin !== location.origin) return;
    if (normPath(dest.pathname) === normPath(location.pathname) && dest.search === location.search) return;
    if (isMotionDisabled()) return;

    ev.preventDefault();
    navigating = true;
    pauseBackdrop();

    const dir = computeDir(location.pathname, dest.pathname);
    const meta = resolveDestination(dest.pathname);
    shutter.dataset.dir = dir;
    shutter.style.setProperty("--shutter-accent", meta.color);
    stampEl.textContent = meta.label;

    try {
      sessionStorage.setItem(SHUTTER_KEY, JSON.stringify({
        dir,
        color: meta.color,
        label: meta.label,
        t: Date.now(),
      } satisfies ShutterState));
    } catch (_) {}

    shutter.classList.remove("is-leaving", "is-locked");
    shutter.classList.add("is-entering");
    document.querySelector("main.page")?.classList.add("page-warp-out");

    window.setTimeout(() => {
      window.location.href = dest.href;
    }, 220);
  });
}

function initCardTilt(): void {
  let tiltedCard: HTMLElement | null = null;
  const resetTilt = (card: HTMLElement | null) => {
    if (!card) return;
    card.style.removeProperty("--tilt-x");
    card.style.removeProperty("--tilt-y");
  };

  document.addEventListener("pointermove", (ev) => {
    if (isMotionDisabled()) return;
    const card = (ev.target as Element | null)?.closest?.(
      ".quick-card, .workload-card, .podium-card, .kpi-tile"
    ) as HTMLElement | null;
    if (tiltedCard && tiltedCard !== card) {
      resetTilt(tiltedCard);
      tiltedCard = null;
    }
    if (!card) return;
    tiltedCard = card;
    const r = card.getBoundingClientRect();
    const px = ev.clientX - r.left;
    const py = ev.clientY - r.top;
    card.style.setProperty("--mx", `${px.toFixed(1)}px`);
    card.style.setProperty("--my", `${py.toFixed(1)}px`);
    const nx = px / Math.max(1, r.width) - 0.5;
    const ny = py / Math.max(1, r.height) - 0.5;
    card.style.setProperty("--tilt-x", `${(-ny * 7.5).toFixed(2)}deg`);
    card.style.setProperty("--tilt-y", `${(nx * 7.5).toFixed(2)}deg`);
  }, { passive: true });

  document.addEventListener("pointerleave", () => {
    resetTilt(tiltedCard);
    tiltedCard = null;
  }, true);
}

function initChromeControls(backdrop: { kick: () => void; pause: () => void }): void {
  const btn = document.getElementById("theme-toggle");
  const meta = document.querySelector('meta[name="color-scheme"]') as HTMLMetaElement | null;
  const mq = window.matchMedia("(prefers-color-scheme: dark)");
  const THEME_KEY = "langbench_color_scheme";

  if (btn && meta) {
    const applyTheme = (next: string, sys: string) => {
      if (next !== sys) {
        try { localStorage.setItem(THEME_KEY, next); } catch (_) {}
        meta.content = next;
      } else {
        try { localStorage.removeItem(THEME_KEY); } catch (_) {}
        meta.content = "light dark";
      }
      backdrop.kick();
    };

    btn.addEventListener("click", (ev) => {
      let saved: string | null = null;
      try { saved = localStorage.getItem(THEME_KEY); } catch (_) {}
      const sys = mq.matches ? "dark" : "light";
      const cur = saved === "light" || saved === "dark" ? saved : sys;
      const next = cur === "dark" ? "light" : "dark";
      const doc = document as Document & { startViewTransition?: (arg: unknown) => { finished: Promise<void> } };
      if (!isMotionDisabled() && typeof doc.startViewTransition === "function") {
        const r = btn.getBoundingClientRect();
        const x = ev.clientX || r.left + r.width / 2;
        const y = ev.clientY || r.top + r.height / 2;
        document.documentElement.style.setProperty("--vt-x", `${x.toFixed(1)}px`);
        document.documentElement.style.setProperty("--vt-y", `${y.toFixed(1)}px`);
        doc.startViewTransition({
          update: () => applyTheme(next, sys),
          types: ["theme-ripple"],
        }).finished.catch(() => {});
      } else {
        applyTheme(next, sys);
      }
    });
  }

  const motionBtn = document.getElementById("ambient-motion-toggle");
  const applyMotionState = (paused: boolean) => {
    document.documentElement.classList.toggle("motion-paused", paused);
    if (motionBtn) motionBtn.textContent = paused ? "Resume motion" : "Pause motion";
    if (paused) backdrop.pause();
    else backdrop.kick();
  };
  try {
    if (localStorage.getItem(MOTION_KEY) === "1") applyMotionState(true);
  } catch (_) {}
  motionBtn?.addEventListener("click", () => {
    const next = !document.documentElement.classList.contains("motion-paused");
    applyMotionState(next);
    try { localStorage.setItem(MOTION_KEY, next ? "1" : "0"); } catch (_) {}
  });

  const prog = document.getElementById("scroll-progress");
  if (prog && !CSS.supports("animation-timeline", "scroll()")) {
    const onScroll = () => {
      const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      prog.style.transform = `scaleX(${Math.min(1, Math.max(0, window.scrollY / max))})`;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }
}

const backdrop = initShaderBackdrop();
initPrismShutter(backdrop.pause);
initCardTilt();
initChromeControls(backdrop);
