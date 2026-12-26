/**
 * Smart Study Planner - Unified Utils
 * Shared browser utilities
 * NO backend dependencies
 */

// ============================
// DATE & TIME UTILITIES
// ============================

/**
 * Format date to YYYY-MM-DD
 */
function formatLocalDate(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

/**
 * Get today's date as YYYY-MM-DD
 */
function getTodayDate() {
  return formatLocalDate(new Date());
}

/**
 * Get the Monday of current week
 */
function getCurrentWeekMonday() {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const day = today.getDay();
  const diff = day === 0 ? -6 : 1 - day;
  const monday = new Date(today);
  monday.setDate(today.getDate() + diff);
  return monday;
}

/**
 * Get week start date (Monday) as YYYY-MM-DD
 */
function getWeekStartDate() {
  return formatLocalDate(getCurrentWeekMonday());
}

/**
 * Format time for display (HH:MM)
 */
function formatTime(timeString) {
  if (!timeString) return "";
  const [hours, minutes] = timeString.split(":");
  const date = new Date();
  date.setHours(hours, minutes);
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

/**
 * Check if deadline is overdue
 */
function isOverdue(dateString, timeString) {
  if (!dateString || !timeString) return false;
  const deadline = new Date(`${dateString}T${timeString}`);
  return deadline < new Date();
}

/**
 * Check if deadline is today
 */
function isToday(dateString) {
  if (!dateString) return false;
  return dateString === getTodayDate();
}

/**
 * Compare two dates (YYYY-MM-DD format)
 */
function compareDate(date1, date2) {
  return date1.localeCompare(date2);
}

/**
 * Get all 7 days of the current week with dates
 */
function getWeekDates() {
  const dayNames = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
  const monday = getCurrentWeekMonday();
  const weekDates = {};

  dayNames.forEach((day, i) => {
    const d = new Date(monday);
    d.setDate(monday.getDate() + i);
    weekDates[day] = {
      full: formatLocalDate(d),
      display: d.toLocaleDateString("en-GB", { day: "numeric", month: "short" })
    };
  });

  return weekDates;
}

// ============================
// UI NOTIFICATIONS
// ============================

function showNotification(message, type = "info") {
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

// ============================
// GLOBAL UTILITIES
// ============================

// Make available globally
window.showNotification = showNotification;
window.formatLocalDate = formatLocalDate;
window.getTodayDate = getTodayDate;
window.formatTime = formatTime;
window.isOverdue = isOverdue;
window.isToday = isToday;
window.getWeekDates = getWeekDates;
window.getWeekStartDate = getWeekStartDate;
