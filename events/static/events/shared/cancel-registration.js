const cancellationDialog = document.getElementById("cancel-registration-dialog");

if (typeof cancellationDialog?.showModal === "function") {
  const confirmation = cancellationDialog.querySelector("form");
  const keep = cancellationDialog.querySelector("[data-keep-registration]");

  for (const action of document.querySelectorAll("[data-cancel-registration]")) {
    const trigger = action.querySelector("summary");
    const fallback = action.querySelector("form");
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.addEventListener("click", (event) => {
      event.preventDefault();
      confirmation.action = fallback.action;
      cancellationDialog.showModal();
    });
  }

  keep.addEventListener("click", () => cancellationDialog.close());
}
