(() => {
  const STORAGE_KEY = "sakura_bistro_thread_id";
  const messagesEl = document.getElementById("messages");
  const typingEl = document.getElementById("typing");
  const formEl = document.getElementById("chatForm");
  const inputEl = document.getElementById("messageInput");
  const sendBtn = document.getElementById("sendBtn");
  const newChatBtn = document.getElementById("newChatBtn");

  function generateThreadId() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return `demo-${window.crypto.randomUUID()}`;
    }
    return `demo-${Date.now()}-${Math.floor(Math.random() * 10000)}`;
  }

  function getThreadId() {
    let existing = window.localStorage.getItem(STORAGE_KEY);
    if (!existing) {
      existing = generateThreadId();
      window.localStorage.setItem(STORAGE_KEY, existing);
    }
    return existing;
  }

  function appendMessage(text, kind) {
    const bubble = document.createElement("div");
    bubble.className = `msg ${kind}`;
    bubble.textContent = text;
    messagesEl.appendChild(bubble);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function resetChat() {
    window.localStorage.setItem(STORAGE_KEY, generateThreadId());
    messagesEl.textContent = "";
    appendMessage(
      "¡Hola! Bienvenido a Sakura Bistro. Puedo ayudarte con horarios, menú, tu carrito o tu pedido.",
      "msg-bot"
    );
  }

  async function sendMessage(rawText) {
    const text = rawText.trim();
    if (!text) return;

    appendMessage(text, "msg-user");
    inputEl.value = "";
    sendBtn.disabled = true;
    inputEl.disabled = true;
    typingEl.classList.remove("hidden");
    messagesEl.scrollTop = messagesEl.scrollHeight;

    try {
      const response = await fetch("/api/v1/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          thread_id: getThreadId(),
          message: text,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "No se pudo procesar tu mensaje.");
      }
      appendMessage(data.reply || "Sin respuesta del asistente.", "msg-bot");
    } catch (err) {
      appendMessage(err.message || "Error de conexión con el servidor.", "msg-error");
    } finally {
      typingEl.classList.add("hidden");
      sendBtn.disabled = false;
      inputEl.disabled = false;
      inputEl.focus();
    }
  }

  formEl.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage(inputEl.value);
  });

  newChatBtn.addEventListener("click", resetChat);

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      sendMessage(chip.getAttribute("data-prompt") || "");
    });
  });

  appendMessage(
    "¡Hola! Bienvenido a Sakura Bistro. Puedo ayudarte con horarios, menú, tu carrito o tu pedido.",
    "msg-bot"
  );
})();
