(() => {
  const table = document.getElementById("external-links-table");
  if (!table || !window.fetch) return;

  const pendingChecks = new WeakMap();
  let saving = false;

  const failureIndicators = new WeakMap();

  function updateFailureIndicator(form) {
    const indicator = failureIndicators.get(form);
    const error = form.querySelector(".usa-error-message");
    const collapsed = !form.closest("details").open;
    indicator.textContent = collapsed && !error.hidden ? " Save error" : "";
  }

  for (const form of table.querySelectorAll("[data-link-edit]")) {
    const disclosure = form.closest("details");
    const indicator = document.createElement("span");
    indicator.className = "text-error";
    indicator.setAttribute("aria-live", "polite");
    disclosure.querySelector("summary").append(indicator);
    failureIndicators.set(form, indicator);
    disclosure.addEventListener("toggle", () => updateFailureIndicator(form));
  }

  async function submit(form, body) {
    const response = await fetch(form.action, {
      method: "POST",
      headers: { Accept: "application/json" },
      body,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "");
    return data;
  }

  function showError(form, message) {
    const input = form.elements.destination;
    const error = form.querySelector(".usa-error-message");
    error.hidden = !message;
    error.textContent = message;
    updateFailureIndicator(form);
    input.classList.toggle("usa-input--error", Boolean(message));
    input.labels[0].classList.toggle("usa-label--error", Boolean(message));
    if (message) {
      input.setAttribute("aria-invalid", "true");
      input.setAttribute("aria-describedby", error.id);
    } else {
      input.removeAttribute("aria-invalid");
      input.removeAttribute("aria-describedby");
    }
  }

  function showConfirmation() {
    const feedback = document.getElementById("link-save-feedback");
    const template = document.getElementById("link-save-confirmation");
    feedback.replaceChildren(template.content.cloneNode(true));
    feedback.querySelector(".usa-alert--fixed").dispatchEvent(
      new Event("nofo:show-fixed-alert", { bubbles: true }),
    );
  }

  function refreshTokens(form, saved) {
    const previousRevision = form.dataset.revision;
    for (const [id, token] of Object.entries(saved.tokens)) {
      const relatedForm = document.getElementById(id)?.querySelector("[data-link-edit]");
      if (relatedForm?.dataset.revision === previousRevision) {
        relatedForm.elements.occurrence.value = token;
        relatedForm.dataset.revision = saved.revision;
      }
    }
  }

  async function checkDestination(form, row, token) {
    const status = row.querySelector("[data-link-status]");
    const redirects = row.querySelector("[data-link-redirect]");
    const check = Symbol();
    pendingChecks.set(row, check);
    status.textContent = "Checking…";
    const body = new FormData();
    body.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
    body.set("action", "check");
    body.set("check_token", token);
    try {
      const result = await submit(form, body);
      if (pendingChecks.get(row) !== check) return;
      status.textContent = result.status || "Couldn’t check";
      if (result.status) {
        const icon = document.createElement("span");
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = result.status < 300 ? " 🟢" : result.status < 400 ? " 🔵"
          : result.status < 500 ? " ⛔️" : " 🟠";
        status.append(icon);
      }
      redirects.textContent = result.redirected ? "Yes" : "";
    } catch {
      if (pendingChecks.get(row) === check) status.textContent = "Couldn’t check";
    }
  }

  table.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.matches("[data-link-edit]")) return;
    event.preventDefault();
    if (saving) return;

    const row = form.closest("tr");
    const disclosure = form.closest("details");
    const buttons = table.querySelectorAll("[data-link-edit] button[type=submit]");
    const input = form.elements.destination;
    const body = new FormData(form);
    showError(form, "");
    saving = true;
    input.readOnly = true;
    buttons.forEach((button) => button.setAttribute("aria-disabled", "true"));
    form.setAttribute("aria-busy", "true");
    let saved;
    try {
      saved = await submit(form, body);
      refreshTokens(form, saved);
      input.value = saved.url;
      const link = row.querySelector("[data-link-destination]");
      link.href = saved.url;
      link.textContent = saved.url;
      row.querySelector("[data-link-domain]").textContent = saved.domain;
      row.querySelector("[data-link-status]").textContent = "";
      row.querySelector("[data-link-redirect]").textContent = "";
      pendingChecks.delete(row);
      const restoreFocus = disclosure.contains(document.activeElement);
      disclosure.open = false;
      if (restoreFocus) disclosure.querySelector("summary").focus({ preventScroll: true });
      showConfirmation();
    } catch (error) {
      showError(form, error.message && !(error instanceof SyntaxError) && !(error instanceof TypeError)
        ? error.message : "Couldn’t confirm the save. Please try again.");
    } finally {
      form.removeAttribute("aria-busy");
      input.readOnly = false;
      buttons.forEach((button) => button.removeAttribute("aria-disabled"));
      saving = false;
    }
    if (saved?.check_token) void checkDestination(form, row, saved.check_token);
  });
})();
