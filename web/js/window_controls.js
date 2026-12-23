(function () {
  "use strict";

  const desktop = document.querySelector(".desktop");
  if (!desktop) {
    return;
  }

  const windows = Array.from(desktop.querySelectorAll(".window"));
  let maximizedWindow = null;
  let resizeScheduled = false;

  function resizeCanvases() {
    if (window.PacketViz && typeof window.PacketViz.resize === "function") {
      window.PacketViz.resize();
    }
    if (window.CwndGraph && typeof window.CwndGraph.resize === "function") {
      window.CwndGraph.resize();
    }
  }

  function scheduleCanvasResize() {
    if (resizeScheduled) {
      return;
    }
    resizeScheduled = true;
    window.requestAnimationFrame(function () {
      resizeScheduled = false;
      resizeCanvases();
    });
  }

  function updateButtons() {
    windows.forEach(function (windowElement) {
      const button = windowElement.querySelector(".window-toggle");
      const title = windowElement.querySelector(".window-title h2").textContent.trim();
      const isMaximized = windowElement === maximizedWindow;
      button.setAttribute("aria-label", (isMaximized ? "Restore " : "Maximize ") + title + " window");
      button.setAttribute("aria-pressed", String(isMaximized));
    });
  }

  function setMaximized(windowElement, restoreFocus) {
    maximizedWindow = windowElement;
    desktop.classList.toggle("is-maximized", Boolean(maximizedWindow));
    windows.forEach(function (item) {
      item.classList.toggle("is-maximized", item === maximizedWindow);
    });
    updateButtons();
    scheduleCanvasResize();

    if (!maximizedWindow && restoreFocus) {
      const button = restoreFocus.querySelector(".window-toggle");
      if (button) {
        button.focus();
      }
    }
  }

  windows.forEach(function (windowElement) {
    const button = windowElement.querySelector(".window-toggle");

    button.addEventListener("click", function () {
      setMaximized(maximizedWindow === windowElement ? null : windowElement, windowElement);
    });

    windowElement.querySelector(".window-title").addEventListener("dblclick", function (event) {
      if (event.target.closest("button, a, input, label, select, textarea")) {
        return;
      }
      setMaximized(maximizedWindow === windowElement ? null : windowElement, windowElement);
    });
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && maximizedWindow) {
      event.preventDefault();
      setMaximized(null, maximizedWindow);
    }
  });

  window.addEventListener("resize", scheduleCanvasResize);
}());
