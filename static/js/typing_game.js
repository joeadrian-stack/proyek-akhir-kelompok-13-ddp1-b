(() => {
  const duration = 60;
  const prompts = {
    story: [
      "Pagi itu, hujan turun pelan di halaman sekolah.",
      "Nara membuka buku catatannya dan menemukan sebuah peta.",
      "Garis tinta itu berakhir di bawah pohon tua.",
      "Ia mengajak teman-temannya mencari petunjuk bersama.",
      "Di sana, mereka menemukan kotak kecil berisi benih.",
      "Mereka menanamnya, lalu berjanji merawat taman itu.",
      "Beberapa minggu kemudian, bunga warna-warni bermekaran.",
      "Taman kecil itu menjadi tempat favorit semua orang.",
      "Sejak hari itu, mereka belajar bahwa hal baik tumbuh perlahan.",
    ],
    lyric: [
      "Langit sore menyimpan warna jingga.",
      "Angin membawa pulang cerita hari ini.",
      "Langkah kecil tetap berarti.",
      "Kita berjalan mengikuti cahaya.",
      "Hujan reda, jalanan mulai bersinar.",
      "Simpan harapan di dalam nada.",
      "Esok datang membawa irama baru.",
      "Tarik napas, biarkan dunia bernyanyi.",
    ],
  };

  const game = document.getElementById("typing-game");
  const stage = document.getElementById("typing-stage");
  let currentSentenceElement = document.getElementById("current-sentence");
  let nextSentenceElement = document.getElementById("next-sentence");
  const input = document.getElementById("typing-input");
  const hint = document.getElementById("typing-hint");
  const status = document.getElementById("typing-status");
  const result = document.getElementById("typing-result");
  const timeLeftElement = document.getElementById("time-left");
  const wpmElement = document.getElementById("wpm");
  const accuracyElement = document.getElementById("accuracy");
  const progress = document.getElementById("time-progress");
  const progressBar = progress.parentElement;
  const rainLayer = document.getElementById("rain-layer");
  const rainToggle = document.getElementById("rain-toggle");
  const rainLabel = document.getElementById("rain-label");
  const scoreSaveStatus = document.getElementById("score-save-status");
  const leaderboardList = document.getElementById("typing-leaderboard-list");
  const leaderboardEmpty = document.querySelector(
    ".typing-leaderboard-empty",
  );
  const modeButtons = {
    story: document.getElementById("story-mode"),
    lyric: document.getElementById("lyric-mode"),
  };

  let mode = "story";
  let currentSentence = "";
  let previousValue = "";
  let completedCharacters = 0;
  let attemptedCharacters = 0;
  let errors = 0;
  let startedAt = null;
  let timer = null;
  let transitionTimer = null;
  let rainTimer = null;
  let transitioning = false;
  let finished = false;
  let roundNumber = 0;

  function choosePrompt() {
    const bank = prompts[mode];
    let sentence = bank[Math.floor(Math.random() * bank.length)];
    if (bank.length > 1 && sentence === currentSentence) {
      sentence = bank[(bank.indexOf(sentence) + 1) % bank.length];
    }
    return sentence;
  }

  function renderSentence(element, sentence, typed = "") {
    const fragment = document.createDocumentFragment();
    for (let index = 0; index < sentence.length; index += 1) {
      const character = document.createElement("span");
      character.className = "typing-char";
      character.textContent = sentence[index];

      if (index < typed.length) {
        character.classList.add(
          typed[index] === sentence[index] ? "is-correct" : "is-incorrect",
        );
      } else if (index === typed.length) {
        character.classList.add("is-current");
      }

      fragment.appendChild(character);
    }
    element.replaceChildren(fragment);
  }

  function getElapsedSeconds() {
    return startedAt === null
      ? 0
      : Math.min((Date.now() - startedAt) / 1000, duration);
  }

  function getCorrectCharacters() {
    const typedCharacters = input.value.slice(0, currentSentence.length);
    let correctInProgress = 0;
    for (let index = 0; index < typedCharacters.length; index += 1) {
      if (typedCharacters[index] === currentSentence[index]) {
        correctInProgress += 1;
      }
    }
    return completedCharacters + correctInProgress;
  }

  function updateStats() {
    const elapsed = getElapsedSeconds();
    const remaining = Math.max(0, Math.ceil(duration - elapsed));
    const accuracy =
      attemptedCharacters === 0
        ? 100
        : Math.round(
            ((attemptedCharacters - errors) / attemptedCharacters) * 100,
          );
    const correctCharacters = getCorrectCharacters();
    const wpm =
      elapsed === 0
        ? 0
        : Math.round(correctCharacters / 5 / (Math.max(elapsed, 1) / 60));

    timeLeftElement.textContent = String(remaining);
    wpmElement.textContent = String(wpm);
    accuracyElement.textContent = `${accuracy}%`;
    progress.style.width = `${(remaining / duration) * 100}%`;
    progressBar.setAttribute("aria-valuenow", String(remaining));

    if (remaining === 0) {
      finishGame();
    }
  }

  function startTimer() {
    if (startedAt !== null || finished) return;
    startedAt = Date.now();
    timer = window.setInterval(updateStats, 200);
    status.textContent = "Waktu berjalan — teruskan mengetik!";
  }

  function finishGame() {
    if (finished) return;
    finished = true;
    window.clearInterval(timer);
    input.disabled = true;
    hint.hidden = true;
    status.textContent = "Waktu habis. Ini hasil permainanmu.";
    document.getElementById("final-wpm").textContent =
      `${wpmElement.textContent} WPM`;
    document.getElementById("final-accuracy").textContent =
      accuracyElement.textContent;
    document.getElementById("final-errors").textContent = String(errors);
    document.getElementById("final-score").textContent =
      `${wpmElement.textContent} WPM`;
    result.hidden = false;

    if (game.dataset.authenticated === "true") {
      submitScore(
        getCorrectCharacters(),
        attemptedCharacters,
        errors,
        roundNumber,
      );
    } else {
      scoreSaveStatus.textContent =
        "Masuk untuk menyimpan skor ini ke leaderboard.";
    }
  }

  function renderLeaderboard(entries) {
    leaderboardList.replaceChildren();

    entries.forEach((entry, index) => {
      const item = document.createElement("li");
      const rank = document.createElement("span");
      const name = document.createElement("span");
      const score = document.createElement("span");
      const accuracy = document.createElement("span");

      rank.className = "rank";
      rank.textContent = String(index + 1);
      name.className = "typing-ranking-name";
      name.textContent = entry.username;
      score.className = "typing-ranking-score";
      score.textContent = `${entry.score} WPM`;
      accuracy.className = "typing-ranking-accuracy";
      accuracy.textContent = `${entry.accuracy}% akurasi`;

      item.append(rank, name, score, accuracy);
      leaderboardList.appendChild(item);
    });

    leaderboardEmpty.hidden = entries.length > 0;
  }

  async function submitScore(
    correctCharacters,
    totalAttempts,
    totalErrors,
    submittedRound,
  ) {
    const csrfInput = document.querySelector(
      "#typing-csrf-form [name=csrfmiddlewaretoken]",
    );
    if (!csrfInput) {
      scoreSaveStatus.textContent =
        "Token keamanan tidak ditemukan. Muat ulang halaman sebelum mencoba lagi.";
      return;
    }

    scoreSaveStatus.textContent = "Menyimpan skor terbaik...";

    try {
      const response = await fetch(game.dataset.scoreUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfInput.value,
        },
        body: JSON.stringify({
          correct_characters: correctCharacters,
          attempted_characters: totalAttempts,
          errors: totalErrors,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Skor tidak dapat disimpan.");
      }
      if (!Array.isArray(data.leaderboard)) {
        throw new Error("Respons leaderboard tidak valid.");
      }

      renderLeaderboard(data.leaderboard);
      if (roundNumber === submittedRound) {
        scoreSaveStatus.textContent = data.updated
          ? `Rekor diperbarui menjadi ${data.score} WPM.`
          : `Rekor terbaikmu tetap ${data.score} WPM.`;
      }
    } catch (error) {
      console.error("Gagal menyimpan skor game mengetik.", error);
      if (roundNumber === submittedRound) {
        scoreSaveStatus.textContent =
          "Skor gagal disimpan. Periksa koneksi lalu coba ronde baru.";
      }
    }
  }

  function getInsertedCharacters(before, after) {
    let start = 0;
    while (
      start < before.length &&
      start < after.length &&
      before[start] === after[start]
    ) {
      start += 1;
    }

    let beforeEnd = before.length;
    let afterEnd = after.length;
    while (
      beforeEnd > start &&
      afterEnd > start &&
      before[beforeEnd - 1] === after[afterEnd - 1]
    ) {
      beforeEnd -= 1;
      afterEnd -= 1;
    }

    return { start, inserted: after.slice(start, afterEnd) };
  }

  function advanceSentence() {
    if (transitioning || finished) return;
    transitioning = true;
    const nextSentence = choosePrompt();
    renderSentence(nextSentenceElement, nextSentence);
    stage.classList.add("is-advancing");

    transitionTimer = window.setTimeout(() => {
      if (finished) return;
      const oldCurrent = currentSentenceElement;
      currentSentenceElement = nextSentenceElement;
      nextSentenceElement = oldCurrent;
      currentSentenceElement.classList.remove("is-next");
      currentSentenceElement.classList.add("is-current");
      nextSentenceElement.classList.remove("is-current");
      nextSentenceElement.classList.add("is-next");
      stage.classList.remove("is-advancing");

      completedCharacters += currentSentence.length;
      currentSentence = nextSentence;
      previousValue = "";
      input.value = "";
      transitioning = false;
      renderSentence(currentSentenceElement, currentSentence);
      stage.setAttribute("aria-label", `Kalimat: ${currentSentence}`);
      updateStats();
      input.focus();
    }, 420);
  }

  function onInput() {
    if (finished || transitioning) return;
    if (input.value.length > currentSentence.length) {
      input.value = input.value.slice(0, currentSentence.length);
    }

    const value = input.value;
    if (value.length > 0) startTimer();

    const change = getInsertedCharacters(previousValue, value);
    for (let offset = 0; offset < change.inserted.length; offset += 1) {
      attemptedCharacters += 1;
      if (change.inserted[offset] !== currentSentence[change.start + offset]) {
        errors += 1;
      }
    }

    previousValue = value;
    hint.hidden = value.length > 0;
    renderSentence(currentSentenceElement, currentSentence, value);
    updateStats();

    if (value === currentSentence) {
      advanceSentence();
    }
  }

  function setMode(nextMode) {
    if (mode === nextMode) return;
    mode = nextMode;
    Object.entries(modeButtons).forEach(([name, button]) => {
      const isActive = name === mode;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-pressed", String(isActive));
    });
    resetGame();
  }

  function resetGame() {
    roundNumber += 1;
    window.clearInterval(timer);
    window.clearTimeout(transitionTimer);
    startedAt = null;
    timer = null;
    transitionTimer = null;
    transitioning = false;
    finished = false;
    completedCharacters = 0;
    attemptedCharacters = 0;
    errors = 0;
    previousValue = "";
    currentSentence = choosePrompt();
    input.disabled = false;
    input.value = "";
    hint.hidden = false;
    result.hidden = true;
    scoreSaveStatus.textContent = "";
    stage.classList.remove("is-advancing");
    currentSentenceElement.classList.add("is-current");
    currentSentenceElement.classList.remove("is-next");
    nextSentenceElement.classList.add("is-next");
    nextSentenceElement.classList.remove("is-current");
    renderSentence(currentSentenceElement, currentSentence);
    nextSentenceElement.replaceChildren();
    stage.setAttribute("aria-label", `Kalimat: ${currentSentence}`);
    timeLeftElement.textContent = String(duration);
    wpmElement.textContent = "0";
    accuracyElement.textContent = "100%";
    progress.style.width = "100%";
    progressBar.setAttribute("aria-valuenow", String(duration));
    status.textContent = "Ketik kalimat sesuai teks yang tampil.";
    input.focus();
  }

  function createRaindrop() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const drop = document.createElement("span");
    const fallDuration = 1.2 + Math.random();
    drop.className = "typing-raindrop";
    drop.style.left = `${Math.random() * 100}%`;
    drop.style.setProperty("--fall-duration", `${fallDuration}s`);
    rainLayer.appendChild(drop);
    window.setTimeout(() => drop.remove(), fallDuration * 1000);
  }

  function setRainEnabled(enabled) {
    rainToggle.setAttribute("aria-pressed", String(enabled));
    rainToggle.classList.toggle("button-primary", enabled);
    rainLabel.textContent = enabled ? "Hujan: nyala" : "Hujan: mati";
    if (enabled) {
      createRaindrop();
      rainTimer = window.setInterval(createRaindrop, 180);
      return;
    }

    window.clearInterval(rainTimer);
    rainTimer = null;
    rainLayer.replaceChildren();
  }

  modeButtons.story.addEventListener("click", () => setMode("story"));
  modeButtons.lyric.addEventListener("click", () => setMode("lyric"));
  document
    .getElementById("restart-button")
    .addEventListener("click", resetGame);
  rainToggle.addEventListener("click", () => {
    setRainEnabled(rainToggle.getAttribute("aria-pressed") !== "true");
  });
  input.addEventListener("input", onInput);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") event.preventDefault();
  });
  stage.addEventListener("click", () => input.focus());

  resetGame();
})();
