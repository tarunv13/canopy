/* Jobs4Conservation: the sifting digest. One clock (GSAP), one driver: the reading line. */
(function () {
  var digest = document.getElementById("digest");
  if (!digest) return;
  var list = digest.querySelector("ol");
  var reader = digest.querySelector(".reader");
  var rows = Array.prototype.slice.call(list.children);
  var order = { kept: 0, low: 1, gated: 2, struck: 3 };
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var gsap = window.gsap;

  function sorted() {
    return rows.slice().sort(function (a, b) {
      var k = order[a.dataset.kind] - order[b.dataset.kind];
      return k || (+b.dataset.score || 0) - (+a.dataset.score || 0);
    });
  }
  function settleOrder() { sorted().forEach(function (r) { list.appendChild(r); }); }

  var seen = false;
  try { seen = sessionStorage.getItem("j4c-sifted") === "1"; sessionStorage.setItem("j4c-sifted", "1"); } catch (e) {}
  if (reduce || !gsap || seen) { settleOrder(); return; }

  // From here the page plays the sift. Reset every row to "unread".
  digest.classList.add("js");
  rows.forEach(function (r) {
    r.classList.remove("is-struck", "is-gated", "is-kept", "is-low");
    var s = document.createElement("span");
    s.className = "strike"; s.setAttribute("aria-hidden", "true");
    r.querySelector(".t").appendChild(s);
  });
  var style = document.createElement("style");
  style.textContent =
    ".digest.js .t::after{display:none}" +
    ".digest .strike{position:absolute;left:0;right:0;top:52%;height:1.5px;background:#59665D;transform:scaleX(0);transform-origin:left}" +
    ".digest.js li .score,.digest.js li .stamp{opacity:0}";
  document.head.appendChild(style);

  function rowY(r) { return r.offsetTop + list.offsetTop + r.offsetHeight - 3; }

  var ease = "power3.out";
  var tl = gsap.timeline({ paused: true, defaults: { ease: ease } });
  tl.set(reader, { opacity: 1, scaleX: 1, transformOrigin: "left", y: rowY(rows[0]) - rows[0].offsetHeight });

  rows.forEach(function (r, i) {
    var at = 0.1 + i * 0.06;
    var kind = r.dataset.kind;
    tl.to(reader, { y: rowY(r), duration: 0.06, ease: "none" }, at);
    if (kind === "struck") {
      tl.to(r.querySelector(".strike"), { scaleX: 1, duration: 0.35 }, at + 0.05)
        .to(r.querySelector(".t"), { color: "#5E6A62", duration: 0.3 }, at + 0.1)
        .add(function () { r.classList.add("is-struck"); }, at + 0.4);
    } else if (kind === "gated") {
      var st = r.querySelector(".stamp");
      tl.fromTo(st, { opacity: 0, scale: 1.25, rotate: -6 }, { opacity: 1, scale: 1, rotate: -2, duration: 0.32, ease: "back.out(2)" }, at + 0.05)
        .to(r.querySelector(".t"), { color: "#5E6A62", duration: 0.3 }, at + 0.1)
        .add(function () { r.classList.add("is-gated"); }, at + 0.4);
    } else {
      var sc = r.querySelector(".score"), bar = r.querySelector(".bar i");
      tl.to(sc, { opacity: 1, duration: 0.26 }, at + 0.05)
        .fromTo(bar, { scaleX: 0 }, { scaleX: 1, duration: 0.52 }, at + 0.05)
        .add(function () { r.classList.add(kind === "kept" ? "is-kept" : "is-low"); }, at + 0.3);
    }
  });

  // FLIP: the kept lines rise to the top, best first.
  tl.to(reader, { opacity: 0, duration: 0.2 }, "+=0.15");
  tl.add(function () {
    var first = rows.map(function (r) { return r.getBoundingClientRect().top; });
    settleOrder();
    rows.forEach(function (r, i) {
      var dy = first[i] - r.getBoundingClientRect().top;
      if (dy) gsap.fromTo(r, { y: dy }, { y: 0, duration: 0.55, ease: ease, delay: (order[r.dataset.kind]) * 0.04 });
    });
  }, "+=0.1");

  // Idle: the reading line glides over the kept lines while the digest is on screen.
  var kept = rows.filter(function (r) { return r.dataset.kind === "kept"; });
  var idle = gsap.timeline({ paused: true, repeat: -1, repeatDelay: 1.2 });
  kept.forEach(function (r, i) {
    idle.add(function () { gsap.set(reader, { y: rowY(r) - 1 }); }, i * 1.6)
        .fromTo(reader, { opacity: 0, scaleX: 0, transformOrigin: "left" }, { opacity: 0.55, scaleX: 1, duration: 0.6, ease: ease, immediateRender: false }, i * 1.6)
        .to(reader, { opacity: 0, duration: 0.5 }, i * 1.6 + 0.9);
  });

  var done = false;
  tl.eventCallback("onComplete", function () { done = true; if (visible) idle.play(); });
  var visible = true;
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (es) {
      visible = es[0].isIntersecting;
      if (!done) return;
      visible ? idle.play() : idle.pause();
    }).observe(digest);
  }
  var go = function () { setTimeout(function () { tl.play(); }, 200); };
  (document.fonts && document.fonts.ready) ? document.fonts.ready.then(go) : go();
})();
