const manager = document.querySelector("[data-photo-manager]");
const grid = manager.querySelector("[data-photo-grid]");
const template = manager.querySelector("[data-photo-template]");
const controls = manager.querySelector("[data-photo-controls]");
const addButton = manager.querySelector("[data-add-photo]");
const status = manager.querySelector("[data-photo-status]");
const currentPhotos = [...manager.querySelectorAll("[data-remove-photo]")];
const maxPhotos = 5;

function keptCount() {
  return currentPhotos.filter((photo) => !photo.checked).length;
}

function newInputs() {
  return [...grid.querySelectorAll('input[type="file"]')];
}

function refresh() {
  const added = newInputs();
  const selected = keptCount() + added.filter((input) => input.files.length).length;
  addButton.disabled = keptCount() + added.length >= maxPhotos;
  status.textContent = selected + " / " + maxPhotos + " photos";
}

addButton.addEventListener("click", () => {
  const row = template.content.firstElementChild.cloneNode(true);
  const input = row.querySelector('input[type="file"]');
  const preview = row.querySelector("[data-preview]");
  let previewUrl;

  function clearPreview() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    preview.removeAttribute("src");
    preview.hidden = true;
  }

  input.addEventListener("change", () => {
    clearPreview();
    const file = input.files[0];
    if (file?.type.startsWith("image/")) {
      previewUrl = URL.createObjectURL(file);
      preview.src = previewUrl;
      preview.alt = file.name;
      preview.hidden = false;
    }
    refresh();
  });
  row.querySelector("[data-remove-new]").addEventListener("click", () => {
    clearPreview();
    row.remove();
    refresh();
    addButton.focus();
  });
  grid.append(row);
  input.focus();
  input.click();
  refresh();
});

for (const checkbox of currentPhotos) {
  checkbox.addEventListener("change", () => {
    if (!checkbox.checked && keptCount() + newInputs().length > maxPhotos) {
      checkbox.checked = true;
      status.textContent = "Remove another photo before restoring this one.";
      return;
    }
    refresh();
  });
}

controls.hidden = false;
refresh();
