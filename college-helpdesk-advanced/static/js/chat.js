const messages = document.getElementById("messages");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");

function addMessage(text, sender, label) {
  const item = document.createElement("div");
  item.className = `message ${sender}`;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text; // Treat all message content as plain text.
  const stamp = document.createElement("span");
  stamp.className = "stamp";
  stamp.textContent = label || (sender === "user" ? "You" : "Assistant");
  item.append(bubble, stamp);
  messages.append(item);
  messages.scrollTop = messages.scrollHeight;
}

async function askBot(message) {
  addMessage(message, "user");
  const waiting = document.createElement("div");
  waiting.className = "message bot";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = "Thinking...";
  waiting.append(bubble);
  messages.append(waiting);
  messages.scrollTop = messages.scrollHeight;
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message })
    });
    const data = await response.json();
    waiting.remove();
    if (!response.ok) throw new Error(data.error || "Something went wrong.");
    addMessage(data.reply, "bot", data.category ? `Helpdesk · ${data.category}` : "Helpdesk");
  } catch (error) {
    waiting.remove();
    addMessage(error.message || "Unable to connect. Please try again.", "bot");
  }
}

chatForm.addEventListener("submit", event => {
  event.preventDefault();
  const message = messageInput.value.trim();
  if (!message) return;
  messageInput.value = "";
  askBot(message);
});
document.querySelectorAll("[data-question]").forEach(button => {
  button.addEventListener("click", () => askBot(button.dataset.question));
});
document.getElementById("clear-chat").addEventListener("click", () => {
  messages.replaceChildren();
  addMessage("Chat cleared. What would you like to know?", "bot");
});

const modal = document.getElementById("support-modal");
document.getElementById("open-support").addEventListener("click", () => modal.classList.remove("hidden"));
document.getElementById("close-support").addEventListener("click", () => modal.classList.add("hidden"));
modal.addEventListener("click", event => { if (event.target === modal) modal.classList.add("hidden"); });

document.getElementById("support-form").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = Object.fromEntries(new FormData(form).entries());
  const status = document.getElementById("support-status");
  status.textContent = "Submitting...";
  try {
    const response = await fetch("/api/support", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not submit your question.");
    status.textContent = data.message;
    form.reset();
  } catch (error) {
    status.textContent = error.message;
  }
});
