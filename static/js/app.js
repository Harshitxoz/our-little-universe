/* Our Little Universe - front-end interactions */
document.addEventListener("DOMContentLoaded", function () {
  "use strict";

  var currentTheme = function () {
    return document.documentElement.getAttribute("data-theme") || "light";
  };

  /* ---------- Theme toggle ---------- */
  var themeButtons = document.querySelectorAll(".theme-button");
  var currentThemeEl = document.querySelector("[data-current-theme]");

  function applyTheme(theme, persist) {
    document.documentElement.setAttribute("data-theme", theme);
    themeButtons.forEach(function (btn) {
      btn.classList.toggle("dark", theme === "dark");
    });
    if (currentThemeEl) {
      currentThemeEl.textContent = theme === "dark" ? "Dark \u263E" : "Light \u2600";
    }
    try {
      if (persist) localStorage.setItem("theme", theme);
    } catch (e) { /* ignore */ }
  }

  applyTheme(currentTheme(), false);

  themeButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      applyTheme(currentTheme() === "dark" ? "light" : "dark", true);
    });
  });

  /* ---------- Mobile drawer ---------- */
  var hamburger = document.querySelector(".hamburger");
  var drawer = document.querySelector(".drawer");
  var backdrop = document.querySelector(".drawer-backdrop");

  function setDrawer(open) {
    if (!drawer) return;
    drawer.classList.toggle("open", open);
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (backdrop) backdrop.classList.toggle("open", open);
    if (hamburger) hamburger.setAttribute("aria-expanded", open ? "true" : "false");
    document.body.classList.toggle("drawer-open", open);
  }

  if (hamburger) {
    hamburger.addEventListener("click", function () {
      setDrawer(!drawer.classList.contains("open"));
    });
  }
  document.querySelectorAll("[data-drawer-close]").forEach(function (el) {
    el.addEventListener("click", function () { setDrawer(false); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setDrawer(false);
  });

  /* ---------- File upload labels + drag & drop ---------- */
  var file = document.querySelector("#photo");
  var fileLabel = document.querySelector("#file-label");
  var cover = document.querySelector("#cover");
  var coverLabel = document.querySelector("#cover-label");
  var dropZone = document.querySelector("[data-drop-zone]");
  var uploadPreview = document.querySelector(".upload-preview");

  if (file && fileLabel) {
    file.addEventListener("change", function () {
      fileLabel.textContent = file.files.length
        ? file.files[0].name
        : "Drag & drop or choose a photo";
      if (file.files.length && uploadPreview) {
        var reader = new FileReader();
        reader.onload = function (e) {
          uploadPreview.hidden = false;
          uploadPreview.querySelector("img").src = e.target.result;
        };
        reader.readAsDataURL(file.files[0]);
      } else if (uploadPreview) {
        uploadPreview.hidden = true;
      }
    });
  }

  if (dropZone) {
    ["dragenter", "dragover"].forEach(function (evt) {
      dropZone.addEventListener(evt, function (e) {
        e.preventDefault();
        dropZone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach(function (evt) {
      dropZone.addEventListener(evt, function (e) {
        e.preventDefault();
        dropZone.classList.remove("dragover");
      });
    });
    dropZone.addEventListener("drop", function (e) {
      if (e.dataTransfer && e.dataTransfer.files.length && file) {
        file.files = e.dataTransfer.files;
        file.dispatchEvent(new Event("change"));
      }
    });
  }

  if (cover && coverLabel) {
    cover.addEventListener("change", function () {
      coverLabel.textContent = cover.files.length
        ? cover.files[0].name
        : "Choose a new cover";
    });
  }

  /* ---------- Toasts ---------- */
  document.querySelectorAll(".toast").forEach(function (toast) {
    setTimeout(function () {
      toast.classList.add("toast-hide");
      setTimeout(function () { toast.remove(); }, 500);
    }, 4200);
  });

  /* ---------- Favorites (cards) ---------- */
  document.querySelectorAll("[data-fav-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var photoId = btn.dataset.favToggle;
      fetch(window.location.origin + "/favorite/" + photoId, { method: "POST" })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          updateFavState(photoId, data.favorite);
        })
        .catch(function () { /* ignore */ });
    });
  });

  function updateFavState(photoId, favorite) {
    document.querySelectorAll("[data-photo-id]").forEach(function (card) {
      if (card.dataset.photoId === photoId) {
        var btn = card.querySelector(".fav-button");
        if (btn) {
          btn.classList.toggle("is-fav", favorite);
          var ic = btn.querySelector(".fav-icon");
          if (ic) ic.textContent = favorite ? "\u2764" : "\u2661";
        }
      }
    });
    document.querySelectorAll("[data-lightbox-src]").forEach(function (item) {
      if (item.dataset.lightboxPhotoId === photoId) {
        item.setAttribute("data-lightbox-favorite", favorite ? "true" : "false");
      }
    });
    var lightboxFav = document.querySelector(".lightbox-fav");
    if (lightboxFav && lightboxFav.dataset.photoId === photoId) {
      lightboxFav.classList.toggle("is-fav", favorite);
      var lic = lightboxFav.querySelector(".fav-icon");
      if (lic) lic.textContent = favorite ? "\u2764" : "\u2661";
    }
  }

  /* ---------- Gallery quick filter ---------- */
  var searchInput = document.querySelector("[data-gallery-search]");
  var grid = document.querySelector("[data-gallery-grid]");
  var emptyFilter = document.querySelector(".gallery-empty-filter");
  if (searchInput && grid) {
    searchInput.addEventListener("input", function () {
      var q = searchInput.value.trim().toLowerCase();
      var visible = 0;
      grid.querySelectorAll("[data-memory-card]").forEach(function (card) {
        var text = (card.textContent || "").toLowerCase();
        var show = !q || text.indexOf(q) !== -1;
        card.style.display = show ? "" : "none";
        if (show) visible++;
      });
      if (emptyFilter) emptyFilter.hidden = visible !== 0;
    });
  }

  /* ---------- Lightbox ---------- */
  var lightboxIndex = 0;
  var lightboxItems = [];

  function collectLightboxItems() {
    lightboxItems = Array.prototype.slice.call(
      document.querySelectorAll("[data-lightbox-src]")
    );
  }

  function updateLightbox() {
    var item = lightboxItems[lightboxIndex];
    var modal = document.querySelector(".lightbox");
    if (!item || !modal) return;

    modal.querySelector(".lightbox-img").src = item.dataset.lightboxSrc;
    modal.querySelector(".lightbox-img").alt = item.dataset.lightboxTitle || "Memory";
    modal.querySelector(".lightbox-title").textContent = item.dataset.lightboxTitle || "Memory";
    modal.querySelector(".lightbox-caption").textContent = item.dataset.lightboxCaption || "";
    modal.querySelector(".lightbox-date").textContent = item.dataset.lightboxDate || "";
    modal.querySelector(".lightbox-category").textContent = item.dataset.lightboxCategory || "";

    modal.querySelector(".lightbox-counter").textContent =
      (lightboxIndex + 1) + " / " + lightboxItems.length;

    var favButton = modal.querySelector(".lightbox-fav");
    favButton.dataset.photoId = item.dataset.lightboxPhotoId || "";
    favButton.classList.toggle("is-fav", item.dataset.lightboxFavorite === "true");

    modal.querySelectorAll(".lightbox-arrow").forEach(function (arrow) {
      arrow.style.display = lightboxItems.length <= 1 ? "none" : "";
    });
  }

  document.querySelectorAll("[data-lightbox-src]").forEach(function (button) {
    button.addEventListener("click", function () {
      collectLightboxItems();
      lightboxItems.forEach(function (item, idx) {
        if (item === button) lightboxIndex = idx;
      });
      openLightbox();
    });
  });

  function openLightbox() {
    var old = document.querySelector(".lightbox");
    if (old) old.remove();

    var modal = document.createElement("div");
    modal.className = "lightbox";
    modal.innerHTML =
      '<button class="lightbox-close" aria-label="Close">\u00D7</button>' +
      '<button class="lightbox-arrow left" aria-label="Previous">\u2039</button>' +
      '<div class="lightbox-inner">' +
        '<img class="lightbox-img" alt="">' +
        '<div class="lightbox-info">' +
          '<div class="lightbox-meta-top">' +
            '<span class="lightbox-date"></span>' +
            '<span class="lightbox-counter"></span>' +
          '</div>' +
          '<h2 class="lightbox-title"></h2>' +
          '<p class="lightbox-caption"></p>' +
          '<div class="lightbox-meta-bottom">' +
            '<span class="lightbox-category"></span>' +
            '<button class="lightbox-fav" type="button"><span class="fav-icon">\u2661</span><span class="lightbox-fav-label">Favorite</span></button>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<button class="lightbox-arrow right" aria-label="Next">\u203A</button>';

    document.body.appendChild(modal);
    requestAnimationFrame(function () { modal.classList.add("open"); });

    var close = function () {
      modal.classList.remove("open");
      setTimeout(function () { modal.remove(); }, 250);
      document.removeEventListener("keydown", escHandler);
    };

    function escHandler(e) {
      if (e.key === "Escape") {
        close();
      } else if (e.key === "ArrowLeft") {
        var left = modal.querySelector(".lightbox-arrow.left");
        if (left && left.style.display !== "none") left.click();
      } else if (e.key === "ArrowRight") {
        var right = modal.querySelector(".lightbox-arrow.right");
        if (right && right.style.display !== "none") right.click();
      }
    }

    modal.querySelector(".lightbox-close").addEventListener("click", close);
    modal.addEventListener("click", function (e) {
      if (e.target === modal) close();
    });

    modal.querySelector(".lightbox-arrow.left").addEventListener("click", function (e) {
      e.stopPropagation();
      if (lightboxItems.length > 1) {
        lightboxIndex = (lightboxIndex - 1 + lightboxItems.length) % lightboxItems.length;
        updateLightbox();
      }
    });

    modal.querySelector(".lightbox-arrow.right").addEventListener("click", function (e) {
      e.stopPropagation();
      if (lightboxItems.length > 1) {
        lightboxIndex = (lightboxIndex + 1) % lightboxItems.length;
        updateLightbox();
      }
    });

    modal.querySelector(".lightbox-fav").addEventListener("click", function () {
      var photoId = this.dataset.photoId;
      if (!photoId) return;
      fetch(window.location.origin + "/favorite/" + photoId, { method: "POST" })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          updateFavState(photoId, data.favorite);
        })
        .catch(function () { /* ignore */ });
    });

    document.addEventListener("keydown", escHandler);
    updateLightbox();
  }

  /* ---------- Copy invite ---------- */
  document.querySelectorAll(".copy-invite").forEach(function (button) {
    button.addEventListener("click", async function () {
      var code = button.dataset.code;
      var link = window.location.origin + "/invite/" + code;
      try {
        await navigator.clipboard.writeText(link);
        button.textContent = "Copied!";
        setTimeout(function () { button.textContent = "Copy"; }, 1600);
      } catch (err) {
        window.prompt("Copy this private invite link:", link);
      }
    });
  });

  /* ---------- Reveal on scroll ---------- */
  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        entry.target.classList.add("in");
      }
    });
  }, { threshold: 0.08 });

  document.querySelectorAll(".memory-card, .category-tile, .timeline-year, .reveal, .about-card").forEach(function (el) {
    observer.observe(el);
  });

  /* ---------- Hero parallax ---------- */
  var hero = document.querySelector(".hero-cover");
  if (hero) {
    window.addEventListener("mousemove", function (event) {
      var x = (event.clientX / window.innerWidth - 0.5) * 2;
      var y = (event.clientY / window.innerHeight - 0.5) * 2;
      hero.style.setProperty("--mx", (x * 6) + "px");
      hero.style.setProperty("--my", (y * 4) + "px");
    }, { passive: true });
  }
});

/* Public helper used by the login page invite hint */
window.showInviteHelp = function (event) {
  event.preventDefault();
  alert("Ask the owner for a private invitation link. Invite codes are generated only from the owner's Invite Members page.");
};


