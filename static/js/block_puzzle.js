(() => {
  const root = document.querySelector("[data-block-puzzle]");
  if (!root) return;

  const SIZE = 4;
  const ROUND_SECONDS = 90;
  const boardElement = root.querySelector("[data-puzzle-board]");
  const trayElement = root.querySelector("[data-piece-tray]");
  const statusElement = root.querySelector("[data-puzzle-status]");
  const timerElement = root.querySelector("[data-timer]");
  const resultElement = root.querySelector("[data-puzzle-result]");
  const scoreStatusElement = root.querySelector("[data-score-status]");
  const startButton = root.querySelector("[data-start-game]");
  const rotateButton = root.querySelector("[data-rotate-piece]");
  const leaderboardList = document.getElementById(
    "block-puzzle-leaderboard-list",
  );
  const leaderboardEmpty = document.getElementById(
    "block-puzzle-leaderboard-empty",
  );

  const shapeCatalog = [
    {
      id: "domino",
      name: "Dobel",
      cells: [[0, 0], [0, 1]],
    },
    {
      id: "tri-line",
      name: "Garis mini",
      cells: [[0, 0], [0, 1], [0, 2]],
    },
    {
      id: "tri-corner",
      name: "Sudut mini",
      cells: [[0, 0], [0, 1], [1, 0]],
    },
    {
      id: "tetra-line",
      name: "Garis",
      cells: [[0, 0], [0, 1], [0, 2], [0, 3]],
    },
    {
      id: "tetra-square",
      name: "Kotak",
      cells: [[0, 0], [0, 1], [1, 0], [1, 1]],
    },
    {
      id: "tetra-t",
      name: "T",
      cells: [[0, 0], [0, 1], [0, 2], [1, 1]],
    },
    {
      id: "tetra-l",
      name: "L",
      cells: [[0, 0], [1, 0], [2, 0], [2, 1]],
    },
    {
      id: "tetra-z",
      name: "Zigzag",
      cells: [[0, 1], [0, 2], [1, 0], [1, 1]],
    },
    {
      id: "penta-line",
      name: "Garis panjang",
      cells: [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4]],
    },
    {
      id: "penta-l",
      name: "L panjang",
      cells: [[0, 0], [1, 0], [2, 0], [3, 0], [3, 1]],
    },
    {
      id: "penta-t",
      name: "T besar",
      cells: [[0, 0], [0, 1], [0, 2], [1, 1], [2, 1]],
    },
    {
      id: "penta-u",
      name: "U",
      cells: [[0, 0], [0, 2], [1, 0], [1, 1], [1, 2]],
    },
    {
      id: "penta-p",
      name: "P",
      cells: [[0, 0], [0, 1], [1, 0], [1, 1], [2, 0]],
    },
    {
      id: "penta-v",
      name: "V",
      cells: [[0, 0], [1, 0], [2, 0], [2, 1], [2, 2]],
    },
    {
      id: "penta-w",
      name: "Tangga",
      cells: [[0, 0], [1, 0], [1, 1], [2, 1], [2, 2]],
    },
  ];

  const tileColors = [
    "#8bc8a8",
    "#a7c8e8",
    "#e7b78e",
    "#c0a7df",
    "#e7cf73",
    "#e99c9c",
    "#91c6c2",
    "#b5cc7e",
    "#e4a4ca",
    "#d0a878",
    "#8ca4de",
    "#dbb1a3",
    "#91b6a2",
    "#b2a1cf",
    "#ddbb73",
    "#87bdd3",
  ];

  let pieces = makePieces();
  let previousPieceSetSignature = getPieceSetSignature(pieces);
  let board = Array(SIZE * SIZE).fill(null);
  let state = "idle";
  let selectedPieceId = null;
  let remaining = ROUND_SECONDS;
  let startedAt = null;
  let timerId = null;
  let pointerDrag = null;
  let hoveredIndex = null;
  let suppressClickUntil = 0;
  let dragGhost = null;

  function normalized(cells) {
    const minRow = Math.min(...cells.map(([row]) => row));
    const minCol = Math.min(...cells.map(([, col]) => col));

    return cells
      .map(([row, col]) => [row - minRow, col - minCol])
      .sort(([rowA, colA], [rowB, colB]) => rowA - rowB || colA - colB);
  }

  function rotateCells(cells) {
    return normalized(cells.map(([row, col]) => [col, -row]));
  }

  function shuffle(items) {
    const shuffled = [...items];

    for (let index = shuffled.length - 1; index > 0; index -= 1) {
      const swapIndex = Math.floor(Math.random() * (index + 1));
      [shuffled[index], shuffled[swapIndex]] = [
        shuffled[swapIndex],
        shuffled[index],
      ];
    }

    return shuffled;
  }

  function getPieceOrientations() {
    return shapeCatalog.flatMap((shape) => {
      let cells = shape.cells;
      const seen = new Set();
      const orientations = [];

      for (let turn = 0; turn < 4; turn += 1) {
        cells = normalized(cells);
        const key = cells.map(([row, col]) => `${row},${col}`).join(";");

        if (!seen.has(key)) {
          seen.add(key);
          orientations.push({
            shapeId: shape.id,
            name: shape.name,
            cells,
          });
        }

        cells = rotateCells(cells);
      }

      return orientations;
    });
  }

  function getPieceSetSignature(items) {
    return items
      .map((piece) => {
        const cells = normalized(piece.cells)
          .map(([row, col]) => `${row},${col}`)
          .join(";");
        return `${piece.shapeId}:${cells}`;
      })
      .sort()
      .join("|");
  }

  function makePieces(previousSignature = null) {
    const orientations = getPieceOrientations();
    const placements = [];
    const fullBoardMask = (1 << (SIZE * SIZE)) - 1;

    function findTiling(occupiedMask) {
      if (occupiedMask === fullBoardMask) {
        const distinctShapes = new Set(
          placements.map((piece) => piece.shapeId),
        );
        const signature = getPieceSetSignature(placements);

        if (
          distinctShapes.size >= 3 &&
          signature !== previousSignature
        ) {
          return placements.map((piece) => ({ ...piece }));
        }

        return null;
      }

      let firstEmptyIndex = 0;
      while (occupiedMask & (1 << firstEmptyIndex)) {
        firstEmptyIndex += 1;
      }

      const firstEmptyRow = Math.floor(firstEmptyIndex / SIZE);
      const firstEmptyCol = firstEmptyIndex % SIZE;
      const candidates = [];

      orientations.forEach((orientation) => {
        orientation.cells.forEach(([shapeRow, shapeCol]) => {
          const anchorRow = firstEmptyRow - shapeRow;
          const anchorCol = firstEmptyCol - shapeCol;
          let placementMask = 0;
          let valid = true;

          orientation.cells.forEach(([row, col]) => {
            const targetRow = anchorRow + row;
            const targetCol = anchorCol + col;

            if (
              targetRow < 0 ||
              targetRow >= SIZE ||
              targetCol < 0 ||
              targetCol >= SIZE
            ) {
              valid = false;
              return;
            }

            const bit = 1 << (targetRow * SIZE + targetCol);
            if ((occupiedMask | placementMask) & bit) {
              valid = false;
              return;
            }

            placementMask |= bit;
          });

          if (valid) {
            candidates.push({
              shapeId: orientation.shapeId,
              name: orientation.name,
              cells: orientation.cells,
              anchorRow,
              anchorCol,
              mask: placementMask,
            });
          }
        });
      });

      for (const candidate of shuffle(candidates)) {
        placements.push(candidate);
        const tiling = findTiling(occupiedMask | candidate.mask);

        if (tiling) return tiling;
        placements.pop();
      }

      return null;
    }

    const tiling = findTiling(0);
    if (!tiling) {
      throw new Error("Tidak dapat membuat susunan tile puzzle 4×4.");
    }

    const colors = shuffle(tileColors);
    const shapeCounts = new Map();

    return tiling.map((piece, index) => {
      const shapeNumber = (shapeCounts.get(piece.shapeId) || 0) + 1;
      shapeCounts.set(piece.shapeId, shapeNumber);

      return {
        id: `tile-${index}`,
        shapeId: piece.shapeId,
        name: shapeNumber === 1 ? piece.name : `${piece.name} ${shapeNumber}`,
        color: colors[index],
        cells: piece.cells.map(([row, col]) => [row, col]),
        placedCells: [],
      };
    });
  }

  function getPiece(id) {
    return pieces.find((piece) => piece.id === id);
  }

  function getCoordinates(piece, anchorIndex) {
    const anchorRow = Math.floor(anchorIndex / SIZE);
    const anchorCol = anchorIndex % SIZE;

    return piece.cells.map(([row, col]) => [anchorRow + row, anchorCol + col]);
  }

  function canPlace(piece, anchorIndex) {
    return getCoordinates(piece, anchorIndex).every(([row, col]) => {
      if (row < 0 || row >= SIZE || col < 0 || col >= SIZE) {
        return false;
      }

      return board[row * SIZE + col] === null;
    });
  }

  function shapeMarkup(piece, className = "piece-mini") {
    const maxRow = Math.max(...piece.cells.map(([row]) => row));
    const maxCol = Math.max(...piece.cells.map(([, col]) => col));
    const occupied = new Set(piece.cells.map(([row, col]) => `${row},${col}`));

    let cellsMarkup = "";

    for (let row = 0; row <= maxRow; row += 1) {
      for (let col = 0; col <= maxCol; col += 1) {
        const filled = occupied.has(`${row},${col}`);
        cellsMarkup += `<span class="piece-dot${
          filled ? " is-piece-cell" : ""
        }"></span>`;
      }
    }

    return `<span class="${className}"
      style="--piece-color:${piece.color};--shape-columns:${maxCol + 1}">
      ${cellsMarkup}
    </span>`;
  }

  function pieceOptionMarkup(piece) {
    const isPlaced = piece.placedCells.length > 0;
    const isSelected = selectedPieceId === piece.id;

    return `<button
      class="piece-option${isSelected ? " is-selected" : ""}${isPlaced ? " is-placed" : ""}"
      type="button"
      data-piece-id="${piece.id}"
      aria-label="${piece.name}${isPlaced ? ", sudah di papan" : ""}"
      aria-pressed="${isSelected}"
      ${state !== "playing" || isPlaced ? "disabled" : ""}>
      ${shapeMarkup(piece)}
      <span class="piece-name">${piece.name}</span>
      <span class="piece-check" aria-hidden="true">✓</span>
    </button>`;
  }

  function renderTray() {
    trayElement.innerHTML = pieces.map(pieceOptionMarkup).join("");
  }

  function previewAt(index) {
    if (selectedPieceId === null || index === null) return null;

    const piece = getPiece(selectedPieceId);
    if (!piece) return null;

    const coordinates = getCoordinates(piece, index);
    const valid = coordinates.every(
      ([row, col]) =>
        row >= 0 &&
        row < SIZE &&
        col >= 0 &&
        col < SIZE &&
        board[row * SIZE + col] === null,
    );

    return { piece, coordinates, valid };
  }

  function renderBoard() {
    const preview = previewAt(hoveredIndex);
    const previewIndices = new Set(
      preview
        ? preview.coordinates
            .filter(
              ([row, col]) => row >= 0 && row < SIZE && col >= 0 && col < SIZE,
            )
            .map(([row, col]) => row * SIZE + col)
        : [],
    );

    if (boardElement.children.length !== SIZE * SIZE) {
      boardElement.innerHTML = Array.from(
        { length: SIZE * SIZE },
        (_, index) =>
          `<button
          class="puzzle-cell"
          type="button"
          role="gridcell"
          data-cell-index="${index}"
          aria-label="Baris ${Math.floor(index / SIZE) + 1}, kolom ${(index % SIZE) + 1}">
        </button>`,
      ).join("");
    }

    Array.from(boardElement.children).forEach((cell, index) => {
      const pieceId = board[index];
      const piece = pieceId ? getPiece(pieceId) : null;
      const isPreview = previewIndices.has(index);

      cell.className = "puzzle-cell";

      if (piece) cell.classList.add("is-filled");

      if (isPreview) {
        cell.classList.add(preview.valid ? "is-preview" : "is-preview-invalid");
      }

      if (piece) {
        cell.style.setProperty("--piece-color", piece.color);
      } else {
        cell.style.removeProperty("--piece-color");
      }

      if (pieceId) {
        cell.dataset.pieceId = pieceId;
      } else {
        delete cell.dataset.pieceId;
      }

      cell.disabled = state !== "playing";
      cell.setAttribute(
        "aria-label",
        `Baris ${Math.floor(index / SIZE) + 1}, kolom ${(index % SIZE) + 1}${
          piece ? `, ${piece.name}` : ""
        }`,
      );
    });
  }

  function render() {
    renderTray();
    renderBoard();

    rotateButton.disabled = state !== "playing" || selectedPieceId === null;

    startButton.textContent =
      state === "playing"
        ? "Mulai ulang"
        : state === "idle"
          ? "Mulai"
          : "Main lagi";

    timerElement.textContent = String(remaining).padStart(2, "0");
    root.classList.toggle("is-playing", state === "playing");
    root.classList.toggle("is-finished", state === "won" || state === "lost");
  }

  function setStatus(message) {
    statusElement.textContent = message;
  }

  function clearGhost() {
    if (dragGhost) dragGhost.remove();
    dragGhost = null;
  }

  function updateGhost(piece, x, y) {
    if (!dragGhost) {
      dragGhost = document.createElement("div");
      dragGhost.className = "puzzle-drag-ghost";
      document.body.appendChild(dragGhost);
    }

    dragGhost.innerHTML = shapeMarkup(piece, "piece-mini piece-ghost");
    dragGhost.style.left = `${x + 14}px`;
    dragGhost.style.top = `${y + 14}px`;
  }

  function startGame() {
    window.clearInterval(timerId);

    pieces = makePieces(previousPieceSetSignature);
    previousPieceSetSignature = getPieceSetSignature(pieces);
    board = Array(SIZE * SIZE).fill(null);
    selectedPieceId = null;
    hoveredIndex = null;
    remaining = ROUND_SECONDS;
    startedAt = performance.now();
    state = "playing";
    resultElement.textContent = "";
    scoreStatusElement.textContent = "";

    setStatus(
      "Seret piece ke papan, atau pilih piece lalu klik sel tempat piece dimulai.",
    );

    render();

    timerId = window.setInterval(() => {
      remaining -= 1;

      if (remaining <= 0) {
        remaining = 0;
        finishGame(false);
      } else {
        timerElement.textContent = String(remaining).padStart(2, "0");
      }
    }, 1000);
  }

  function finishGame(won) {
    window.clearInterval(timerId);

    const completionTimeMs = won
      ? Math.round(performance.now() - startedAt)
      : null;
    state = won ? "won" : "lost";
    selectedPieceId = null;
    hoveredIndex = null;

    resultElement.textContent = won
      ? `Berhasil! Puzzle selesai dalam ${(completionTimeMs / 1000).toFixed(1)} detik.`
      : "Waktunya habis. Tekan “Main lagi” untuk mencoba kembali.";

    setStatus(won ? "Papan terisi penuh. Keren!" : "Permainan selesai.");
    clearGhost();
    render();

    if (won) {
      if (root.dataset.authenticated === "true") {
        submitScore(completionTimeMs);
      } else {
        scoreStatusElement.textContent =
          "Masuk untuk menyimpan waktu tercepat ke leaderboard.";
      }
    }
  }

  function renderLeaderboard(entries) {
    leaderboardList.replaceChildren();

    entries.forEach((entry, index) => {
      const item = document.createElement("li");
      const rank = document.createElement("span");
      const name = document.createElement("span");
      const time = document.createElement("span");

      rank.className = "rank";
      rank.textContent = String(index + 1);
      name.className = "typing-ranking-name";
      name.textContent = entry.username;
      time.className = "typing-ranking-score";
      time.textContent = `${(entry.completion_time_ms / 1000).toFixed(1)} dtk`;

      item.append(rank, name, time);
      leaderboardList.appendChild(item);
    });

    leaderboardEmpty.hidden = entries.length > 0;
  }

  async function submitScore(completionTimeMs) {
    const csrfInput = document.querySelector(
      "#puzzle-csrf-form [name=csrfmiddlewaretoken]",
    );
    if (!csrfInput) {
      scoreStatusElement.textContent =
        "Token keamanan tidak ditemukan. Muat ulang halaman sebelum mencoba lagi.";
      return;
    }

    scoreStatusElement.textContent = "Menyimpan waktu tercepat...";

    try {
      const response = await fetch(root.dataset.scoreUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfInput.value,
        },
        body: JSON.stringify({ completion_time_ms: completionTimeMs }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Rekor tidak dapat disimpan.");
      }
      if (!Array.isArray(data.leaderboard)) {
        throw new Error("Respons leaderboard tidak valid.");
      }

      renderLeaderboard(data.leaderboard);
      scoreStatusElement.textContent = data.updated
        ? `Rekor diperbarui: ${(data.completion_time_ms / 1000).toFixed(1)} detik.`
        : `Rekor terbaikmu tetap ${(data.completion_time_ms / 1000).toFixed(1)} detik.`;
    } catch (error) {
      console.error("Gagal menyimpan skor puzzle blok.", error);
      scoreStatusElement.textContent =
        "Rekor gagal disimpan. Periksa koneksi lalu coba lagi.";
    }
  }

  function placePiece(piece, anchorIndex) {
    if (!piece || !canPlace(piece, anchorIndex)) {
      setStatus(
        "Piece bertabrakan atau keluar dari papan. Coba sel lain atau putar dengan tombol R.",
      );

      hoveredIndex = null;
      renderBoard();
      return false;
    }

    const coordinates = getCoordinates(piece, anchorIndex);
    piece.placedCells = coordinates.map(([row, col]) => row * SIZE + col);
    piece.placedCells.forEach((index) => {
      board[index] = piece.id;
    });

    selectedPieceId = null;
    hoveredIndex = null;
    setStatus(
      `${piece.name} ditempatkan. Susun piece lainnya sampai papan penuh.`,
    );

    if (pieces.every((item) => item.placedCells.length > 0)) {
      finishGame(true);
    } else {
      render();
    }

    return true;
  }

  function pickUpPiece(pieceId) {
    const piece = getPiece(pieceId);
    if (!piece || piece.placedCells.length === 0) return;

    piece.placedCells.forEach((index) => {
      board[index] = null;
    });

    piece.placedCells = [];
    selectedPieceId = piece.id;
    hoveredIndex = null;

    setStatus(`${piece.name} diambil. Putar dengan R, lalu tempatkan kembali.`);
    render();
  }

  function rotateSelectedPiece() {
    if (state !== "playing" || selectedPieceId === null) return;

    const piece = getPiece(selectedPieceId);
    if (!piece) return;

    piece.cells = rotateCells(piece.cells);
    setStatus(
      `${piece.name} diputar. Seret atau klik papan untuk menempatkannya.`,
    );

    if (pointerDrag?.dragging) {
      const option = trayElement.querySelector(`[data-piece-id="${piece.id}"]`);

      if (option) {
        option.innerHTML =
          `${shapeMarkup(piece)}` +
          `<span class="piece-name">${piece.name}</span>` +
          `<span class="piece-check" aria-hidden="true">✓</span>`;
      }

      updateGhost(piece, pointerDrag.x, pointerDrag.y);
    } else {
      renderTray();
    }

    renderBoard();
  }

  function boardCellAtPoint(x, y) {
    const element = document.elementFromPoint(x, y);
    const cell = element?.closest("[data-cell-index]");

    return cell && boardElement.contains(cell)
      ? Number(cell.dataset.cellIndex)
      : null;
  }

  trayElement.addEventListener("click", (event) => {
    if (Date.now() < suppressClickUntil) return;

    const button = event.target.closest("[data-piece-id]");
    if (!button || state !== "playing") return;

    const piece = getPiece(button.dataset.pieceId);
    if (!piece || piece.placedCells.length > 0) return;

    selectedPieceId = piece.id;
    setStatus(
      `${piece.name} dipilih. Tekan R untuk memutar, lalu klik papan atau seret piece.`,
    );

    renderTray();
    renderBoard();
  });

  trayElement.addEventListener("pointerdown", (event) => {
    const button = event.target.closest("[data-piece-id]");
    if (!button || event.button !== 0 || state !== "playing") return;

    const piece = getPiece(button.dataset.pieceId);
    if (!piece || piece.placedCells.length > 0) return;

    pointerDrag = {
      pieceId: piece.id,
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      x: event.clientX,
      y: event.clientY,
      dragging: false,
    };
  });

  document.addEventListener("pointermove", (event) => {
    if (!pointerDrag || event.pointerId !== pointerDrag.pointerId) return;

    pointerDrag.x = event.clientX;
    pointerDrag.y = event.clientY;

    const distance = Math.hypot(
      event.clientX - pointerDrag.startX,
      event.clientY - pointerDrag.startY,
    );

    if (!pointerDrag.dragging && distance > 5) {
      pointerDrag.dragging = true;
      selectedPieceId = pointerDrag.pieceId;

      const source = trayElement.querySelector(
        `[data-piece-id="${pointerDrag.pieceId}"]`,
      );

      source?.classList.add("is-selected");
      source?.setAttribute("aria-pressed", "true");
      rotateButton.disabled = false;
    }

    if (!pointerDrag.dragging) return;

    event.preventDefault();

    const piece = getPiece(pointerDrag.pieceId);
    updateGhost(piece, event.clientX, event.clientY);

    hoveredIndex = boardCellAtPoint(event.clientX, event.clientY);
    renderBoard();
  });

  document.addEventListener("pointerup", (event) => {
    if (!pointerDrag || event.pointerId !== pointerDrag.pointerId) return;

    const drag = pointerDrag;
    pointerDrag = null;

    if (!drag.dragging) return;

    const targetIndex = boardCellAtPoint(event.clientX, event.clientY);
    suppressClickUntil = Date.now() + 250;

    clearGhost();
    hoveredIndex = null;

    if (targetIndex !== null) {
      placePiece(getPiece(drag.pieceId), targetIndex);
    } else {
      setStatus("Lepaskan piece di atas papan 4×4 untuk menempatkannya.");
      render();
    }
  });

  document.addEventListener("pointercancel", (event) => {
    if (!pointerDrag || event.pointerId !== pointerDrag.pointerId) return;

    pointerDrag = null;
    hoveredIndex = null;
    clearGhost();
    render();
  });

  document.addEventListener(
    "click",
    (event) => {
      if (Date.now() >= suppressClickUntil) return;

      suppressClickUntil = 0;
      event.preventDefault();
      event.stopPropagation();
    },
    true,
  );

  boardElement.addEventListener("click", (event) => {
    const cell = event.target.closest("[data-cell-index]");
    if (!cell || state !== "playing") return;

    const index = Number(cell.dataset.cellIndex);
    const pieceId = board[index];

    if (selectedPieceId !== null) {
      placePiece(getPiece(selectedPieceId), index);
    } else if (pieceId) {
      pickUpPiece(pieceId);
    }
  });

  boardElement.addEventListener("pointermove", (event) => {
    if (pointerDrag?.dragging || selectedPieceId === null) return;

    const cell = event.target.closest("[data-cell-index]");
    const nextIndex = cell ? Number(cell.dataset.cellIndex) : null;

    if (nextIndex === hoveredIndex) return;

    hoveredIndex = nextIndex;
    renderBoard();
  });

  boardElement.addEventListener("pointerleave", () => {
    if (pointerDrag?.dragging || hoveredIndex === null) return;

    hoveredIndex = null;
    renderBoard();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key.toLowerCase() === "r" && selectedPieceId !== null) {
      event.preventDefault();
      rotateSelectedPiece();
    }

    if (event.key === "Escape" && pointerDrag?.dragging) {
      pointerDrag = null;
      hoveredIndex = null;
      clearGhost();
      render();
    }
  });

  startButton.addEventListener("click", startGame);
  rotateButton.addEventListener("click", rotateSelectedPiece);

  render();
})();
