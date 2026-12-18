(() => {
  "use strict";

  const MAX_TITLE_LENGTH = 80;

  const state = {
    tasks: [],
    filter: "all",
    isLoading: true,
    loadError: null,
    isSubmitting: false,
  };

  const elements = {
    form: document.getElementById("task-form"),
    title: document.getElementById("title"),
    dueDate: document.getElementById("due-date"),
    addButton: document.getElementById("add-button"),
    addLabel: document.querySelector("#add-button .button-label"),
    formError: document.getElementById("form-error"),
    countAll: document.getElementById("count-all"),
    countOpen: document.getElementById("count-open"),
    countDone: document.getElementById("count-done"),
    filterButtons: Array.from(document.querySelectorAll(".filter")),
    loading: document.getElementById("loading-state"),
    error: document.getElementById("error-state"),
    errorMessage: document.getElementById("error-message"),
    retryButton: document.getElementById("retry-button"),
    empty: document.getElementById("empty-state"),
    emptyTitle: document.getElementById("empty-title"),
    emptyText: document.getElementById("empty-text"),
    list: document.getElementById("task-list"),
    toast: document.getElementById("toast"),
  };

  let toastTimer = null;

  function countCharacters(value) {
    return Array.from(value).length;
  }

  function countTasks() {
    const all = state.tasks.length;
    const done = state.tasks.filter((task) => task.done).length;
    return { all, open: all - done, done };
  }

  function getFilteredTasks() {
    if (state.filter === "open") {
      return state.tasks.filter((task) => !task.done);
    }
    if (state.filter === "done") {
      return state.tasks.filter((task) => task.done);
    }
    return state.tasks;
  }

  function showToast(message, isError = false) {
    elements.toast.textContent = message;
    elements.toast.classList.toggle("is-error", isError);
    elements.toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => {
      elements.toast.classList.remove("is-visible");
    }, 2400);
  }

  function showFormError(message) {
    elements.formError.textContent = message;
    elements.formError.hidden = false;
  }

  function clearFormError() {
    elements.formError.textContent = "";
    elements.formError.hidden = true;
  }

  function updateAddButton() {
    elements.addButton.disabled = state.isSubmitting || state.isLoading;
    elements.addLabel.textContent = state.isSubmitting ? "添加中…" : "添加任务";
  }

  function setSubmitting(isSubmitting) {
    state.isSubmitting = isSubmitting;
    updateAddButton();
  }

  async function api(path, options = {}) {
    let response;

    try {
      response = await fetch(path, {
        cache: "no-store",
        ...options,
        headers: {
          Accept: "application/json",
          ...(options.body ? { "Content-Type": "application/json" } : {}),
          ...(options.headers || {}),
        },
      });
    } catch (error) {
      throw new Error("无法连接服务，请确认后端已启动。");
    }

    if (!response.ok) {
      let data = null;
      try {
        data = await response.json();
      } catch (error) {
        data = null;
      }

      let message = "请求失败，请稍后重试。";
      if (response.status === 422) {
        message = "请检查标题（1–80 字）和日期格式。";
      } else if (response.status === 404) {
        message = data && typeof data.detail === "string"
          ? data.detail
          : "任务不存在，可能已被删除。";
      } else if (response.status >= 500) {
        message = "服务暂时出错，请稍后再试。";
      }

      throw new Error(message);
    }

    if (response.status === 204) {
      return null;
    }

    try {
      return await response.json();
    } catch (error) {
      throw new Error("服务返回了无法解析的数据。");
    }
  }

  function updateFilters() {
    elements.filterButtons.forEach((button) => {
      const isActive = button.dataset.filter === state.filter;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-pressed", isActive ? "true" : "false");
    });
  }

  function renderTask(task) {
    const item = document.createElement("li");
    item.className = "task-item";
    if (task.done) item.classList.add("is-done");
    if (task.pending) item.classList.add("is-pending");
    item.dataset.taskId = String(task.id);

    const checkWrap = document.createElement("label");
    checkWrap.className = "task-check";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = task.done;
    checkbox.disabled = Boolean(task.pending);
    checkbox.setAttribute(
      "aria-label",
      `${task.done ? "取消完成" : "标记完成"}：${task.title}`
    );
    checkbox.addEventListener("change", () => {
      toggleTask(task, checkbox);
    });
    checkWrap.appendChild(checkbox);

    const content = document.createElement("div");
    content.className = "task-main";

    const title = document.createElement("p");
    title.className = "task-title";
    title.textContent = task.title;
    content.appendChild(title);

    if (task.due_date) {
      const meta = document.createElement("p");
      meta.className = "task-meta";

      const date = document.createElement("span");
      date.className = "task-date";
      date.textContent = task.due_date;
      meta.appendChild(date);

      content.appendChild(meta);
    }

    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "delete-button";
    deleteButton.textContent = "删除";
    deleteButton.disabled = Boolean(task.pending);
    deleteButton.setAttribute("aria-label", `删除任务：${task.title}`);
    deleteButton.addEventListener("click", () => {
      deleteTask(task);
    });

    item.append(checkWrap, content, deleteButton);
    return item;
  }

  function render() {
    const counts = countTasks();
    elements.countAll.textContent = String(counts.all);
    elements.countOpen.textContent = String(counts.open);
    elements.countDone.textContent = String(counts.done);

    updateFilters();
    updateAddButton();

    if (state.isLoading) {
      elements.loading.hidden = false;
      elements.error.hidden = true;
      elements.empty.hidden = true;
      elements.list.hidden = true;
      elements.list.replaceChildren();
      return;
    }

    if (state.loadError) {
      elements.loading.hidden = true;
      elements.error.hidden = false;
      elements.errorMessage.textContent = state.loadError;
      elements.empty.hidden = true;
      elements.list.hidden = true;
      elements.list.replaceChildren();
      return;
    }

    elements.loading.hidden = true;
    elements.error.hidden = true;

    const filtered = getFilteredTasks();
    if (filtered.length === 0) {
      elements.empty.hidden = false;
      elements.list.hidden = true;
      elements.list.replaceChildren();

      if (counts.all === 0) {
        elements.emptyTitle.textContent = "还没有任务";
        elements.emptyText.textContent = "写下第一条小事，开始吧。";
      } else {
        elements.emptyTitle.textContent = "这个筛选下没有任务";
        elements.emptyText.textContent = "换个筛选看看，或者添加一条新任务。";
      }
      return;
    }

    elements.empty.hidden = true;
    elements.list.hidden = false;

    const fragment = document.createDocumentFragment();
    filtered.forEach((task) => fragment.appendChild(renderTask(task)));
    elements.list.replaceChildren(fragment);
  }

  async function loadTasks() {
    state.isLoading = true;
    state.loadError = null;
    render();

    try {
      const tasks = await api("/api/tasks");
      state.tasks = Array.isArray(tasks) ? tasks : [];
    } catch (error) {
      state.loadError = error.message;
    } finally {
      state.isLoading = false;
      render();
    }
  }

  async function handleAdd(event) {
    event.preventDefault();

    if (state.isSubmitting || state.isLoading) {
      return;
    }

    const title = elements.title.value.trim();
    const dueDate = elements.dueDate.value || null;

    if (!title) {
      showFormError("标题不能为空，写一件小事吧。");
      elements.title.focus();
      return;
    }

    if (countCharacters(title) > MAX_TITLE_LENGTH) {
      showFormError("标题最多 80 个字，请缩短一点。");
      elements.title.focus();
      return;
    }

    clearFormError();
    setSubmitting(true);

    try {
      const created = await api("/api/tasks", {
        method: "POST",
        body: JSON.stringify({ title, due_date: dueDate }),
      });

      if (state.filter === "done") {
        state.filter = "all";
      }

      state.tasks.unshift(created);
      state.loadError = null;
      elements.title.value = "";
      elements.dueDate.value = "";
      render();
      showToast("任务已添加");
      elements.title.focus();
    } catch (error) {
      showFormError(error.message);
      elements.title.focus();
    } finally {
      setSubmitting(false);
    }
  }

  async function toggleTask(task, checkbox) {
    if (task.pending) {
      return;
    }

    const previousDone = task.done;
    const nextDone = checkbox.checked;
    task.pending = true;
    checkbox.disabled = true;

    try {
      const updated = await api(`/api/tasks/${task.id}`, {
        method: "PATCH",
        body: JSON.stringify({ done: nextDone }),
      });

      Object.assign(task, updated);
      showToast(updated.done ? "已完成" : "已恢复为未完成");
    } catch (error) {
      checkbox.checked = previousDone;
      showToast(error.message, true);
    } finally {
      task.pending = false;
      render();
    }
  }

  async function deleteTask(task) {
    if (task.pending) {
      return;
    }

    const confirmed = window.confirm(`确定删除“${task.title}”吗？\n删除后不能恢复。`);
    if (!confirmed) {
      return;
    }

    task.pending = true;
    render();

    try {
      await api(`/api/tasks/${task.id}`, { method: "DELETE" });
      state.tasks = state.tasks.filter((item) => item.id !== task.id);
      showToast("任务已删除");
    } catch (error) {
      showToast(error.message, true);
    } finally {
      task.pending = false;
      render();
    }
  }

  elements.form.addEventListener("submit", handleAdd);
  elements.title.addEventListener("input", clearFormError);
  elements.dueDate.addEventListener("input", clearFormError);

  elements.filterButtons.forEach((button) => {
    button.addEventListener("click", () => {
      state.filter = button.dataset.filter;
      render();
    });
  });

  elements.retryButton.addEventListener("click", () => {
    loadTasks();
  });

  loadTasks();
})();
