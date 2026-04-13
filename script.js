/**
 * Smart Study Planner - Shared JavaScript
 * Backend Connected Version (MySQL + Flask)
 * UI kept same
 */

// ============================
// BACKEND URL
// ============================

const API_BASE = "http://127.0.0.1:5000";

// ============================
// DATA MANAGEMENT
// ============================

class TaskManager {
  constructor() {
    this.tasks = [];
  }

  async loadTasks() {
    try {
      const response = await fetch(`${API_BASE}/tasks`);
      const data = await response.json();

      this.tasks = (data || []).map(task => ({
        id: task.id,
        name: task.name,
        subject: task.subject,
        priority: Number(task.priority),
        duration: task.duration,
        deadlineDate: task.deadline_date,
        deadlineTime: task.deadline_time ? String(task.deadline_time).slice(0, 8) : "",
        notes: task.notes || "",
        status: task.status || "todo",
        phoneNumber: task.phone_number || "",
        createdAt: task.created_at || new Date().toISOString()
      }));

      return this.tasks;
    } catch (e) {
      console.error("Failed to load tasks from backend:", e);
      return [];
    }
  }

  async addTask(taskData) {
    try {
      const response = await fetch(`${API_BASE}/add-task`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          name: taskData.name,
          subject: taskData.subject,
          priority: Number(taskData.priority),
          duration: taskData.duration,
          deadline_date: taskData.deadlineDate,
          deadline_time: taskData.deadlineTime,
          notes: taskData.notes || "",
          status: taskData.status || "todo",
          phone_number: taskData.phoneNumber || ""
        })
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Backend save failed");
      }

