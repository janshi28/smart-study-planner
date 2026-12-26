/**
 * Shared browser utilities.
 * Tasks and weekly plans are stored through Flask/MySQL.
 * Timer statistics are stored locally by study-timer.html.
 */

function requestNotificationPermission() {
  if ("Notification" in window && Notification.permission !== "granted") {
    Notification.requestPermission().catch(() => {});
  }
}

function showBrowserNotification(title, body) {
  if ("Notification" in window && Notification.permission === "granted") {
    new Notification(title, { body });
  }
}

window.requestNotificationPermission = requestNotificationPermission;
window.showBrowserNotification = showBrowserNotification;
