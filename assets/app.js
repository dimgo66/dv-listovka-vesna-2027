const CATALOG_URL = new URL("../src/data/catalog.json", import.meta.url);
const PLACEHOLDER_IMAGE =
  "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

const catalogEl = document.getElementById("catalog");
const groupLinksEl = document.getElementById("group-links");
const groupNavEl = document.getElementById("group-nav");
const searchInput = document.getElementById("search");
const searchClear = document.getElementById("search-clear");
const printBtn = document.getElementById("print-btn");
const searchStatus = document.getElementById("search-status");
const resultSummary = document.getElementById("result-summary");
const emptyState = document.getElementById("empty-state");
const emptyCopy = document.getElementById("empty-copy");
const resetSearch = document.getElementById("reset-search");
const emptyReset = document.getElementById("empty-reset");
const lightbox = document.getElementById("lightbox");
const lightboxImg = lightbox.querySelector(".lightbox-img");
const lightboxClose = lightbox.querySelector(".lightbox-close");
const lightboxKicker = document.getElementById("lightbox-kicker");
const lightboxTitle = document.getElementById("lightbox-title");
const lightboxComposition = document.getElementById("lightbox-composition");
const lightboxMeta = document.getElementById("lightbox-meta");
const lightboxPrev = lightbox.querySelector(".lightbox-prev");
const lightboxNext = lightbox.querySelector(".lightbox-next");
const lightboxCounter = document.getElementById("lightbox-counter");
const lightboxThumbs = document.getElementById("lightbox-thumbs");

const state = {
  groups: [],
  cards: [],
  cardByElement: new WeakMap(),
  linkByGroup: new Map(),
  activeGroup: null,
  lastFocused: null,
  observer: null,
  lightboxItem: null,
  lightboxIndex: 0,
};

function normalize(value) {
  return String(value || "")
    .toLowerCase()
    .replace(/ё/g, "е")
    .replace(/\s+/g, " ")
    .trim();
}

function plural(count, [one, few, many]) {
  const n = Math.abs(count) % 100;
  const n1 = n % 10;
  if (n > 10 && n < 20) return many;
  if (n1 > 1 && n1 < 5) return few;
  if (n1 === 1) return one;
  return many;
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function imageAlt(item, index = 0) {
  const total = item.images?.length || 1;
  return total > 1 ? `${item.title} — изображение ${index + 1} из ${total}` : item.title;
}

function makeBadge(className, text) {
  return el("span", `badge ${className}`, text);
}

function applyPicture(img, picture, item, imageIndex) {
  img.src = picture.src;
  img.srcset = `${picture.src} ${picture.w}w, ${picture.src2x} ${picture.w2x}w`;
  img.sizes = "(max-width: 600px) calc(50vw - 30px), (max-width: 1140px) 22vw, 190px";
  img.width = picture.w;
  img.height = picture.h;
  img.alt = imageAlt(item, imageIndex);
}

function createItemCard(item, groupId, initialIndex) {
  const card = el("article", "item");
  card.dataset.id = item.id;
  card.dataset.sku = item.sku;
  card.dataset.group = groupId;
  card._item = item;
  card._searchText = normalize(
    [item.title, item.sku, item.composition].join(" "),
  );

  const images = item.images || [];
  if (images.length > 1) card.classList.add("has-gallery");
  const imgWrap = el("div", "item-img-wrap");
  const openBtn = el("button", "item-open");
  openBtn.type = "button";
  openBtn.setAttribute("aria-label", `Открыть крупное изображение: ${item.title}`);

  const img = document.createElement("img");
  img.className = "item-img";
  img.decoding = "async";
  img.loading = initialIndex < 18 ? "eager" : "lazy";
  imgWrap.appendChild(img);

  let activeIndex = 0;
  let thumbButtons = [];

  const setImage = (index) => {
    if (!images[index]) return;
    activeIndex = index;
    applyPicture(img, images[index], item, index);
    for (let i = 0; i < thumbButtons.length; i += 1) {
      const active = i === index;
      thumbButtons[i].classList.toggle("is-active", active);
      thumbButtons[i].setAttribute("aria-pressed", String(active));
    }
  };

  if (images.length) {
    setImage(0);
  } else {
    img.remove();
    imgWrap.appendChild(el("span", "item-no-image", "Нет изображения"));
  }

  if (images.length > 1) {
    const thumbs = el("div", "item-thumbs");
    thumbs.setAttribute("role", "group");
    thumbs.setAttribute("aria-label", "Изображения товара");
    thumbButtons = images.map((picture, index) => {
      const button = el("button", "item-thumb");
      button.type = "button";
      button.title = `Изображение ${index + 1}`;
      button.setAttribute("aria-label", `Показать изображение ${index + 1} из ${images.length}`);
      button.setAttribute("aria-pressed", String(index === 0));
      if (index === 0) button.classList.add("is-active");
      const thumbImg = document.createElement("img");
      thumbImg.src = picture.src;
      thumbImg.alt = "";
      thumbImg.decoding = "async";
      thumbImg.loading = "lazy";
      button.appendChild(thumbImg);
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        setImage(index);
      });
      thumbs.appendChild(button);
      return button;
    });
    imgWrap.appendChild(thumbs);
  }

  if (item.sale) {
    imgWrap.appendChild(el("span", "item-sale-badge", "Распродажа"));
  }

  const caption = el("div", "item-caption");
  caption.appendChild(el("h3", "item-title", item.title));

  const meta = el("div", "item-meta");
  if (item.weight) meta.appendChild(makeBadge("badge-weight", item.weight));
  if (item.sku) meta.appendChild(makeBadge("badge-sku", item.sku));
  caption.appendChild(meta);

  if (item.composition) {
    caption.appendChild(el("p", "item-composition", item.composition));
  }

  openBtn.addEventListener("click", () => openLightbox(item, activeIndex));
  card.append(openBtn, imgWrap, caption);
  return card;
}

