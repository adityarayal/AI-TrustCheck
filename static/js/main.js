/**
 * Shared UI interactions for AI TrustCheck:
 * - Responsive mobile sidebar drawer with keyboard Escape support
 * - Helper to retrieve CSRF token from meta tag
 */

(function () {
  "use strict";

  function initSidebarToggle() {
    const toggleBtn = document.getElementById("mobile-menu-toggle");
    const sidebar = document.getElementById("app-sidebar");
    const backdrop = document.getElementById("sidebar-backdrop");

    if (!toggleBtn || !sidebar || !backdrop) {
      return;
    }

    function openSidebar() {
      sidebar.classList.add("open");
      backdrop.classList.add("open");
      toggleBtn.setAttribute("aria-expanded", "true");
    }

    function closeSidebar() {
      sidebar.classList.remove("open");
      backdrop.classList.remove("open");
      toggleBtn.setAttribute("aria-expanded", "false");
    }

    toggleBtn.addEventListener("click", function () {
      const isOpen = sidebar.classList.contains("open");
      if (isOpen) {
        closeSidebar();
      } else {
        openSidebar();
      }
    });

    backdrop.addEventListener("click", closeSidebar);

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && sidebar.classList.contains("open")) {
        closeSidebar();
        toggleBtn.focus();
      }
    });
  }

  window.TrustCheck = window.TrustCheck || {};
  window.TrustCheck.getCsrfToken = function () {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  };

  document.addEventListener("DOMContentLoaded", initSidebarToggle);
})();
