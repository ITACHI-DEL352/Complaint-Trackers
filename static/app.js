const form = document.querySelector("#entry");
const result = document.querySelector("#result");

async function talk(url, options) {
  try {
    const response = await fetch(url, options);
    if (!response.ok) throw new Error("Request failed");
    result.textContent = (await response.json()).message;
  } catch {
    result.textContent = "Request failed. Try again.";
  }
}

async function loadList() {
  const password = document.querySelector("#password").value;
  const list = document.querySelector("#list");
  list.textContent = "";
  if (!password) return;
  const response = await fetch("/complaints", {headers: {"X-Password": password}});
  if (!response.ok) {
    list.textContent = "Wrong password or server error.";
    return;
  }
  for (const c of await response.json()) {
    const item = document.createElement("li");
    item.textContent = `${c.reference}: ${c.name}, ${c.issue} (${c.status}) `;
    if (c.status === "Open") {
      const button = document.createElement("button");
      button.textContent = "Resolve";
      button.addEventListener("click", async () => {
        await talk(`/complaints/${c.reference}/resolve`, {method: "POST", headers: {"X-Password": password}});
        loadList();
      });
      item.appendChild(button);
    }
    list.appendChild(item);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  await talk("/complaints", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(Object.fromEntries(new FormData(form)))
  });
  loadList();
});

document.querySelector("#search").addEventListener("click", () => {
  const reference = document.querySelector("#ref").value.trim();
  if (!reference) {
    result.textContent = "Enter a reference.";
    return;
  }
  talk(`/complaints/${encodeURIComponent(reference)}`);
});

document.querySelector("#load").addEventListener("click", loadList);
