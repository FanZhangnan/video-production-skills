# Playwright 30fps 锁步实录与双视窗构图要点

## 1. 为什么必须用 RAF 锁步录屏

直接用系统录屏或普通 `page.screenshot` 轮询会遇到两大致命问题：
1. 浏览器截图耗时（20–60ms/帧）会拖慢游戏 `requestAnimationFrame`，导致画面掉帧、倒计时与音画不同步。
2. 随机巡逻/刷单的游戏无法在 HyperFrames 合成内实时运行，必须先录成固定 30.000fps 的确定性 MP4 素材。

## 2. 零漂移锁步拦截模板（`addInitScript`）

必须在 `page.goto()` 之前注入拦截，接管 `window.requestAnimationFrame` 与 `performance.now()`，并在开启锁步瞬间把尚未触发的原生 RAF 回调转移到手动队列：

```js
const LOCKSTEP_INIT = () => {
  const realPerfNow = performance.now.bind(performance);
  const realRAF = window.requestAnimationFrame.bind(window);
  const realCAF = window.cancelAnimationFrame.bind(window);
  let locked = false, vNow = 0, queue = [], liveMap = new Map(), nextId = 1;

  window.requestAnimationFrame = cb => {
    const id = nextId++;
    if (locked) { queue.push({id, cb}); }
    else {
      const nativeId = realRAF(ts => { liveMap.delete(id); cb(ts); });
      liveMap.set(id, {nativeId, cb});
    }
    return id;
  };
  window.cancelAnimationFrame = id => {
    if (liveMap.has(id)) { realCAF(liveMap.get(id).nativeId); liveMap.delete(id); }
    queue = queue.filter(item => item.id !== id);
  };
  window.__ENABLE_LOCKSTEP__ = () => {
    if (locked) return vNow;
    vNow = realPerfNow();
    locked = true;
    for (const [id, entry] of liveMap.entries()) {
      realCAF(entry.nativeId);
      queue.push({id, cb: entry.cb});
    }
    liveMap.clear();
    performance.now = () => vNow;
    return vNow;
  };
  window.__STEP_FRAME__ = (dtMs = 1000 / 30) => {
    vNow += dtMs;
    const batch = queue;
    queue = [];
    for (const item of batch) { try { item.cb(vNow); } catch (e) { console.error(e); } }
    return vNow;
  };
};
```

## 3. 常见坑位与规避

- **60Hz 固定步长引擎的 IEEE-754 误差**：如果游戏内部用 `while (accumulator >= 1/60)`，单次步进 `1000/30` 可能因浮点精度少走 1 个 tick。改为每帧连续调用两次 `__STEP_FRAME__(1000/60)`（首帧加 `+0.05ms` 缓冲）即可 100% 精确对齐 60Hz 物理/路由回放。
- **模式切换清空按键**：若游戏在进入关卡/切场景时自动调用 `clearControls()`，录制循环应在每帧步进前重新施加当前帧输入。
- **Comet / Chromium 启动重载**：某些内核在 `goto` 后约 0.9–1.5s 会触发一次内部重载导致 `Execution context was destroyed`。`goto(..., {waitUntil: 'networkidle'})` 后固定 `waitForTimeout(2200)` 再开启锁步即可彻底规避。
- **离线编码管道**：直接通过 `child_process.spawn('ffmpeg', ['-f','image2pipe','-vcodec','mjpeg','-framerate','30','-i','-','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart', outPath])` 流式写入 JPEG 帧，无需落盘数千张临时图片。
- **手机端双视窗画中画**：用 `{viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true, deviceScaleFactor: 2}` 录出 `780×1688 @ 30fps` 清晰竖屏，在正片中将桌面画面左移（`x: -240, scale: 0.84~0.94`），右侧以圆角机身框（`width: 404px, height: 874px`）叠播手机真机操作。
