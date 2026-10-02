const API = new URLSearchParams(location.search).get("api") || location.origin;
const items = document.querySelector("#items");
const status = document.querySelector("#status");

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]);
}

async function load(kind) {
  status.textContent = "正在读取…";
  items.replaceChildren();
  try {
    const response = await fetch(`${API}/api/${kind}`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    status.textContent = data.items.length ? `${data.items.length} 条记录` : "这个分类还没有记录。";
    data.items.forEach((item) => {
      const article = document.createElement("article");
      article.innerHTML = `<h2>${escapeHtml(item.path)}</h2><pre>${escapeHtml(item.content)}</pre>`;
      items.append(article);
    });
  } catch (error) {
    status.textContent = `无法连接 API：${error.message}`;
  }
}

document.querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
  document.querySelector("button.active")?.classList.remove("active");
  button.classList.add("active");
  load(button.dataset.kind);
}));

load("reports");
