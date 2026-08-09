// chat-widget.js — small floating chat bubble wired to /api/chat.
// Lazily builds its panel on first click so it costs nothing on pages
// that never open it.
(function () {
  const launcher = document.getElementById("buddy-launcher");
  if (!launcher) return;

  let panel = null;

  function buildPanel() {
    panel = document.createElement("div");
    panel.className = "buddy-panel glass";
    panel.innerHTML = `
      <div class="buddy-header">
        <span style="font-size:22px;">🤖</span>
        <strong>Pulse Buddy</strong>
      </div>
      <div class="buddy-messages" id="widget-messages">
        <div class="buddy-msg buddy">Hi! Ask me what to play, or just say hi! 👋</div>
      </div>
      <div class="buddy-input-row">
        <input id="widget-input" type="text" placeholder="Type a message..." />
        <button id="widget-send">➤</button>
      </div>
    `;
    document.body.appendChild(panel);

    const messages = panel.querySelector("#widget-messages");
    const input = panel.querySelector("#widget-input");
    const sendBtn = panel.querySelector("#widget-send");

    function addMsg(sender, text) {
      const div = document.createElement("div");
      div.className = "buddy-msg " + sender;
      div.textContent = text;
      messages.appendChild(div);
      messages.scrollTop = messages.scrollHeight;
    }

    async function send() {
      const text = input.value.trim();
      if (!text) return;
      addMsg("user", text);
      input.value = "";
      const res = await window.NPFetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      addMsg("buddy", data.reply);
    }

    sendBtn.addEventListener("click", send);
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") send(); });
  }

  launcher.addEventListener("click", () => {
    if (!panel) buildPanel();
    panel.classList.toggle("open");
  });
})();
