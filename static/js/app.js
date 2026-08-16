document.addEventListener("DOMContentLoaded", () => {
  const file = document.querySelector("#photo");
  const fileLabel = document.querySelector("#file-label");
  const cover = document.querySelector("#cover");
  const coverLabel = document.querySelector("#cover-label");

  if (file && fileLabel) {
    file.addEventListener("change", () => {
      fileLabel.textContent = file.files.length
        ? file.files[0].name
        : "Choose a photo";
    });
  }

  if (cover && coverLabel) {
    cover.addEventListener("change", () => {
      coverLabel.textContent = cover.files.length
        ? cover.files[0].name
        : "Choose a new cover";
    });
  }

  document.querySelectorAll(".toast").forEach((toast) => {
    setTimeout(() => {
      toast.classList.add("toast-hide");
      setTimeout(() => toast.remove(), 500);
    }, 4200);
  });

  document.querySelectorAll("[data-lightbox-src]").forEach((button) => {
    button.addEventListener("click", () => {
      openLightbox(
        button.dataset.lightboxSrc,
        button.dataset.lightboxTitle,
        button.dataset.lightboxCaption,
        button.dataset.lightboxDate
      );
    });
  });

  document.querySelectorAll(".copy-invite").forEach((button) => {
    button.addEventListener("click", async () => {
      const code = button.dataset.code;
      const link = `${window.location.origin}/invite/${code}`;
      try {
        await navigator.clipboard.writeText(link);
        button.textContent = "Copied!";
        setTimeout(() => button.textContent = "Copy", 1600);
      } catch {
        window.prompt("Copy this private invite link:", link);
      }
    });
  });

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        entry.target.classList.add("in");
      }
    });
  }, { threshold: 0.08 });

  document.querySelectorAll(".memory-card, .category-tile, .timeline-year, .reveal").forEach(el => {
    observer.observe(el);
  });

  const hero = document.querySelector(".hero-cover");
  if (hero) {
    window.addEventListener("mousemove", (event) => {
      const x = (event.clientX / window.innerWidth - 0.5) * 2;
      const y = (event.clientY / window.innerHeight - 0.5) * 2;
      hero.style.setProperty("--mx", `${x * 6}px`);
      hero.style.setProperty("--my", `${y * 4}px`);
    }, { passive: true });
  }
});

function openLightbox(src, title, caption, date) {
  const old = document.querySelector(".lightbox");
  if (old) old.remove();

  const modal = document.createElement("div");
  modal.className = "lightbox";
  modal.innerHTML = `
    <button class="lightbox-close" aria-label="Close">×</button>
    <button class="lightbox-arrow left" aria-label="Previous">‹</button>
    <div class="lightbox-inner">
      <img src="${escapeHtml(src)}" alt="${escapeHtml(title || "Memory")}">
      <div class="lightbox-info">
        <span>${escapeHtml(date || "")}</span>
        <h2>${escapeHtml(title || "Memory")}</h2>
        <p>${escapeHtml(caption || "")}</p>
      </div>
    </div>
    <button class="lightbox-arrow right" aria-label="Next">›</button>
  `;

  document.body.appendChild(modal);
  requestAnimationFrame(() => modal.classList.add("open"));

  const close = () => {
    modal.classList.remove("open");
    setTimeout(() => modal.remove(), 250);
  };

  modal.querySelector(".lightbox-close").addEventListener("click", close);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) close();
  });
  document.addEventListener("keydown", function escHandler(e) {
    if (e.key === "Escape") {
      close();
      document.removeEventListener("keydown", escHandler);
    }
  });
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function showInviteHelp(event) {
  event.preventDefault();
  alert("Ask the owner for a private invitation link. Invite codes are generated only from the owner's Manage Access page.");
}