      await this.loadTasks();
      return result;
    } catch (e) {
      console.error("Failed to add task:", e);
      return null;
    }
  }

  async updateTask(id, updates) {
    try {
      const response = await fetch(`${API_BASE}/update-task/${id}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          name: updates.name,
          subject: updates.subject,
          priority: updates.priority,
          duration: updates.duration,
          deadline_date: updates.deadlineDate,
          deadline_time: updates.deadlineTime,
          notes: updates.notes,
          status: updates.status || "todo",
          phone_number: updates.phoneNumber || ""
        })
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Update failed");
      }

      await this.loadTasks();
      return result;
    } catch (e) {
      console.error("Failed to update task:", e);
      return null;
    }
  }

  async deleteTask(id) {
    try {
      const response = await fetch(`${API_BASE}/delete-task/${id}`, {
        method: "DELETE"
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Delete failed");
      }

      await this.loadTasks();
      return result;
    } catch (e) {
      console.error("Failed to delete task:", e);
      return null;
    }
  }

  async markTaskDone(id) {
    const task = this.tasks.find(t => Number(t.id) === Number(id));
    if (!task) return null;

    return await this.updateTask(id, {
      ...task,
      status: "completed"
    });
  }

  getAllTasks() {
    return [...this.tasks];
  }

  getHighPriorityTasks(limit = 3) {
    return this.tasks
      .filter(task => Number(task.priority) === 1 && task.status !== "completed")
      .sort((a, b) => new Date(`${a.deadlineDate}T${a.deadlineTime || "23:59:00"}`) - new Date(`${b.deadlineDate}T${b.deadlineTime || "23:59:00"}`))
      .slice(0, limit);
  }

  getRecentTasks(limit = 5) {
    return [...this.tasks]
      .sort((a, b) => Number(b.id) - Number(a.id))
      .slice(0, limit);
  }

  getTodayTasks() {
    const today = formatLocalDate(new Date());
    return this.tasks
      .filter(task => task.deadlineDate === today && task.status !== "completed")
      .sort((a, b) => (a.deadlineTime || "23:59:00").localeCompare(b.deadlineTime || "23:59:00"));
  }

  getStats() {
    const total = this.tasks.length;
    const completed = this.tasks.filter(t => t.status === "completed").length;
    const highPriority = this.tasks.filter(t => Number(t.priority) === 1 && t.status !== "completed").length;

    return {
      total,
      completed,
      highPriority,
      pending: total - completed
    };
  }
}

// ============================
// SORTING ALGORITHMS
// ============================

function bubbleSort(arr, compareFn) {
  const n = arr.length;
  for (let i = 0; i < n - 1; i++) {
    for (let j = 0; j < n - i - 1; j++) {
      if (compareFn(arr[j], arr[j + 1]) > 0) {
        [arr[j], arr[j + 1]] = [arr[j + 1], arr[j]];
      }
    }
  }
  return arr;
}

function selectionSort(arr, compareFn) {
  const n = arr.length;
  for (let i = 0; i < n - 1; i++) {
    let minIdx = i;
    for (let j = i + 1; j < n; j++) {
      if (compareFn(arr[j], arr[minIdx]) < 0) {
        minIdx = j;
      }
    }
    if (minIdx !== i) {
      [arr[i], arr[minIdx]] = [arr[minIdx], arr[i]];
    }
  }
  return arr;
}

function insertionSort(arr, compareFn) {
  const n = arr.length;
  for (let i = 1; i < n; i++) {
    let key = arr[i];
    let j = i - 1;

    while (j >= 0 && compareFn(key, arr[j]) < 0) {
      arr[j + 1] = arr[j];
      j--;
    }
    arr[j + 1] = key;
  }
  return arr;
}

// ============================
// UI HELPERS
// ============================

class UIHelpers {
  static showNotification(message, type = "info") {
    const notification = document.createElement("div");
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
      <div class="notification-content">
        <span class="notification-icon">
          ${type === "success" ? "✅" : type === "error" ? "❌" : "ℹ️"}
        </span>
        <span class="notification-message">${message}</span>
      </div>
    `;

    document.body.appendChild(notification);

    setTimeout(() => notification.classList.add("show"), 100);

    setTimeout(() => {
      notification.classList.remove("show");
      setTimeout(() => {
        if (notification.parentNode) {
          notification.parentNode.removeChild(notification);
        }
      }, 300);
    }, 3000);
  }
}

// ============================
// GLOBAL INSTANCES
// ============================

const taskManager = new TaskManager();
window.taskManager = taskManager;
window.TaskManager = TaskManager;

window.editTask = function(taskId) {
  window.location.href = `task.html?edit=${taskId}`;
};

window.markTaskDone = async function(taskId) {
  await taskManager.markTaskDone(taskId);
  UIHelpers.showNotification("Task marked as completed!", "success");
  location.reload();
};

window.deleteTask = async function(taskId) {
  if (confirm("Are you sure you want to delete this task?")) {
    await taskManager.deleteTask(taskId);
    UIHelpers.showNotification("Task deleted successfully!", "success");
    location.reload();
  }
};

// ============================
// UTILITY FUNCTIONS
// ============================

function formatTime(timeString) {
  if (!timeString) return "";
  const [hours, minutes] = timeString.split(":");
  const date = new Date();
  date.setHours(hours, minutes);
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function isOverdue(dateString, timeString) {
  if (!dateString || !timeString) return false;
  const deadline = new Date(`${dateString}T${timeString}`);
  return deadline < new Date();
}

function formatLocalDate(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

// ============================
// TODAY PLANNER + NOTIFS
// ============================

function renderTodayPlanner() {
  const container = document.getElementById("todayPlannerList");
  if (!container) return;

  const todayTasks = taskManager.getTodayTasks();

  if (todayTasks.length === 0) {
    container.innerHTML = `
      <div style="padding:12px;background:var(--warm-50,#FFF3E8);border-radius:12px;font-weight:700;color:var(--text2);">
        🎉 No tasks planned for today!
      </div>
    `;
    return;
  }

  container.innerHTML = todayTasks.map(task => `
    <div style="padding:.8rem 1rem;border:1.5px solid var(--border,#FFE0C8);border-radius:12px;background:var(--warm-50,#FFF8F1);margin-bottom:.7rem;">
      <div style="font-weight:800;color:var(--text);">${task.name}</div>
      <div style="font-size:.82rem;color:var(--text3);margin-top:3px;">
        📚 ${task.subject || "General"} ${task.deadlineTime ? "• ⏰ " + formatTime(task.deadlineTime) : ""}
      </div>
    </div>
  `).join("");
}

function requestNotificationPermission() {
  if ("Notification" in window && Notification.permission !== "granted") {
    Notification.requestPermission().then(permission => {
      console.log("Notification permission:", permission);
    });
  }
}

function showBrowserNotification(title, body) {
  if ("Notification" in window && Notification.permission === "granted") {
    new Notification(title, {
      body: body,
      icon: "https://cdn-icons-png.flaticon.com/512/3062/3062634.png"
    });
  }
}

function startSmartNotifications() {
  requestNotificationPermission();
}

// ============================
// PAGE LOAD
// ============================

document.addEventListener("DOMContentLoaded", async function () {
  await taskManager.loadTasks();
  startSmartNotifications();
  renderTodayPlanner();
});
