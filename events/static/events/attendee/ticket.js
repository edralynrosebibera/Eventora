const copyButton = document.getElementById("copy-ticket-code");
const ticketCode = document.getElementById("ticket-code");
const copyStatus = document.getElementById("ticket-copy-status");

if (navigator.clipboard?.writeText) {
  copyButton.hidden = false;
  copyButton.addEventListener("click", async () => {
    copyStatus.textContent = "";
    try {
      await navigator.clipboard.writeText(ticketCode.textContent.trim());
      copyStatus.textContent = "Ticket code copied.";
    } catch {
      copyStatus.textContent = "Couldn’t copy automatically. Select and copy the code above.";
    }
  });
}
