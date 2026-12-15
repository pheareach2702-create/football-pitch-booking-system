const $ = id => document.getElementById(id);
async function send(path) {
  try {
    const body = { email: $("email").value, password: $("password").value };
    if (path.endsWith("register")) body.name = $("name").value;
    const response = await fetch(path, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed");
    $("message").textContent = "Success. Redirecting…";
    location.href = "/";
  } catch (e) { $("message").textContent = e.message; }
}
$("register").onclick = () => send("/api/auth/register");
$("login").onclick = () => send("/api/auth/login");
