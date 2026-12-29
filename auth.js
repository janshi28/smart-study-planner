const nativeFetch = window.fetch.bind(window);

async function getCsrfToken() {
  const response = await nativeFetch("/auth/csrf", { credentials: "same-origin" });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.error || "Could not start a secure session");
  }
  const data = await response.json();
  return data.csrf_token;
}

window.fetch = async function(input, options = {}) {
  const requestUrl = input instanceof Request ? input.url : String(input);
  const url = new URL(requestUrl, window.location.href);
  const method = (options.method || (input instanceof Request ? input.method : "GET")).toUpperCase();
  const init = { ...options, credentials: options.credentials || "same-origin" };

  if (url.origin === window.location.origin && ["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const headers = new Headers(options.headers || (input instanceof Request ? input.headers : undefined));
    headers.set("X-CSRF-Token", await getCsrfToken());
    init.headers = headers;
  }

  const response = await nativeFetch(input, init);
  if (response.status === 401 && !url.pathname.startsWith("/auth/")) {
    window.location.replace("/auth.html");
  }
  return response;
};

window.escapeHtml = function(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character]);
};

document.addEventListener("DOMContentLoaded", async () => {
  const path = window.location.pathname;
  const authPage = path.endsWith("/auth.html") || path.endsWith("/register.html");
  try {
    const response = await nativeFetch("/auth/me", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Could not check login");
    const user = await response.json();
    window.SSP_AUTH_STATE = user;
    document.dispatchEvent(new CustomEvent("ssp:auth-state", { detail: user }));

    if (authPage) {
      if (user.authenticated) window.location.replace("/");
      return;
    }

    if (!user.authenticated) {
      window.location.replace("/auth.html");
      return;
    }

    const nav = document.querySelector(".sidebar-nav");
    if (!nav) return;

    const account = document.createElement("div");
    account.className = "nav-account";
    account.style.cssText = "margin:1rem .5rem 0;padding:.7rem;border-top:1px solid var(--border);";
    const email = document.createElement("div");
    email.className = "nav-section-label";
    email.textContent = user.email;
    account.appendChild(email);

    const logout = document.createElement("button");
    logout.type = "button";
    logout.className = "nav-link";
    logout.textContent = "Log out";
    logout.addEventListener("click", async () => {
      try {
        const result = await window.fetch("/auth/logout", { method: "POST" });
        if (!result.ok) throw new Error("Could not log out");
        window.location.replace("/auth.html");
      } catch (error) {
        console.error("Logout failed:", error);
        logout.textContent = "Logout failed — try again";
      }
    });
    account.appendChild(logout);
    nav.appendChild(account);
  } catch (error) {
    console.error("Authentication check failed:", error);
  }
});
