import jsQR from "jsqr";

const panel = document.querySelector("[data-camera-panel]");
if (panel) setupScanner(panel);

function setupScanner(panel) {
  const form = document.querySelector("[data-check-in-form]");
  const video = panel.querySelector("[data-camera-video]");
  const open = panel.querySelector("[data-start-camera]");
  const stop = panel.querySelector("[data-stop-camera]");
  const status = panel.querySelector("[data-camera-status]");
  const notification = panel.querySelector("[data-camera-notification]");
  const next = panel.querySelector("[data-next-camera-attendee]");
  const resultBox = panel.querySelector("[data-camera-result]");
  const counter = document.querySelector("[data-check-in-total]");
  const manualResult = document.querySelector("[data-manual-result]");
  const manualNext = manualResult?.querySelector("[data-next-manual-attendee]");
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("2d", { willReadFrequently: true });
  let stream;
  let frame;
  let resetTimer;
  let request;
  let lastFrame = 0;
  let lastCode = null;
  let generation = 0;

  function stopCamera() {
    generation += 1;
    cancelAnimationFrame(frame);
    clearTimeout(resetTimer);
    request?.abort();
    stream?.getTracks().forEach((track) => track.stop());
    stream = null;
    video.srcObject = null;
    video.hidden = true;
    stop.hidden = true;
    open.disabled = false;
    notification.hidden = true;
    lastCode = null;
    status.textContent = "";
  }

  function resumeScanning() {
    clearTimeout(resetTimer);
    if (document.activeElement === next) stop.focus({ preventScroll: true });
    notification.hidden = true;
    status.textContent = "Ready for the next ticket.";
    frame = requestAnimationFrame(scan);
  }

  async function checkCode(code, scanGeneration) {
    const data = new FormData(form);
    data.set("ticket_code", code);
    request = new AbortController();
    try {
      const response = await fetch(form.action, {
        method: "POST", body: data, headers: { Accept: "application/json" }, signal: request.signal,
      });
      if (generation !== scanGeneration) return;
      if (response.redirected) {
        stopCamera();
        status.textContent = "Your session ended. Reload to sign in again.";
        return;
      }
      const outcome = await response.json();
      if (generation !== scanGeneration) return;
      const title = document.createElement("strong");
      title.textContent = outcome.result;
      const detail = document.createElement("div");
      detail.textContent = outcome.attendee || (outcome.firstCheckIn ? "First check-in: " + outcome.firstCheckIn + " Cebu time" : "");
      notification.hidden = false;
      resultBox.className = "result " + outcome.tone;
      resultBox.replaceChildren(title, ...(detail.textContent ? [detail] : []));
      if (manualResult) manualResult.hidden = true;
      counter.textContent = outcome.checkedIn + " / " + outcome.registered + " checked in";
      status.textContent = "";
    } catch {
      if (generation !== scanGeneration) return;
      status.textContent = "Could not check in by camera. Try entering the code manually.";
    }
    if (generation !== scanGeneration) return;
    resetTimer = window.setTimeout(resumeScanning, 2000);
  }

  function scan(now) {
    if (!stream) return;
    if (now - lastFrame > 100 && video.videoWidth) {
      lastFrame = now;
      const ratio = Math.min(1, 640 / video.videoWidth);
      const width = Math.round(video.videoWidth * ratio);
      const height = Math.round(video.videoHeight * ratio);
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }
      context.drawImage(video, 0, 0, width, height);
      const image = context.getImageData(0, 0, width, height);
      const code = jsQR(image.data, width, height, { inversionAttempts: "dontInvert" })?.data?.trim();
      if (code && code !== lastCode && code.length <= 40) {
        lastCode = code;
        checkCode(code, generation);
        return;
      }
      if (!code) lastCode = null;
    }
    frame = requestAnimationFrame(scan);
  }

  open.addEventListener("click", async () => {
    open.disabled = true;
    if (!navigator.mediaDevices?.getUserMedia || !context) {
      status.textContent = "Camera scanning needs HTTPS or localhost. You can enter the code manually.";
      open.disabled = false;
      return;
    }
    const scanGeneration = generation;
    try {
      const camera = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: "environment" } } });
      if (generation !== scanGeneration) {
        camera.getTracks().forEach((track) => track.stop());
        return;
      }
      stream = camera;
      video.srcObject = camera;
      await video.play();
      if (generation !== scanGeneration) return;
      video.hidden = false;
      stop.hidden = false;
      status.textContent = "Point the camera at a ticket QR code.";
      frame = requestAnimationFrame(scan);
    } catch {
      if (generation !== scanGeneration) return;
      stopCamera();
      status.textContent = "Camera unavailable. Check browser permissions or enter the code manually.";
    }
  });
  if (manualNext) {
    manualNext.hidden = false;
    manualNext.addEventListener("click", () => {
      manualResult.hidden = true;
      form.elements.namedItem("ticket_code").focus();
    });
  }
  next.addEventListener("click", resumeScanning);
  stop.addEventListener("click", stopCamera);
  window.addEventListener("pagehide", stopCamera);
  panel.hidden = false;
}