function setActiveGroup(groupId) {
  if (!groupId || state.activeGroup === groupId) return;
  state.activeGroup = groupId;
  for (const [id, link] of state.linkByGroup) {
    const active = id === groupId;
    link.classList.toggle("is-active", active);
    if (active) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}

function setupScrollSpy(groups) {
  if (!("IntersectionObserver" in window)) return;
  state.observer = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting && !entry.target.hidden)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (visible.length) setActiveGroup(visible[0].target.dataset.group);
    },
    { rootMargin: "-32% 0px -57% 0px", threshold: 0 },
  );
  for (const group of groups) state.observer.observe(group);
}

function renderCatalog(data) {
  const fragment = document.createDocumentFragment();
  const navFragment = document.createDocumentFragment();
  let cardIndex = 0;

  for (const group of data.groups) {
    const groupEl = el("section", "group");
    groupEl.id = `group-${group.id}`;
    groupEl.dataset.group = group.id;
    groupEl.setAttribute("aria-labelledby", `group-${group.id}-title`);

    const header = el("header", "group-header");
    const sprig = document.createElement("img");
    sprig.className = "group-sprig";
    sprig.src = "/images/spring-sprig.svg";
    sprig.alt = "";
    sprig.setAttribute("aria-hidden", "true");
    const title = el("h2", "group-title", group.title);
    title.id = `group-${group.id}-title`;
    header.append(sprig, title);
    groupEl.appendChild(header);

    for (const sectionData of group.sections || []) {
      const section = el("section", "catalog-section");
      section.dataset.group = group.id;
      section.dataset.section = sectionData.id || "";
      if (sectionData.title) {
        section.appendChild(el("h3", "section-title", sectionData.title));
      }

      const grid = el("div", "grid");
      for (const item of sectionData.items) {
        const card = createItemCard(item, group.id, cardIndex);
        state.cards.push(card);
        grid.appendChild(card);
        cardIndex += 1;
      }
      section.appendChild(grid);
      groupEl.appendChild(section);
    }

    fragment.appendChild(groupEl);
    state.groups.push(groupEl);

    const li = document.createElement("li");
    const link = el("a", "", group.title);
    link.href = `#group-${group.id}`;
    link.dataset.group = group.id;
    link.addEventListener("click", () => setActiveGroup(group.id));
    li.appendChild(link);
    navFragment.appendChild(li);
    state.linkByGroup.set(group.id, link);
  }

  catalogEl.replaceChildren(fragment);
  groupLinksEl.replaceChildren(navFragment);
  catalogEl.setAttribute("aria-busy", "false");

  if (state.groups.length) {
    state.activeGroup = null;
    setActiveGroup(state.groups[0].dataset.group);
    setupScrollSpy(state.groups);
  }
  syncStickyMetrics();
}

function syncStickyMetrics() {
  const navHeight = Math.ceil(groupNavEl.getBoundingClientRect().height);
  document.documentElement.style.setProperty("--nav-actual", `${navHeight}px`);
}

