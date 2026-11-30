(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  function setupCompassSearch() {
    const input = $("#compass-search");
    const reset = $("#compass-reset");
    const count = $("#compass-count");
    const empty = $("#compass-empty");
    if (!input) return;

    const filter = () => {
      const query = input.value.trim().toLowerCase();
      let visible = 0;
      $$(".ideology-cell").forEach((cell) => {
        const matches = !query || cell.dataset.search.includes(query);
        cell.hidden = !matches;
        if (matches) visible += 1;
      });
      count.textContent = `${visible} / 64 visible`;
      empty.hidden = visible !== 0;
    };

    input.addEventListener("input", filter);
    reset?.addEventListener("click", () => {
      input.value = "";
      filter();
      input.focus();
    });
  }

  function setupDrawer() {
    const drawer = $("#ideology-drawer");
    if (!drawer) return;

    document.addEventListener("click", (event) => {
      if (event.target.closest("[data-close-drawer]") || event.target === drawer) {
        drawer.replaceChildren();
      }
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && drawer.children.length) drawer.replaceChildren();
    });
    document.body.addEventListener("htmx:afterSwap", (event) => {
      if (event.detail.target?.id === "ideology-drawer") {
        $("[data-close-drawer]", drawer)?.focus();
      }
    });
  }

  function setupQuiz() {
    const form = $("#compass-quiz");
    if (!form) return;
    const steps = $$(".quiz-step", form);
    const progress = $("#quiz-progress");
    const progressLabel = $("#quiz-progress-label");
    let active = 0;

    const answeredCount = () => new Set(
      $$('input[type="radio"]:checked', form).map((input) => input.name),
    ).size;

    const renderProgress = () => {
      const answered = answeredCount();
      progress.style.width = `${(answered / 50) * 100}%`;
      progressLabel.textContent = `${answered} / 50 answered`;
    };

    const showStep = (index) => {
      active = Math.max(0, Math.min(index, steps.length - 1));
      steps.forEach((step, i) => step.classList.toggle("active", i === active));
      steps[active].scrollIntoView({ behavior: "smooth", block: "start" });
      $(".step-head h3", steps[active])?.focus({ preventScroll: true });
    };

    const validateStep = (step) => {
      const groups = [...new Set($$('input[type="radio"]', step).map((input) => input.name))];
      const missing = groups.filter((name) => !form.elements[name]?.value);
      const error = $(".step-error", step);
      error.hidden = missing.length === 0;
      if (missing.length) {
        error.textContent = `Answer ${missing.length} more ${missing.length === 1 ? "statement" : "statements"} to continue.`;
        form.elements[missing[0]]?.[0]?.focus();
      }
      return missing.length === 0;
    };

    form.addEventListener("change", (event) => {
      if (event.target.matches('input[type="radio"]')) {
        $(".step-error", event.target.closest(".quiz-step")).hidden = true;
        renderProgress();
      }
    });

    form.addEventListener("click", (event) => {
      const next = event.target.closest("[data-next-step]");
      const previous = event.target.closest("[data-prev-step]");
      if (next && validateStep(steps[active])) showStep(active + 1);
      if (previous) showStep(active - 1);
    });

    form.addEventListener("submit", (event) => {
      const allAnswered = steps.every((step) => validateStep(step));
      if (!allAnswered) {
        event.preventDefault();
        const firstInvalid = steps.findIndex((step) => !$(".step-error", step).hidden);
        showStep(firstInvalid);
      }
    });

    document.body.addEventListener("htmx:afterSwap", (event) => {
      if (event.detail.target?.id !== "quiz-result") return;
      const result = $("[data-result-coordinates]", event.detail.target);
      if (!result) return;
      const x = Number(result.dataset.x);
      const y = Number(result.dataset.y);
      const marker = $("#compass-marker");
      marker.style.setProperty("--marker-x", `${(x + 10) * 5}%`);
      marker.style.setProperty("--marker-y", `${(10 - y) * 5}%`);
      marker.hidden = false;
      event.detail.target.scrollIntoView({ behavior: "smooth", block: "start" });
    });

    renderProgress();
  }

  function setupResultActions() {
    document.addEventListener("click", async (event) => {
      const copy = event.target.closest("[data-copy-result]");
      const plot = event.target.closest("[data-show-compass]");
      const restart = event.target.closest("[data-restart-quiz]");

      if (copy) {
        const result = copy.closest(".result-card");
        const text = result?.dataset.shareText || "";
        try {
          await navigator.clipboard.writeText(text);
          const previous = copy.textContent;
          copy.textContent = "Copied ✓";
          setTimeout(() => { copy.textContent = previous; }, 1600);
        } catch {
          window.prompt("Copy your result", text);
        }
      }

      if (plot) $("#compass")?.scrollIntoView({ behavior: "smooth", block: "start" });

      if (restart) {
        const form = $("#compass-quiz");
        form?.reset();
        $("#quiz-result")?.replaceChildren();
        $$(".quiz-step", form).forEach((step, index) => step.classList.toggle("active", index === 0));
        $("#quiz-progress").style.width = "0%";
        $("#quiz-progress-label").textContent = "0 / 50 answered";
        $("#quiz")?.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    setupCompassSearch();
    setupDrawer();
    setupQuiz();
    setupResultActions();
  });
})();
