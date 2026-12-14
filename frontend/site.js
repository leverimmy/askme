import htmx from "htmx.org";
import { initEditor } from "./editor";
import { renderInto } from "./markdown";

let toastTimer;
function notify(message) {
  const toast = document.querySelector("[data-toast]");
  toast.textContent = message;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (toast.textContent = ""), 3000);
}

async function copyLink(path) {
  const url = new URL(path, location.origin).href;
  try {
    await navigator.clipboard.writeText(url);
    notify("链接已复制");
  } catch {
    window.prompt("请复制以下链接", url);
  }
}

htmx.onLoad((root) => {
  for (const node of root.querySelectorAll("[data-markdown]")) {
    renderInto(node, node.textContent);
    node.removeAttribute("data-markdown");
  }
  const editor = root.querySelector("[data-editor]");
  if (editor) initEditor(editor);
});

document.addEventListener("click", (event) => {
  const share = event.target.closest("[data-copy]");
  if (share) copyLink(share.dataset.copy);
});

document.addEventListener("submit", (event) => {
  const message = event.submitter?.dataset.confirm;
  if (message && !window.confirm(message)) event.preventDefault();
});

const message = document.querySelector("[data-toast]").textContent;
if (message) notify(message);