function updateVisibleState(query) {
  const trimmed = query.trim();
  const tokens = normalize(trimmed).split(" ").filter(Boolean);
  let visible = 0;

  for (const card of state.cards) {
    const matches =
      tokens.length === 0 || tokens.every((token) => card._searchText.includes(token));
    card.hidden = !matches;
    if (matches) visible += 1;
  }

  for (const section of catalogEl.querySelectorAll(".catalog-section")) {
    section.hidden = !Array.from(section.querySelectorAll(".item")).some((item) => !item.hidden);
  }

  for (const groupEl of state.groups) {
    const hasVisible = Array.from(groupEl.querySelectorAll(".item")).some((item) => !item.hidden);
    groupEl.hidden = !hasVisible;
    const link = state.linkByGroup.get(groupEl.dataset.group);
    if (link) link.parentElement.hidden = !hasVisible;
  }

  searchClear.hidden = trimmed.length === 0;

  if (trimmed) {
    searchStatus.hidden = false;
    resultSummary.textContent = `Найдено: ${visible} ${plural(visible, [
      "карточка",
      "карточки",
      "карточек",
    ])} по запросу «${trimmed}»`;
  } else {
    searchStatus.hidden = true;
    resultSummary.textContent = "";
  }

  const empty = trimmed.length > 0 && visible === 0;
  emptyState.hidden = !empty;
  catalogEl.hidden = empty;
  if (empty) {
    emptyCopy.textContent = `По запросу «${trimmed}» ничего не нашлось. Попробуйте изменить запрос или найти товар по артикулу.`;
  }

  if (empty || !state.groups.length) return;
  const activeLink = state.linkByGroup.get(state.activeGroup);
  if (!activeLink || activeLink.parentElement.hidden) {
    const firstVisibleLink = Array.from(state.linkByGroup.values()).find(
      (link) => !link.parentElement.hidden,
    );
    if (firstVisibleLink) setActiveGroup(firstVisibleLink.dataset.group);
  }
}

function resetSearchAndShowAll() {
  searchInput.value = "";
  updateVisibleState("");
  searchInput.focus({ preventScroll: true });
}

function searchChanged() {
  updateVisibleState(searchInput.value);
}

function updateLightboxGallery() {
  const item = state.lightboxItem;
  if (!item) return;
  const total = item.images.length;
  const multiple = total > 1;
  lightboxPrev.hidden = !multiple;
  lightboxNext.hidden = !multiple;
  lightboxCounter.hidden = !multiple;
  lightboxThumbs.hidden = !multiple;
  lightboxCounter.textContent = multiple ? `${state.lightboxIndex + 1} / ${total}` : "";
  if (!multiple) return;
  Array.from(lightboxThumbs.children).forEach((button, index) => {
    const active = index === state.lightboxIndex;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-current", active ? "true" : "false");
  });
}

function showLightboxImage(index) {
  const item = state.lightboxItem;
  if (!item) return;
  const total = item.images.length;
  state.lightboxIndex = ((index % total) + total) % total;
  const picture = item.images[state.lightboxIndex];
  lightboxImg.src = picture.src2x || picture.src;
  lightboxImg.alt = imageAlt(item, state.lightboxIndex);
  updateLightboxGallery();
}

function renderLightboxThumbs(item) {
  lightboxThumbs.replaceChildren();
  if (item.images.length < 2) return;
  item.images.forEach((picture, index) => {
    const button = el("button", "lightbox-thumb");
    button.type = "button";
    button.title = `Изображение ${index + 1}`;
    button.setAttribute("aria-label", `Показать изображение ${index + 1} из ${item.images.length}`);
    const thumbImg = document.createElement("img");
    thumbImg.src = picture.src;
    thumbImg.alt = "";
    thumbImg.decoding = "async";
    button.appendChild(thumbImg);
    button.addEventListener("click", () => showLightboxImage(index));
    lightboxThumbs.appendChild(button);
  });
}

function openLightbox(item, startIndex = 0) {
  if (!item.images?.length) return;
  state.lastFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  state.lightboxItem = item;
  state.lightboxIndex = Math.max(0, Math.min(startIndex, item.images.length - 1));
  lightboxKicker.textContent = "Весенняя коллекция 2027";
  lightboxTitle.textContent = item.title;
  lightboxComposition.textContent = item.composition || "";
  lightboxMeta.replaceChildren();
  if (item.weight) lightboxMeta.appendChild(makeBadge("badge-weight", item.weight));
  if (item.sku) lightboxMeta.appendChild(makeBadge("badge-sku", item.sku));
  renderLightboxThumbs(item);
  showLightboxImage(state.lightboxIndex);

  if (typeof lightbox.showModal === "function") {
    lightbox.showModal();
  } else {
    lightbox.setAttribute("open", "");
  }
  document.body.classList.add("lightbox-open");
}

