const API_CANDIDATES = [
  "http://127.0.0.1:8013",
  "http://localhost:8013",
  "http://127.0.0.1:8000",
  "http://localhost:8000",
  localStorage.getItem("apiBase"),
  "http://127.0.0.1:8010",
  "http://localhost:8010",
  "http://127.0.0.1:8011",
  "http://localhost:8011",
].filter(Boolean);

function $(id) {
  return document.getElementById(id);
}

function showToast(message, type = "info") {
  const toast = $("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.className = `toast ${type}`;
  setTimeout(() => toast.classList.add("hidden"), 3500);
}

function getToken() {
  return localStorage.getItem("token");
}

function getAdminToken() {
  return localStorage.getItem("adminToken");
}

function getUser() {
  try {
    return JSON.parse(localStorage.getItem("user") || "null");
  } catch {
    return null;
  }
}

function authHeaders(admin = false) {
  const token = admin ? getAdminToken() : getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

function isAuthError(message) {
  return /invalid|expired|token|user access|required/i.test(message || "");
}

function clearUserSession() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
}

async function apiFetch(path, options = {}) {
  let lastError = null;
  for (const baseUrl of API_CANDIDATES) {
    try {
      const response = await fetch(`${baseUrl}${path}`, {
        ...options,
        headers: {
          "Content-Type": "application/json",
          ...(options.headers || {}),
        },
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const message = data.detail || "Request failed";
        if (response.status === 401 || response.status === 403) {
          throw new Error(message);
        }
        throw new Error(message);
      }
      localStorage.setItem("apiBase", baseUrl);
      return data;
    } catch (error) {
      lastError = error;
      if (isAuthError(error.message)) throw error;
    }
  }
  throw new Error(`API not reachable. Start backend on port 8000 or 8010. ${lastError?.message || ""}`.trim());
}

function updateNav() {
  const user = getUser();
  const loginLink = $("loginLink");
  const logoutBtn = $("logoutBtn");
  if (loginLink) loginLink.classList.toggle("hidden", Boolean(user));
  if (logoutBtn) logoutBtn.classList.toggle("hidden", !user);
}

function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  showToast("Logged out", "success");
  setTimeout(() => (window.location.href = "index.html"), 500);
}

document.addEventListener("DOMContentLoaded", () => {
  updateNav();
  const logoutBtn = $("logoutBtn");
  if (logoutBtn) logoutBtn.addEventListener("click", logout);

  const loginForm = $("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const data = await apiFetch("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({ email: $("email").value, password: $("password").value }),
        });
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("user", JSON.stringify(data.user));
        showToast("Login successful", "success");
        setTimeout(() => (window.location.href = "index.html"), 700);
      } catch (error) {
        showToast(error.message, "error");
      }
    });
  }

  const registerForm = $("registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const data = await apiFetch("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({ name: $("name").value, email: $("email").value, password: $("password").value }),
        });
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("user", JSON.stringify(data.user));
        showToast("Account created", "success");
        setTimeout(() => (window.location.href = "index.html"), 700);
      } catch (error) {
        showToast(error.message, "error");
      }
    });
  }
});
