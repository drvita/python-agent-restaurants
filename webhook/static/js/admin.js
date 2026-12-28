(() => {
  const TOKEN_KEY = "sakura_bistro_admin_token";
  const statusAlert = document.getElementById("statusAlert");
  const loginView = document.getElementById("loginView");
  const dashboardView = document.getElementById("dashboardView");
  const logoutBtn = document.getElementById("logoutBtn");
  const demoBox = document.getElementById("demoBox");
  const demoUserCode = document.getElementById("demoUserCode");
  const demoPassCode = document.getElementById("demoPassCode");
  const copyUserBtn = document.getElementById("copyUserBtn");
  const copyPassBtn = document.getElementById("copyPassBtn");
  const loginForm = document.getElementById("loginForm");
  const usernameInput = document.getElementById("username");
  const passwordInput = document.getElementById("password");
  const noteForm = document.getElementById("noteForm");
  const pdfForm = document.getElementById("pdfForm");
  const docList = document.getElementById("docList");
  const editPanel = document.getElementById("editPanel");
  const editForm = document.getElementById("editForm");
  const editIdInput = document.getElementById("editId");
  const editTitleInput = document.getElementById("editTitle");
  const editContentInput = document.getElementById("editContent");
  const cancelEditBtn = document.getElementById("cancelEditBtn");

  function showAlert(message, type = "success") {
    statusAlert.textContent = message;
    statusAlert.className = `alert ${type === "error" ? "alert-error" : "alert-success"}`;
    statusAlert.classList.remove("hidden");
  }

  function clearAlert() {
    statusAlert.classList.add("hidden");
    statusAlert.textContent = "";
  }

  function getToken() {
    return window.sessionStorage.getItem(TOKEN_KEY) || "";
  }

  function setToken(token) {
    if (token) {
      window.sessionStorage.setItem(TOKEN_KEY, token);
    } else {
      window.sessionStorage.removeItem(TOKEN_KEY);
    }
  }

  function authHeaders(extra = {}) {
    return { Authorization: `Bearer ${getToken()}`, ...extra };
  }

  function setAuthenticated(authenticated) {
    if (authenticated) {
      loginView.classList.add("hidden");
      dashboardView.classList.remove("hidden");
      logoutBtn.classList.remove("hidden");
    } else {
      loginView.classList.remove("hidden");
      dashboardView.classList.add("hidden");
      logoutBtn.classList.add("hidden");
      editPanel.classList.add("hidden");
    }
  }

  async function copyText(text, label) {
    try {
      await navigator.clipboard.writeText(text);
      showAlert(`${label} copiado al portapapeles.`);
    } catch {
      showAlert(`Valor: ${text}`);
    }
  }

  async function loadDemoHint() {
    try {
      const resp = await fetch("/api/v1/admin/demo-hint");
      if (!resp.ok) return;
      const data = await resp.json();
      if (data.enabled) {
        demoUserCode.textContent = data.username;
        demoPassCode.textContent = data.password;
        demoBox.classList.remove("hidden");
        copyUserBtn.addEventListener("click", () => copyText(data.username, "Usuario"));
        copyPassBtn.addEventListener("click", () => copyText(data.password, "Contraseña"));
      }
    } catch {
      // Ignore hint fetch errors
    }
  }

  function renderDocuments(docs) {
    docList.textContent = "";
    if (!docs.length) {
      const empty = document.createElement("p");
      empty.style.color = "#616e7c";
      empty.style.fontSize = "13px";
      empty.textContent = "Aún no hay documentos ni notas cargadas.";
      docList.appendChild(empty);
      return;
    }

    docs.forEach((doc) => {
      const card = document.createElement("article");
      card.className = "doc-card";

      const head = document.createElement("div");
      head.className = "doc-head";

      const title = document.createElement("strong");
      title.textContent = doc.title;

      const badge = document.createElement("span");
      badge.className = doc.source_type === "pdf" ? "badge badge-pdf" : "badge";
      badge.textContent = `${doc.source_type} · v${doc.version}`;

      head.appendChild(title);
      head.appendChild(badge);

      const content = document.createElement("p");
      content.className = "doc-content";
      content.textContent = doc.content.slice(0, 320);

      const actions = document.createElement("div");
      actions.className = "doc-actions";

      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "btn btn-outline";
      editBtn.textContent = "Editar";
      editBtn.addEventListener("click", () => {
        editIdInput.value = String(doc.id);
        editTitleInput.value = doc.title;
        editContentInput.value = doc.content;
        editPanel.classList.remove("hidden");
        editTitleInput.focus();
      });

      const deleteBtn = document.createElement("button");
      deleteBtn.type = "button";
      deleteBtn.className = "btn btn-danger";
      deleteBtn.textContent = "Eliminar";
      deleteBtn.addEventListener("click", () => deleteDocument(doc.id));

      actions.appendChild(editBtn);
      actions.appendChild(deleteBtn);

      card.appendChild(head);
      card.appendChild(content);
      card.appendChild(actions);
      docList.appendChild(card);
    });
  }

  async function loadDocuments() {
    const resp = await fetch("/api/v1/admin/knowledge", { headers: authHeaders() });
    if (resp.status === 401) {
      setToken("");
      setAuthenticated(false);
      showAlert("Tu sesión expiró. Inicia sesión nuevamente.", "error");
      return;
    }
    if (!resp.ok) {
      showAlert("No se pudieron cargar los documentos.", "error");
      return;
    }
    const docs = await resp.json();
    renderDocuments(docs);
  }

  async function deleteDocument(docId) {
    clearAlert();
    const resp = await fetch(`/api/v1/admin/knowledge/${docId}`, {
      method: "DELETE",
      headers: authHeaders(),
    });
    if (!resp.ok) {
      showAlert("No se pudo eliminar el registro.", "error");
      return;
    }
    showAlert("Registro eliminado correctamente.");
    editPanel.classList.add("hidden");
    await loadDocuments();
  }

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearAlert();
    const resp = await fetch("/api/v1/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: usernameInput.value.trim(),
        password: passwordInput.value,
      }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      showAlert(data.detail || "Credenciales inválidas.", "error");
      return;
    }
    setToken(data.access_token);
    setAuthenticated(true);
    showAlert("Sesión iniciada correctamente.");
    await loadDocuments();
  });

  logoutBtn.addEventListener("click", () => {
    setToken("");
    setAuthenticated(false);
    clearAlert();
  });

  noteForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearAlert();
    const title = document.getElementById("noteTitle").value.trim();
    const content = document.getElementById("noteContent").value.trim();
    const resp = await fetch("/api/v1/admin/knowledge", {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ title, content }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      showAlert(data.detail || "No se pudo guardar la nota.", "error");
      return;
    }
    noteForm.reset();
    showAlert("Nota guardada correctamente.");
    await loadDocuments();
  });

  pdfForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearAlert();
    const filesInput = document.getElementById("pdfFiles");
    if (!filesInput.files || !filesInput.files.length) {
      showAlert("Selecciona al menos un archivo PDF.", "error");
      return;
    }
    const formData = new FormData();
    Array.from(filesInput.files).forEach((file) => formData.append("files", file));

    const resp = await fetch("/api/v1/admin/knowledge", {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      showAlert(data.detail || "Error al subir los PDFs.", "error");
      return;
    }
    pdfForm.reset();
    showAlert(`Se procesaron ${(data.created || []).length} archivo(s) PDF.`);
    await loadDocuments();
  });

  editForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearAlert();
    const docId = editIdInput.value;
    const resp = await fetch(`/api/v1/admin/knowledge/${docId}`, {
      method: "PUT",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        title: editTitleInput.value.trim(),
        content: editContentInput.value.trim(),
      }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      showAlert(data.detail || "No se pudo actualizar el registro.", "error");
      return;
    }
    editPanel.classList.add("hidden");
    showAlert("Registro actualizado correctamente.");
    await loadDocuments();
  });

  cancelEditBtn.addEventListener("click", () => {
    editPanel.classList.add("hidden");
  });

  loadDemoHint();
  if (getToken()) {
    setAuthenticated(true);
    loadDocuments();
  }
})();
