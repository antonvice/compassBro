import { scoreAnswers } from "./scoring.mjs";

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
        cell.classList.toggle("is-filtered", !matches);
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
    $(".compass-grid").addEventListener("click", (event) => {
      const cell = event.target.closest("[data-ideology]");
      if (!cell) return;
      const detail = document.getElementById(`detail-${cell.dataset.ideology}`);
      drawer.replaceChildren(detail.content.cloneNode(true));
      drawer.showModal();
    });
    drawer.addEventListener("click", (event) => {
      if (event.target.closest("[data-close-drawer]") || event.target === drawer) {
        drawer.close();
      }
    });
    drawer.addEventListener("close", () => drawer.replaceChildren());
  }

  function explanation({ x, y }) {
    const economic = Math.abs(x) < 1
      ? "Your economic answers nearly cancel. Market freedom and collective provision have comparable pull."
      : x < 0
        ? "Public guarantees, economic equality, regulation, or worker power outweighed your market-oriented answers."
        : "Markets, private property, competition, or limits on redistribution outweighed your economically egalitarian answers.";
    const vertical = Math.abs(y) < 1
      ? "On power and freedom, your answers sit close to the midpoint."
      : y < 0
        ? "Civil liberty, privacy, autonomy, and decentralization outweighed order-first uses of authority."
        : "Order, security, hierarchy, or coordinated public power outweighed your liberty-first answers.";
    return `${economic} ${vertical}`;
  }

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function renderResult(panel, result, questionCount) {
    const card = $("#result-template").content.firstElementChild.cloneNode(true);
    const setText = (selector, text) => { $(selector, card).textContent = text; };
    const signed = (value) => `${value >= 0 ? "+" : ""}${value.toFixed(1)}`;
    const { x, y, nearest } = result;
    const xPercent = `${(x + 10) * 5}%`;
    const yPercent = `${(10 - y) * 5}%`;
    const xLabel = `Economic ${signed(x)}`;
    const yLabel = `Authority ${signed(y)}`;

    setText(".stamp", `${result.answered} / ${questionCount} answers mapped`);
    setText(".result-hero h3", result.headline);
    setText(".result-lede strong", nearest[0].name);
    setText("[data-economic]", `${xLabel} · ${result.economicLabel}`);
    setText("[data-authority]", `${yLabel} · ${result.authorityLabel}`);
    setText("[data-explanation]", explanation(result));
    setText(".drawer-caveat", result.cellFit);

    $(".result-hero", card).style.setProperty("--result-bg", nearest[0].color);
    const map = $(".result-map", card);
    map.style.setProperty("--dot-x", xPercent);
    map.style.setProperty("--dot-y", yPercent);
    map.setAttribute("aria-label", `Result plotted at ${xLabel.toLowerCase()}, ${yLabel.toLowerCase()}`);

    nearest.forEach(({ name, summary, color }, index) => {
      const item = element("li", "", "nearest-item");
      const description = element("span");
      description.append(element("strong", name), element("small", summary));
      item.append(element("span", String(index + 1), "nearest-rank"), description);
      item.style.setProperty("--item-bg", color);
      $(".nearest-list", card).append(item);
    });
    const traits = result.traits.length ? result.traits : [["No strong secondary tilt", 0]];
    for (const [label, score] of traits) {
      const trait = element("span", score ? `${label} ${Math.abs(score).toFixed(1)}` : label, "trait");
      trait.style.setProperty("--trait-bg", score < 0 ? "#ff9fce" : "#73df74");
      $(".trait-cloud", card).append(trait);
    }
    const tensions = result.tensions.length ? result.tensions : ["No strong opposing answers crossed the quiz threshold."];
    $(".tension-list", card).append(...tensions.map((text) => element("li", text)));
    const signals = result.signals.length ? result.signals : ["No answers pulled toward either end of an axis."];
    $(".signal-list", card).append(...signals.map((text) => element("li", text)));

    card.dataset.shareText = `My Compass / 64 result: ${xLabel}, ${yLabel}. Closest on this simplified map: ${nearest.map(({ name }) => name).join(", ")}.`;
    panel.replaceChildren(card);
    $("h3", card).focus({ preventScroll: true });
    panel.scrollIntoView({ block: "start" });

    const marker = $("#compass-marker");
    marker.style.setProperty("--marker-x", xPercent);
    marker.style.setProperty("--marker-y", yPercent);
    marker.hidden = false;
  }

  function setupQuiz() {
    const form = $("#compass-quiz");
    if (!form) return;
    const steps = $$(".quiz-step", form);
    const progress = $("#quiz-progress");
    const progressLabel = $("#quiz-progress-label");
    const resultPanel = $("#quiz-result");
    const data = JSON.parse($("#quiz-data").textContent);
    const questionCount = data.questions.length;
    let active = 0;

    const renderProgress = () => {
      const answered = $$('input[type="radio"]:checked', form).length;
      progress.style.width = `${(answered / questionCount) * 100}%`;
      progressLabel.textContent = `${answered} / ${questionCount} answered`;
    };

    const showStep = (index) => {
      active = Math.max(0, Math.min(index, steps.length - 1));
      steps.forEach((step, i) => step.classList.toggle("active", i === active));
      steps[active].scrollIntoView({ block: "start" });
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
      event.preventDefault();
      const firstInvalid = steps.findIndex((step) => !validateStep(step));
      if (firstInvalid !== -1) {
        showStep(firstInvalid);
        return;
      }
      const answers = new Map(Array.from(new FormData(form), ([name, value]) => [Number(name.slice(1)), Number(value)]));
      renderResult(resultPanel, scoreAnswers(answers, data), questionCount);
    });

    resultPanel.addEventListener("click", async (event) => {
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

      if (plot) $("#compass-marker").scrollIntoView({ block: "center", inline: "center" });

      if (restart) {
        form.reset();
        resultPanel.replaceChildren();
        $("#compass-marker").hidden = true;
        steps.forEach((step) => { $(".step-error", step).hidden = true; });
        renderProgress();
        showStep(0);
      }
    });
    renderProgress();
  }

  document.addEventListener("DOMContentLoaded", () => {
    setupCompassSearch();
    setupDrawer();
    setupQuiz();
  });
})();
