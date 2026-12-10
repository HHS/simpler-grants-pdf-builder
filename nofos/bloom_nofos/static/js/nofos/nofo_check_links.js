(() => {
  const table = document.getElementById("external-links-table");
  if (!table || !window.fetch) return;

  const pendingChecks = new WeakMap();
  let saving = false;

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

  function showConfirmation(row) {
    const confirmation = row.querySelector("[data-link-confirmation]");
    // This markup contains only fixed UI text.
    confirmation.innerHTML = `
      <div class="usa-alert usa-alert--success usa-alert--slim margin-top-1">
        <div class="usa-alert__body"><p class="usa-alert__text">Link updated.</p></div>
      </div>`;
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
    const confirmation = row.querySelector("[data-link-confirmation]");
    confirmation.textContent = "";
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
      showConfirmation(row);
    } catch (error) {
      showError(form, error.message && !(error instanceof SyntaxError) && !(error instanceof TypeError)
        ? error.message : "Couldn’t confirm the save. Verify the current destination before trying again.");
    } finally {
      form.removeAttribute("aria-busy");
      input.readOnly = false;
      buttons.forEach((button) => button.removeAttribute("aria-disabled"));
      saving = false;
    }
    if (saved?.check_token) void checkDestination(form, row, saved.check_token);
  });
})();
