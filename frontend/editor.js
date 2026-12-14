import { renderInto } from "./markdown";

const previewKey = "askme.preview";

function previewEnabled() {
  try {
    return localStorage.getItem(previewKey) === "true";
  } catch {
    return false;
  }
}

export function initEditor(form) {
  const source = form.querySelector("textarea");
  const toggle = form.querySelector("[data-preview-toggle]");
  const preview = form.querySelector("#preview");
  const count = form.querySelector("[data-count]");
  let timer;

  function update() {
    count.textContent = source.value.length;
    source.style.height = "auto";
    source.style.height = source.scrollHeight + "px";
    clearTimeout(timer);
    if (!preview.hidden) timer = setTimeout(() => renderInto(preview, source.value), 100);
  }

  function setPreview(enabled) {
    preview.hidden = !enabled;
    toggle.setAttribute("aria-pressed", String(enabled));
    toggle.textContent = enabled ? "隐藏预览" : "显示预览";
    update();
  }

  toggle.hidden = false;
  toggle.addEventListener("click", () => {
    setPreview(preview.hidden);
    try {
      localStorage.setItem(previewKey, String(!preview.hidden));
    } catch {
      // The preview still works when the browser blocks local storage.
    }
  });
  source.addEventListener("input", update);
  const help = document.querySelector("#help");
  form.querySelector("#editor-help").addEventListener("click", () => help.showModal());
  setPreview(previewEnabled());
}
