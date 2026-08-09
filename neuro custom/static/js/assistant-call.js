// assistant-call.js — drives the "video call" style AI Assistant page.
// The camera here is entirely optional by design: every interaction (text,
// voice, TTS replies, the animated avatar) works with it off. Turning it
// on is a deliberate, explicit choice via the camera button, and it uses
// the same server-side camera pipeline as the rest of the app.
(function () {
  const captions = document.getElementById("call-captions");
  const errorEl = document.getElementById("call-error");
  const micBtn = document.getElementById("mic-btn");
  const camBtn = document.getElementById("cam-btn");
  const endBtn = document.getElementById("end-call-btn");
  const textInput = document.getElementById("call-text-input");
  const sendBtn = document.getElementById("call-send-btn");
  const selfPip = document.getElementById("call-self-pip");
  const webcamImg = document.getElementById("webcam-stream");

  let avatar = null;
  let cameraOn = false;
  let listening = false;
  let recognition = null;

  function mountAvatar() {
    const stage = document.getElementById("call-mascot-stage");
    if (window.NEUROPULSE_IS_KID) {
      avatar = window.NPMascot.mountPulseBot(stage);
      avatar.excite = (v) => avatar.setExcited(v);
    } else {
      const orb = window.NPMascot.mountEnergyOrb(stage);
      avatar = { excite: (v) => { if (v) orb.pulse(); } };
    }
  }
  if (window.NPMascot) mountAvatar();
  else window.addEventListener("npmascotready", mountAvatar, { once: true });

  function addCaption(text, sender) {
    const p = document.createElement("p");
    p.className = "call-caption-line " + sender;
    p.textContent = text;
    captions.appendChild(p);
    captions.scrollTop = captions.scrollHeight;
  }

  async function sendMessage(text) {
    if (!text.trim()) return;
    addCaption(text, "user");
    textInput.value = "";
    try {
      const res = await window.NPFetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      addCaption(data.reply, "assistant");
      if (avatar) { avatar.excite(true); setTimeout(() => avatar.excite(false), 1000); }
      window.NPVoice.speak(data.reply, { force: true, minGapMs: 0 });
    } catch (err) {
      errorEl.textContent = "Couldn't reach the assistant — check your connection.";
    }
  }

  sendBtn.addEventListener("click", () => sendMessage(textInput.value));
  textInput.addEventListener("keydown", (e) => { if (e.key === "Enter") sendMessage(textInput.value); });

  // ---- optional camera (self-view only, no pose tracking on this page) ----
  camBtn.addEventListener("click", async () => {
    errorEl.textContent = "";
    if (!cameraOn) {
      camBtn.disabled = true;
      try {
        const res = await window.NPFetch("/api/camera/start", { method: "POST" });
        const data = await res.json();
        if (!data.camera_ok) {
          errorEl.textContent = data.error || "Couldn't access the camera on this computer.";
          camBtn.disabled = false;
          return;
        }
        webcamImg.src = "/video_feed?t=" + Date.now();
        selfPip.style.display = "block";
        camBtn.classList.add("active");
        cameraOn = true;
      } finally {
        camBtn.disabled = false;
      }
    } else {
      await window.NPFetch("/api/camera/stop", { method: "POST" });
      webcamImg.src = "";
      selfPip.style.display = "none";
      camBtn.classList.remove("active");
      cameraOn = false;
    }
  });

  // ---- optional voice input (Web Speech API — gracefully degrades) ----
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    micBtn.disabled = true;
    micBtn.title = "Voice input isn't supported in this browser — try typing instead.";
  } else {
    micBtn.addEventListener("click", () => {
      if (listening) {
        recognition && recognition.stop();
        return;
      }
      recognition = new SpeechRecognition();
      recognition.lang = "en-US";
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;
      recognition.onstart = () => { listening = true; micBtn.classList.add("active"); };
      recognition.onend = () => { listening = false; micBtn.classList.remove("active"); };
      recognition.onerror = () => { listening = false; micBtn.classList.remove("active"); };
      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        sendMessage(transcript);
      };
      recognition.start();
    });
  }

  endBtn.addEventListener("click", async () => {
    if (cameraOn) await window.NPFetch("/api/camera/stop", { method: "POST" });
    if (listening && recognition) recognition.stop();
    window.location.href = "/dashboard";
  });
})();
