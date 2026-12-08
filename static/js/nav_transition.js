(() => {
  const nav = document.querySelector(".main-nav");
  if (!nav) return;

  const themeToggle = document.querySelector("[data-theme-toggle]");
  const themeIcon = themeToggle?.querySelector(".theme-toggle-icon");
  const themeLabel = themeToggle?.querySelector(".theme-toggle-label");
  const currentTheme = document.documentElement.dataset.theme === "dark";
  const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)",
  );

  const updateThemeButton = (isDark) => {
    if (!themeToggle || !themeIcon || !themeLabel) return;
    const nextMode = isDark ? "terang" : "gelap";
    themeToggle.setAttribute("aria-label", `Aktifkan mode ${nextMode}`);
    themeToggle.setAttribute("aria-pressed", String(isDark));
    themeToggle.title = `Aktifkan mode ${nextMode}`;
    themeToggle.classList.toggle("is-dark", isDark);
    themeIcon.textContent = isDark ? "☀" : "☾";
    themeLabel.textContent = isDark ? "Terang" : "Gelap";
  };

  updateThemeButton(currentTheme);
  themeToggle?.addEventListener("click", () => {
    const isDark = document.documentElement.dataset.theme !== "dark";
    const theme = isDark ? "dark" : "light";
    const applyTheme = () => {
      document.documentElement.dataset.theme = theme;
      updateThemeButton(isDark);

      try {
        window.localStorage.setItem("coolya-theme", theme);
      } catch (error) {
        console.error("Could not save the theme preference.", error);
      }
    };

    if (
      !prefersReducedMotion.matches &&
      typeof document.startViewTransition === "function"
    ) {
      document.startViewTransition(applyTheme);
    } else {
      applyTheme();
    }
  });

  const duration = 120;
  const easing = "cubic-bezier(0.22, 1, 0.36, 1)";
  let navigationPending = false;

  nav.addEventListener("click", (event) => {
    const link =
      event.target instanceof Element ? event.target.closest("a") : null;
    if (
      !link ||
      !nav.contains(link) ||
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey ||
      link.hasAttribute("download") ||
      (link.target && link.target !== "_self")
    ) {
      return;
    }

    const destination = new URL(link.href, window.location.href);
    if (
      destination.origin !== window.location.origin ||
      destination.href === window.location.href
    ) {
      return;
    }

    const activeLink = nav.querySelector("a.is-active");
    if (activeLink === link) return;

    event.preventDefault();
    if (navigationPending) return;
    navigationPending = true;

    if (activeLink) activeLink.classList.add("is-transitioning-out");
    link.classList.add("is-transitioning-in");

    if (!prefersReducedMotion.matches) {
      const currentIndicator = nav.querySelector(".nav-indicator");
      if (currentIndicator) {
        const preview = currentIndicator.cloneNode(true);
        preview.style.setProperty("view-transition-name", "none");
        preview.style.setProperty("visibility", "hidden");
        link.append(preview);
        const destinationRect = preview.getBoundingClientRect();
        preview.remove();

        const currentRect = currentIndicator.getBoundingClientRect();
        const scaleX = destinationRect.width / currentRect.width;
        const translateX = destinationRect.left - currentRect.left;
        const translateY = destinationRect.top - currentRect.top;

        if (typeof currentIndicator.animate === "function") {
          currentIndicator.animate(
            [
              { transform: "translate(0, 0) scaleX(1)" },
              {
                transform: `translate(${translateX}px, ${translateY}px) scaleX(${scaleX})`,
              },
            ],
            { duration, easing, fill: "forwards" },
          );
        }
      } else {
        const indicator = document.createElement("span");
        indicator.className = "nav-indicator";
        indicator.setAttribute("aria-hidden", "true");
        link.append(indicator);
        if (typeof indicator.animate === "function") {
          indicator.animate(
            [{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }],
            { duration, easing, fill: "forwards" },
          );
        }
      }
    }

    window.setTimeout(
      () => window.location.assign(destination.href),
      prefersReducedMotion.matches ? 0 : duration,
    );
  });
})();
