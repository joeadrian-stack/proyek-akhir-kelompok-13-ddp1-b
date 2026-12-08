(function () {
  const searchInput = document.querySelector("#task-search");
  const cards = Array.from(document.querySelectorAll("[data-task-card]"));
  const filterButtons = Array.from(document.querySelectorAll("[data-filter]"));
  const emptyState = document.querySelector("[data-filter-empty]");
  const resultCount = document.querySelector("[data-result-count]");

  if (!searchInput || cards.length === 0) {
    return;
  }

  let activeFilter = "all";

  function updateTasks() {
    const query = searchInput.value.trim().toLocaleLowerCase();
    let visibleCount = 0;

    cards.forEach((card) => {
      const matchesQuery = card.dataset.search.includes(query);
      const matchesFilter =
        activeFilter === "all" ||
        (activeFilter === "overdue"
          ? card.dataset.overdue === "true"
          : card.dataset.status === activeFilter);
      const isVisible = matchesQuery && matchesFilter;

      card.hidden = !isVisible;
      if (isVisible) {
        visibleCount += 1;
      }
    });

    if (emptyState) {
      emptyState.hidden = visibleCount > 0;
    }

    if (resultCount) {
      resultCount.textContent =
        "Menampilkan " + visibleCount + " dari " + cards.length + " tugas";
    }
  }

  filterButtons.forEach((button) => {
    button.addEventListener("click", () => {
      activeFilter = button.dataset.filter;
      filterButtons.forEach((item) => {
        const isActive = item === button;
        item.classList.toggle("is-active", isActive);
        item.setAttribute("aria-pressed", String(isActive));
      });
      updateTasks();
    });
  });

  searchInput.addEventListener("input", updateTasks);

  document.addEventListener("keydown", (event) => {
    if (
      event.key === "/" &&
      !event.ctrlKey &&
      !event.metaKey &&
      !event.altKey &&
      !["INPUT", "TEXTAREA", "SELECT"].includes(
        document.activeElement.tagName
      )
    ) {
      event.preventDefault();
      searchInput.focus();
    }
  });
})();