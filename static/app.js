const API = "/api/tasks";
const form = document.getElementById("task-form");
const titleInput = document.getElementById("title");
const descInput = document.getElementById("description");
const submitBtn = document.getElementById("submit-btn");
const cancelBtn = document.getElementById("cancel-btn");
const formTitle = document.getElementById("form-title");
const listEl = document.getElementById("task-list");
const emptyEl = document.getElementById("empty");
const countEl = document.getElementById("count");
const messageEl = document.getElementById("message");

let tasks = [];
let editingId = null;
let currentFilter = "all";
let messageTimer = null;

function showMessage(text, type) {
  messageEl.textContent = text;
  messageEl.className = "message " + type;
  clearTimeout(messageTimer);
  messageTimer = setTimeout(() => messageEl.classList.add("hidden"), 4000);
}

async function request(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let data = null;
  try { data = await response.json(); } catch (e) { /* no JSON body */ }
  if (!response.ok) {
    throw new Error((data && data.error) || "Request failed (" + response.status + ")");
  }
  return data;
}

async function loadTasks() {
  try {
    tasks = await request(API);
    render();
  } catch (err) {
    showMessage("Could not load tasks: " + err.message, "error");
  }
}

function formatDate(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString();
}

function render() {
  const visible = tasks.filter((t) =>
    currentFilter === "all" ||
    (currentFilter === "completed" ? t.completed : !t.completed));

  countEl.textContent = tasks.length;
  listEl.innerHTML = "";
  emptyEl.classList.toggle("hidden", visible.length > 0);

  visible.forEach((task) => {
    const li = document.createElement("li");
    li.className = "task" + (task.completed ? " done" : "");

    const body = document.createElement("div");
    body.className = "task-body";

    const title = document.createElement("div");
    title.className = "task-title";
    title.textContent = task.title; // textContent prevents XSS
    const status = document.createElement("span");
    status.className = "status";
    status.textContent = task.completed ? "Completed" : "Pending";
    title.appendChild(status);
    body.appendChild(title);

    if (task.description) {
      const desc = document.createElement("div");
      desc.className = "task-desc";
      desc.textContent = task.description;
      body.appendChild(desc);
    }
    const meta = document.createElement("div");
    meta.className = "task-meta";
    meta.textContent = task.created_at ? "Created " + formatDate(task.created_at) : "";
    body.appendChild(meta);

    const actions = document.createElement("div");
    actions.className = "task-actions";
    actions.appendChild(makeButton(task.completed ? "Mark pending" : "Mark done", "", () => toggle(task)));
    actions.appendChild(makeButton("Edit", "", () => startEdit(task)));
    actions.appendChild(makeButton("Delete", "danger", () => remove(task)));

    li.appendChild(body);
    li.appendChild(actions);
    listEl.appendChild(li);
  });
}

function makeButton(label, extraClass, handler) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "btn small " + extraClass;
  btn.textContent = label;
  btn.addEventListener("click", handler);
  return btn;
}

function resetForm() {
  editingId = null;
  form.reset();
  formTitle.textContent = "Add a new task";
  submitBtn.textContent = "Add Task";
  cancelBtn.classList.add("hidden");
}

function startEdit(task) {
  editingId = task.id;
  titleInput.value = task.title;
  descInput.value = task.description;
  formTitle.textContent = "Edit task";
  submitBtn.textContent = "Save Changes";
  cancelBtn.classList.remove("hidden");
  titleInput.focus();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function toggle(task) {
  try {
    await request(API + "/" + task.id, {
      method: "PUT",
      body: JSON.stringify({ completed: !task.completed }),
    });
    showMessage("Task marked as " + (task.completed ? "pending" : "completed") + ".", "success");
    await loadTasks();
  } catch (err) {
    showMessage("Could not update task: " + err.message, "error");
  }
}

async function remove(task) {
  if (!confirm('Delete "' + task.title + '"?')) return;
  try {
    await request(API + "/" + task.id, { method: "DELETE" });
    if (editingId === task.id) resetForm();
    showMessage("Task deleted.", "success");
    await loadTasks();
  } catch (err) {
    showMessage("Could not delete task: " + err.message, "error");
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const title = titleInput.value.trim();
  if (!title) {
    showMessage("Please enter a title.", "error");
    titleInput.focus();
    return;
  }
  const payload = { title: title, description: descInput.value.trim() };
  submitBtn.disabled = true;
  try {
    if (editingId) {
      await request(API + "/" + editingId, { method: "PUT", body: JSON.stringify(payload) });
      showMessage("Task updated successfully.", "success");
    } else {
      await request(API, { method: "POST", body: JSON.stringify(payload) });
      showMessage("Task added successfully.", "success");
    }
    resetForm();
    await loadTasks();
  } catch (err) {
    showMessage("Could not save task: " + err.message, "error");
  } finally {
    submitBtn.disabled = false;
  }
});

cancelBtn.addEventListener("click", resetForm);

document.querySelectorAll(".filter").forEach((btn) => {
  btn.addEventListener("click", () => {
    currentFilter = btn.dataset.filter;
    document.querySelectorAll(".filter").forEach((b) => b.classList.toggle("active", b === btn));
    render();
  });
});

loadTasks();
