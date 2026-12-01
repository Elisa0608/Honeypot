const REFRESH_MS = 5000;

function fillTable(id, rows, columns) {
  const body = document.querySelector("#" + id + " tbody");
  body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    for (const column of columns) {
      const td = document.createElement("td");
      td.textContent = row[column] ?? "";
      tr.appendChild(td);
    }
    body.appendChild(tr);
  }
}

async function refresh() {
  const status = document.getElementById("status");
  try {
    const response = await fetch("/api/stats");
    const data = await response.json();
    document.getElementById("total").textContent = data.total_attempts;
    document.getElementById("ssh").textContent = data.by_protocol.ssh ?? 0;
    document.getElementById("telnet").textContent = data.by_protocol.telnet ?? 0;
    fillTable("top-ips", data.top_ips, ["ip", "count"]);
    fillTable("top-passwords", data.top_passwords, ["password", "count"]);
    fillTable("top-usernames", data.top_usernames, ["username", "count"]);
    fillTable("recent", data.recent, ["timestamp", "protocol", "ip", "username"]);
    status.textContent = "Updated: " + new Date().toLocaleTimeString();
  } catch (error) {
    status.textContent = "Failed to load";
  }
}

refresh();
setInterval(refresh, REFRESH_MS);
