const commandList = [
  "open chrome",
  "open spotify",
  "open whatsapp",
  "open notepad",
  "exit",
];

const statusPill = document.getElementById("statusPill");
const responsePanel = document.getElementById("responsePanel");
const activityLog = document.getElementById("activityLog");
const commandGrid = document.getElementById("commandGrid");
const commandForm = document.getElementById("commandForm");
const commandInput = document.getElementById("commandInput");

const statusColors = {
  ready: "#6cf3ff",
  sending: "#f8d347",
  active: "#7cf794",
  error: "#ff6e6e",
};

function addActivity(message) {
  const row = document.createElement("div");
  row.className = "activity-row";
  row.innerHTML = `<span>${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span><strong>${message}</strong>`;
  activityLog.prepend(row);
}

function setStatus(text, type = "ready") {
  statusPill.textContent = text;
  statusPill.style.color = statusColors[type] || statusColors.ready;
  statusPill.style.borderColor = statusColors[type] + "44";
  statusPill.style.background = type === "error"
    ? "rgba(255, 110, 110, 0.12)"
    : "rgba(108, 243, 255, 0.12)";
}

async function sendCommand(command) {
  const trimmed = command.trim();
  if (!trimmed) return;

  setStatus("Sending command...", "sending");
  addActivity(`Command: ${trimmed}`);

  const response = await fetch("/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ command: trimmed }),
  });

  const result = await response.json();
  if (result.success) {
    responsePanel.textContent = result.reply || "Jarvis sent the command.";
    addActivity(`Jarvis: ${result.reply}`);
    setStatus("Jarvis is active", "active");
  } else {
    responsePanel.textContent = result.error || "Jarvis could not complete that request.";
    addActivity(`Error: ${result.error}`);
    setStatus("Error detected", "error");
  }
}

function createQuickCommands() {
  commandList.forEach((command) => {
    const chip = document.createElement("button");
    chip.className = "command-chip";
    chip.type = "button";
    chip.textContent = command;
    chip.addEventListener("click", () => {
      commandInput.value = command;
      sendCommand(command);
    });
    commandGrid.appendChild(chip);
  });
}

commandForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendCommand(commandInput.value);
  commandInput.value = "";
});

window.addEventListener("DOMContentLoaded", () => {
  createQuickCommands();
  setStatus("Ready for commands", "ready");
  addActivity("Jarvis UI is ready.");
  fetchStatus();
  setInterval(fetchStatus, 4000);
});

async function fetchStatus() {
  try {
    const response = await fetch('/status');
    const data = await response.json();
    if (data.voice_listener) {
      setStatus('Listening', 'active');
    } else {
      setStatus('Ready for commands', 'ready');
    }
    responsePanel.textContent = data.last_response || 'Awaiting your command...';
    if (data.last_heard) {
      addActivity(`Heard: ${data.last_heard}`);
    }
  } catch (err) {
    console.warn('Unable to fetch status', err);
  }
}