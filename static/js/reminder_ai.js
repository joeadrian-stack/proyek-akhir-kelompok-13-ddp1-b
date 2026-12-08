(() => {
  const button = document.getElementById("generate-reminder-text");
  const topicInput = document.getElementById("ai-prompt");
  const status = document.getElementById("ai-helper-status");
  const form = button?.closest("form");
  const messageInput = document.getElementById("id_title");

  if (!button || !topicInput || !status || !form || !messageInput) {
    return;
  }

  button.addEventListener("click", async () => {
    const topic = topicInput.value.trim();
    if (!topic) {
      status.textContent = "Tulis dulu topik pengingatnya.";
      status.className = "ai-helper-status is-error";
      topicInput.focus();
      return;
    }

    const csrfToken = form.querySelector('[name="csrfmiddlewaretoken"]')?.value;
    if (!csrfToken) {
      status.textContent = "Token keamanan halaman tidak ditemukan. Muat ulang halaman.";
      status.className = "ai-helper-status is-error";
      return;
    }

    const originalLabel = button.textContent;
    button.disabled = true;
    button.textContent = "Sedang membuat teks…";
    status.textContent = "AI sedang menyusun draf pengingat.";
    status.className = "ai-helper-status";

    try {
      const response = await fetch(button.dataset.generateUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({ topic }),
      });
      const result = await response.json().catch(() => ({}));

      if (response.redirected) {
        throw new Error("Sesi login habis. Masuk lagi, lalu coba kembali.");
      }
      if (!response.ok) {
        throw new Error(result.error || "AI belum bisa membuat teks. Coba lagi.");
      }

      messageInput.value = result.text;
      messageInput.dispatchEvent(new Event("input", { bubbles: true }));
      status.textContent = "Draf siap. Kamu bisa mengeditnya sebelum menyimpan.";
      status.className = "ai-helper-status is-success";
      messageInput.focus();
    } catch (error) {
      status.textContent = error.message || "AI belum bisa membuat teks. Coba lagi.";
      status.className = "ai-helper-status is-error";
    } finally {
      button.disabled = false;
      button.textContent = originalLabel;
    }
  });
})();
