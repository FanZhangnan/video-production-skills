# Signature Motion Recipes (`frame.`-Grade Product Launch Primitives)

9 production-grade HTML + CSS + SVG + GSAP motion primitives distilled from viral SaaS/App launch films. All recipes strictly follow HyperFrames' deterministic timeline contract (`tl.fromTo()`, no `repeat: -1`, no timers).

Use **3–5 of these recipes per film** so every scene flows organically out of the previous object instead of cutting like a slide deck.

---

## 1. Button-to-Card Morph（按钮形变卡片）
**Use case**: Opening CTA pill (`Open` / `开始创作`) clicked by cursor → smoothly morphs into the first product card/photo.
```js
// Click compress -> morph width/height/borderRadius into photo card
tl.to("#btn-box", { scale: 0.92, duration: 0.08, ease: "power2.in" }, 0.60);
tl.to("#btn-label", { opacity: 0, duration: 0.14 }, 0.65);
tl.to("#btn-box", {
  scale: 1,
  width: 340,
  height: 340,
  borderRadius: 32,
  duration: 0.55,
  ease: "expo.out",
}, 0.68);
tl.fromTo("#btn-photo", { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: 0.45, ease: "power2.out" }, 0.78);
```

## 2. Grid Burst & Bento Morph（九宫格爆发 + Bento 画廊重排）
**Use case**: Showcasing multi-photo / multi-template variety before zooming into one hero asset.
- Start 8 surrounding tiles at center (`x/y` offset toward center, `scale: 0.6, opacity: 0`) → burst outward with `stagger: 0.04, ease: "back.out(1.4)"`.
- Transition to Bento layout by tweening each tile's `x`, `y`, `scaleX`, `scaleY` (or precomputed rects) smoothly over `0.55s` with `expo.inOut`, then punch-in on the clicked tile (`scale: 2.8, ease: "power3.inOut"`).

## 3. Text-to-Liquid-Glass Pill Morph（文字形变液态玻璃滑块）
**Use case**: Dramatic feature callout (`Light` / `AI 调色` / `一键成片`) melting directly into an interactive glass control.
```css
.liquid-glass {
  background: linear-gradient(135deg, rgba(255,255,255,0.34), rgba(255,255,255,0.12));
  backdrop-filter: blur(20px) saturate(160%);
  border: 1.5px solid rgba(255,255,255,0.55);
  box-shadow: 0 20px 50px rgba(0,0,0,0.22), inset 0 1.5px 0 rgba(255,255,255,0.75);
}
```
```js
tl.to("#hero-word", { opacity: 0, scale: 0.82, duration: 0.28, ease: "power2.in" }, 0.90);
tl.fromTo("#glass-pill", { opacity: 0, width: 220, borderRadius: 999 }, { opacity: 1, width: 860, duration: 0.55, ease: "expo.out" }, 0.95);
```

## 4. Diagonal Clip-Path Wipe（滑块实时斜切对比）
**Use case**: Before/After photo enhancement, AI color grading, or raw-to-polished product showcase driven by a dragging cursor + slider thumb.
```js
// Overlay the "after" image directly on top of the "before" image
const wipe = { p: 0 };
const afterEl = document.getElementById("img-after");
tl.fromTo(wipe, { p: 0 }, {
  p: 1,
  duration: 1.1,
  ease: "power2.inOut",
  onUpdate: () => {
    const topX = Math.round(wipe.p * 125);
    const botX = Math.max(0, topX - 22); // 22% diagonal slant
    afterEl.style.clipPath = `polygon(0% 0%, ${topX}% 0%, ${botX}% 100%, 0% 100%)`;
  },
}, 1.40);
```

## 5. Lens Iris Zoom-Through（光圈穿屏转场）
**Use case**: Circular slider thumb, avatar, or brand dot expands to swallow the entire screen, seamlessly revealing the next world inside it.
```js
// Place next scene wrapper on top with clip-path: circle(0% at 50% 50%)
const iris = { r: 4 };
const nextWorld = document.getElementById("next-world");
tl.fromTo(iris, { r: 4 }, {
  r: 150,
  duration: 0.65,
  ease: "power3.inOut",
  onUpdate: () => {
    nextWorld.style.clipPath = `circle(${iris.r}% at 50% 50%)`;
  },
}, 2.60);
```

## 6. Full-Bleed Device Pull-Back（满屏拉远显真机）
**Use case**: Start full-bleed inside a mobile screen (e.g. Xiaohongshu feed / iOS lock screen) so the viewer is immersed, then pull back to reveal it's inside an iPhone beside a desktop app.
```js
// Device container starts zoomed 2.2x so bezels are completely outside the 1920x1080 viewport
tl.fromTo("#phone-camera",
  { scale: 2.2, x: 0, y: 0 },
  { scale: 1.0, x: -420, y: 0, duration: 0.85, ease: "expo.out" },
  1.20
);
```

## 7. Cross-Device Drag & Drop（跨设备拖拽穿越）
**Use case**: Showing seamless handoff between phone/social app and web SaaS dashboard (e.g. dragging a gym photo from phone into web editor, or dragging a video into Xiaohongshu queue).
```js
// Floating dragged thumbnail shares exact (x, y) motion with big vector cursor
tl.fromTo(["#drag-card", "#big-cursor"],
  { x: 360, y: 520, scale: 0.85, opacity: 0 },
  { opacity: 1, duration: 0.15 },
  2.20
);
tl.to(["#drag-card", "#big-cursor"],
  { x: 1180, y: 420, scale: 1.0, duration: 0.72, ease: "power3.inOut" },
  2.35
);
// Drop hit frame: snap into web dropzone + camera punch-in onto web window
tl.to("#drag-card", { scale: 0.96, duration: 0.12, ease: "back.out(2)" }, 3.07);
```

## 8. SVG Ring Progress → Checkmark → Real-World Reveal（环形进度 → 对勾 → 实景落地）
**Use case**: Showing AI generation / order / publishing completion morphing directly into the real physical or published result.
```js
// 1. SVG circle stroke-dashoffset progress (circumference = 2 * PI * r)
tl.fromTo("#ring-prog", { strokeDashoffset: 440 }, { strokeDashoffset: 0, duration: 0.95, ease: "power2.inOut" }, 0.2);
// 2. Crisp checkmark stroke draw
tl.fromTo("#check-path", { strokeDashoffset: 80 }, { strokeDashoffset: 0, duration: 0.35, ease: "expo.out" }, 1.15);
// 3. Circle morphs into rectangular frame on a real editorial background photo
tl.to("#status-circle", { borderRadius: 16, width: 520, height: 640, duration: 0.55, ease: "expo.out" }, 1.65);
```

## 9. Seamless Loop（首尾像素级无缝循环）
**Use case**: Social media auto-play promos (Xiaohongshu / Douyin / Website hero video) that replay infinitely without a jarring jump.
- **Rule**: Author the final `0.6s` of the outro so the brand mark / CTA button morphs into the **exact pixel coordinates, width, height, border-radius, and background color** of Frame 0 (`t = 0.00s`).
