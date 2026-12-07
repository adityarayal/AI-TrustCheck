/**
 * Interactive AI Verification Checklist persistence and progress bar updates.
 */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const checkboxes = Array.from(document.querySelectorAll(".checklist-checkbox"));
    const progressBar = document.getElementById("checklist-progress-bar");
    const progressFill = document.getElementById("checklist-progress-fill");
    const countLabel = document.getElementById("checklist-count-label");
    const percentLabel = document.getElementById("checklist-percent-label");
    const completeBanner = document.getElementById("checklist-complete-banner");
    const saveStatus = document.getElementById("checklist-save-status");
    const resetBtn = document.getElementById("reset-checklist-btn");

    if (checkboxes.length === 0) {
      return;
    }

    function getCheckedIds() {
      return checkboxes
        .filter(function (cb) {
          return cb.checked;
        })
        .map(function (cb) {
          return cb.value;
        });
    }

    function updateProgressUI(completedIds) {
      const total = checkboxes.length;
      const done = completedIds.length;
      const pct = total > 0 ? Math.round((done / total) * 100) : 0;

      if (progressFill) {
        progressFill.style.width = `${pct}%`;
      }
      if (progressBar) {
        progressBar.setAttribute("aria-valuenow", String(pct));
      }
      if (countLabel) {
        countLabel.textContent = `${done}/${total}`;
      }
      if (percentLabel) {
        percentLabel.textContent = String(pct);
      }
      if (completeBanner) {
        completeBanner.classList.toggle("hidden", done !== total);
      }
    }

    async function persistChecklist(completedIds) {
      if (saveStatus) {
        saveStatus.textContent = "Saving progress...";
      }
      try {
        const res = await fetch("/api/checklist", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": window.TrustCheck.getCsrfToken(),
          },
          body: JSON.stringify({ completed_items: completedIds }),
        });

        const data = await res.json().catch(function () {
          return {};
        });

        if (!res.ok) {
          if (saveStatus) {
            saveStatus.textContent = data.error || "Could not save checklist progress.";
          }
          return;
        }
        if (saveStatus) {
          saveStatus.textContent = "Progress saved to your account.";
        }
      } catch (err) {
        if (saveStatus) {
          saveStatus.textContent = "Network error while saving progress. Please retry.";
        }
      }
    }

    checkboxes.forEach(function (cb) {
      cb.addEventListener("change", function () {
        const checkedIds = getCheckedIds();
        updateProgressUI(checkedIds);
        persistChecklist(checkedIds);
      });
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        if (!window.confirm("Reset all verification checklist items?")) {
          return;
        }
        checkboxes.forEach(function (cb) {
          cb.checked = false;
        });
        updateProgressUI([]);
        persistChecklist([]);
      });
    }
  });
})();
