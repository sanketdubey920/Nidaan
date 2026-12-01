/* External CSP-compliant UI script for NIDAAN SSR pages. */

document.addEventListener("DOMContentLoaded", () => {
  const weekSlider = document.getElementById("week-slider");
  const weekVal = document.getElementById("week-val");
  if (weekSlider && weekVal) {
    weekSlider.addEventListener("input", () => {
      weekVal.textContent = weekSlider.value;
    });
  }

  const printBtn = document.getElementById("print-brief-btn");
  if (printBtn) {
    printBtn.addEventListener("click", () => window.print());
  }

  const feedbackForm = document.getElementById("feedback-form");
  if (feedbackForm) {
    const caseId = feedbackForm.dataset.caseId || "";
    const reasonEl = document.getElementById("fb-reason");
    const completedEl = document.getElementById("fb-completed");
    const statusEl = document.getElementById("fb-status");

    feedbackForm.querySelectorAll("[data-decision]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const decision = btn.getAttribute("data-decision");
        const reason = reasonEl ? reasonEl.value.trim() : "";
        const completed = completedEl ? Boolean(completedEl.checked) : false;
        if (!statusEl) return;
        if (reason.length < 3) {
          statusEl.textContent = "Please enter a reason (at least 3 characters).";
          return;
        }
        const resp = await fetch(`/api/cases/${encodeURIComponent(caseId)}/feedback`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ decision, reason, action_completed: completed }),
        });
        const data = await resp.json();
        statusEl.textContent = resp.ok
          ? `Saved: ${data.decision} (${data.timestamp})`
          : data.detail || "Error saving feedback.";
      });
    });
  }

  const intakeBtn = document.getElementById("intake-check-btn");
  if (intakeBtn) {
    intakeBtn.addEventListener("click", async () => {
      const wardEl = document.getElementById("in-ward");
      const serviceEl = document.getElementById("in-service");
      const textEl = document.getElementById("in-text");
      const outEl = document.getElementById("intake-result");
      if (!wardEl || !serviceEl || !textEl || !outEl) return;

      const resp = await fetch("/api/intake/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ward: wardEl.value,
          service_category: serviceEl.value,
          text: textEl.value.trim(),
        }),
      });
      const data = await resp.json();
      outEl.textContent = resp.ok
        ? `${data.message} (similarity=${data.similarity ?? 0})`
        : data.detail || "Validation error";
    });
  }
});
