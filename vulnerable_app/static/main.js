// ── Floating glitch characters (replaces cookie emojis) ─────────────────────
const GLYPHS = ["🍪", "0x", "//", ";;", "' OR", "--", "1=1", "/*", "*/", "%27"];

for (let i = 0; i < 12; i++) {
  const el = document.createElement("div");
  el.className = "float-glyph";
  el.textContent = GLYPHS[Math.floor(Math.random() * GLYPHS.length)];
  el.style.cssText = `
    position: fixed;
    left: ${Math.random() * 100}%;
    top: ${Math.random() * 100}%;
    font-family: 'Share Tech Mono', monospace;
    font-size: ${10 + Math.random() * 10}px;
    color: rgba(0,255,136,${0.04 + Math.random() * 0.08});
    pointer-events: none;
    user-select: none;
    z-index: 0;
    animation: floatDrift ${6 + Math.random() * 8}s ease-in-out infinite alternate;
    animation-delay: ${Math.random() * 4}s;
  `;
  document.body.appendChild(el);
}

// inject the float keyframes once
if (!document.getElementById("glyph-style")) {
  const s = document.createElement("style");
  s.id = "glyph-style";
  s.textContent = `
    @keyframes floatDrift {
      from { transform: translateY(0px) rotate(-2deg); }
      to   { transform: translateY(-28px) rotate(2deg); }
    }
  `;
  document.head.appendChild(s);
}

// ── Toast ────────────────────────────────────────────────────────────────────
function showToast(msg, type = "info") {
  const colours = {
    info:    { bg: "rgba(0,255,136,0.12)", border: "#00cc66", text: "#00ff88" },
    error:   { bg: "rgba(255,60,60,0.12)",  border: "#ff3c3c", text: "#ff3c3c" },
    warning: { bg: "rgba(255,183,0,0.12)",  border: "#ffb700", text: "#ffb700" },
  };
  const c = colours[type] || colours.info;

  const div = document.createElement("div");
  div.textContent = msg;
  div.style.cssText = `
    position: fixed;
    bottom: 24px;
    left: 50%;
    transform: translateX(-50%);
    background: ${c.bg};
    border: 1px solid ${c.border};
    color: ${c.text};
    padding: 10px 20px;
    border-radius: 3px;
    font-family: 'Share Tech Mono', monospace;
    font-size: .82rem;
    letter-spacing: .04em;
    z-index: 9999;
    opacity: 1;
    transition: opacity .35s;
    backdrop-filter: blur(4px);
    white-space: nowrap;
  `;
  document.body.appendChild(div);
  setTimeout(() => { div.style.opacity = "0"; }, 2000);
  setTimeout(() => div.remove(), 2400);
}

// ── Typewriter effect for .title elements ────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".title").forEach(el => {
    // preserve the cursor span if present
    const cursor = el.querySelector(".cursor");
    const raw = el.textContent.trim();
    el.textContent = "";
    if (cursor) el.appendChild(cursor);

    let i = 0;
    const interval = setInterval(() => {
      el.insertBefore(document.createTextNode(raw[i]), cursor || null);
      i++;
      if (i >= raw.length) clearInterval(interval);
    }, 38);
  });

  // ── Reveal cards with stagger ──────────────────────────────────────────────
  document.querySelectorAll(".card, .terminal, .vuln-list, .code-block").forEach((el, idx) => {
    el.style.opacity = "0";
    el.style.transform = "translateY(12px)";
    el.style.transition = `opacity .4s ease, transform .4s ease`;
    el.style.transitionDelay = `${idx * 80}ms`;
    requestAnimationFrame(() => {
      el.style.opacity = "";
      el.style.transform = "";
    });
  });

  // ── Cookie readout toast on profile page ──────────────────────────────────
  if (window.location.pathname === "/profile") {
    const cookie = document.cookie;
    if (cookie) {
      setTimeout(() => showToast(`📖 JS read: ${cookie}`, "warning"), 800);
    } else {
      setTimeout(() => showToast("No cookie found — try logging in first", "error"), 800);
    }
    // Also log loudly for the demo
    console.log(
      "%c[Cookie Carnival] HttpOnly is OFF — document.cookie =",
      "color:#00ff88;font-weight:bold;font-size:13px",
      document.cookie
    );
  }

  // ── Highlight the live SQL query block if present ────────────────────────
  const queryBlock = document.querySelector(".code-block");
  if (queryBlock && queryBlock.textContent.includes("SELECT")) {
    queryBlock.style.color = "#ff3c3c";
    queryBlock.style.borderColor = "#ff3c3c";
    setTimeout(() => showToast("⚠ Raw SQL leaked to page!", "error"), 600);
  }
});