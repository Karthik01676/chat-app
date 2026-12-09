const $ = (id) => document.getElementById(id);

let token = localStorage.getItem("token") || "";
let me = localStorage.getItem("me") || "";
let ws = null;
let current = "";                       // who we are chatting with now
const unread = {};                      // unread count per contact
const contacts = new Set(JSON.parse(localStorage.getItem("contacts") || "[]"));

/* ---------- talk to the server ---------- */
async function post(path) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: $("user").value.trim(), password: $("pass").value }),
  });
  return [r.ok, await r.json()];
}

async function signup() {
  const [ok, d] = await post("/signup");
  $("authMsg").textContent = ok ? "Account created. Now log in." : d.detail;
}

async function login() {
  const [ok, d] = await post("/login");
  if (!ok) { $("authMsg").textContent = d.detail; return; }
  token = d.token;
  me = $("user").value.trim();
  localStorage.setItem("token", token);
  localStorage.setItem("me", me);
  showApp();
}

function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("me");
  token = ""; me = "";
  if (ws) ws.close();
  location.reload();
}

/* ---------- screens ---------- */
function showApp() {
  $("auth").classList.add("hidden");
  $("app").classList.remove("hidden");
  $("meName").textContent = me;
  renderContacts();
  connect();
}

/* ---------- real-time connection ---------- */
function connect() {
  const proto = location.protocol === "https:" ? "wss://" : "ws://";
  ws = new WebSocket(proto + location.host + "/ws?token=" + token);
  let opened = false;

  ws.onopen = () => { opened = true; $("status").textContent = "Connected"; };

  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    contacts.add(m.from);
    saveContacts();
    if (m.from === current) {
      addBubble(m.text, false, new Date());
    } else {
      unread[m.from] = (unread[m.from] || 0) + 1;
    }
    renderContacts();
  };

  ws.onclose = () => {
    if (!token) return;
    if (!opened) { logout(); return; }      // server rejected our token
    $("status").textContent = "Disconnected. Reconnecting...";
    setTimeout(connect, 2000);
  };
}

/* ---------- contacts ---------- */
function saveContacts() {
  localStorage.setItem("contacts", JSON.stringify([...contacts]));
}

function renderContacts() {
  const ul = $("contacts");
  ul.innerHTML = "";
  contacts.forEach((name) => {
    const li = document.createElement("li");
    if (name === current) li.className = "active";
    const label = document.createElement("span");
    label.textContent = name;
    li.appendChild(label);
    if (unread[name]) {
      const b = document.createElement("span");
      b.className = "badge";
      b.textContent = unread[name];
      li.appendChild(b);
    }
    li.onclick = () => openChat(name);
    ul.appendChild(li);
  });
}

function addContact() {
  const name = $("newUser").value.trim();
  if (!name || name === me) return;
  contacts.add(name);
  saveContacts();
  $("newUser").value = "";
  openChat(name);
}

/* ---------- chat window ---------- */
async function openChat(name) {
  current = name;
  unread[name] = 0;
  $("chatTitle").textContent = name;
  $("text").disabled = false;
  $("sendBtn").disabled = false;
  $("messages").innerHTML = "";
  renderContacts();

  const r = await fetch("/messages/" + encodeURIComponent(name) + "?token=" + token);
  if (!r.ok) return;
  const list = await r.json();
  list.forEach((m) => addBubble(m.text, m.from === me, new Date(m.time + "Z")));
}

function addBubble(text, mine, when) {
  const div = document.createElement("div");
  div.className = "bubble" + (mine ? " mine" : "");
  div.textContent = text;                       // textContent keeps it safe from HTML injection
  const t = document.createElement("small");
  t.textContent = when.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  div.appendChild(t);
  $("messages").appendChild(div);
  $("messages").scrollTop = $("messages").scrollHeight;
}

function send() {
  const text = $("text").value.trim();
  if (!text || !current || ws.readyState !== WebSocket.OPEN) return;
  ws.send(JSON.stringify({ to: current, text: text }));
  addBubble(text, true, new Date());
  $("text").value = "";
}

/* ---------- connect buttons to functions ---------- */
$("loginBtn").onclick = login;
$("signupBtn").onclick = signup;
$("logoutBtn").onclick = logout;
$("addBtn").onclick = addContact;
$("sendBtn").onclick = send;
$("text").addEventListener("keydown", (e) => { if (e.key === "Enter") send(); });
$("newUser").addEventListener("keydown", (e) => { if (e.key === "Enter") addContact(); });

if (token && me) showApp();                     // already logged in earlier