function closeLightbox() {
  if (typeof lightbox.close === "function" && lightbox.open) lightbox.close();
  else lightbox.removeAttribute("open");
}

lightbox.addEventListener("close", () => {
  document.body.classList.remove("lightbox-open");
  lightboxImg.src = PLACEHOLDER_IMAGE;
  lightboxImg.alt = "";
  state.lightboxItem = null;
  state.lightboxIndex = 0;
  lightboxThumbs.replaceChildren();
  lightboxThumbs.hidden = true;
  lightboxPrev.hidden = true;
  lightboxNext.hidden = true;
  lightboxCounter.hidden = true;
  state.lastFocused?.focus?.({ preventScroll: true });
});
lightboxClose.addEventListener("click", closeLightbox);
lightboxPrev.addEventListener("click", () => showLightboxImage(state.lightboxIndex - 1));
lightboxNext.addEventListener("click", () => showLightboxImage(state.lightboxIndex + 1));
lightbox.addEventListener("keydown", (event) => {
  if (!state.lightboxItem || state.lightboxItem.images.length < 2) return;
  if (event.key === "ArrowLeft") {
    event.preventDefault();
    showLightboxImage(state.lightboxIndex - 1);
  } else if (event.key === "ArrowRight") {
    event.preventDefault();
    showLightboxImage(state.lightboxIndex + 1);
  }
});
lightbox.addEventListener("click", (event) => {
  if (event.target === lightbox) closeLightbox();
});

searchInput.addEventListener("input", searchChanged);
searchClear.addEventListener("click", resetSearchAndShowAll);
resetSearch.addEventListener("click", resetSearchAndShowAll);
emptyReset.addEventListener("click", resetSearchAndShowAll);

document.addEventListener("keydown", (event) => {
  if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.altKey) return;
  const target = event.target;
  const typing =
    target instanceof HTMLElement &&
    (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable);
  if (event.key === "/" && !typing && !lightbox.open) {
    event.preventDefault();
    searchInput.focus();
    searchInput.select();
  }
  if (event.key === "Escape" && target === searchInput && searchInput.value) {
    event.preventDefault();
    resetSearchAndShowAll();
  }
});

printBtn.addEventListener("click", async () => {
  printBtn.disabled = true;
  const images = Array.from(
    catalogEl.querySelectorAll(
      ".item:not([hidden]) .item-img, .item:not([hidden]) .item-thumb img",
    ),
  );
  const pending = images
    .filter((img) => !img.complete)
    .map((img) => {
      img.loading = "eager";
      return new Promise((resolve) => {
        img.addEventListener("load", resolve, { once: true });
        img.addEventListener("error", resolve, { once: true });
      });
    });
  if (pending.length) {
    await Promise.race([Promise.all(pending), new Promise((resolve) => setTimeout(resolve, 2500))]);
  }
  printBtn.disabled = false;
  window.print();
});

async function init() {
  if ("ResizeObserver" in window) {
    new ResizeObserver(syncStickyMetrics).observe(groupNavEl);
  }
  window.addEventListener("resize", syncStickyMetrics, { passive: true });

  const compactSearch = window.matchMedia("(max-width: 560px)");
  const syncSearchPlaceholder = () => {
    searchInput.placeholder = compactSearch.matches
      ? "Название или артикул"
      : "Поиск по названию или артикулу";
  };
  syncSearchPlaceholder();
  compactSearch.addEventListener?.("change", syncSearchPlaceholder);

  try {
    const response = await fetch(CATALOG_URL);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    renderCatalog(data);
    updateVisibleState("");
    if (location.hash && /^#group-/.test(location.hash)) {
      const target = document.querySelector(location.hash);
      if (target) requestAnimationFrame(() => target.scrollIntoView({ block: "start" }));
    }
  } catch (error) {
    console.error("Не удалось загрузить каталог:", error);
    catalogEl.setAttribute("aria-busy", "false");
    const box = el("div", "catalog-error");
    box.append(
      el("p", "", "Не удалось загрузить весенний каталог."),
      el("small", "", "Проверьте соединение и обновите страницу."),
    );
    catalogEl.replaceChildren(box);
  }
}

init();
