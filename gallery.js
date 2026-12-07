"use strict";

const byId = (id) => document.getElementById(id);
const grid = byId("dresses");
const viewer = byId("viewer");
const search = byId("search");
const sort = byId("sort");
const photo = byId("large-photo");
const angles = byId("angles");
const previous = byId("previous");
const next = byId("next");
const dateFormat = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeZone: "UTC" });
let visible = [];
let navigation = [];
let selected;
let opener;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function thumbnail(item, index = 0) {
  const image = element("img");
  image.src = item.photos[index].thumb;
  image.alt = "";
  image.width = 560;
  image.height = 560;
  image.decoding = "async";
  return image;
}

function buttonFor(item, className) {
  const button = element("button", "", className);
  button.type = "button";
  button.setAttribute("aria-label", "View " + item.title);
  button.setAttribute("aria-haspopup", "dialog");
  button.addEventListener("click", () => openDress(item, button));
  return button;
}

function renderFeature() {
  const featured = dresses.filter((item) => Number.isInteger(item.feature));
  featured.sort((a, b) => a.feature - b.feature);
  for (const item of featured) {
    const button = buttonFor(item, "featured");
    button.append(thumbnail(item));
    byId("feature").append(button);
  }
}

function render() {
  const query = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  visible = dresses.filter((item) => {
    const words = [item.title, item.recipient, item.occasion, ...item.fabrics,
      ...item.accessories, ...Object.values(item.patterns)].join(" ").toLowerCase();
    return query.every((word) => words.includes(word));
  });
  if (sort.value === "old") visible.reverse();
  if (sort.value === "az") visible.sort((a, b) => a.title.localeCompare(b.title, "en-GB"));
  const cards = document.createDocumentFragment();
  for (const [index, item] of visible.entries()) {
    const card = buttonFor(item, "card");
    const frame = element("span", "", "card-photo");
    const image = thumbnail(item);
    image.loading = index < 4 ? "eager" : "lazy";
    frame.append(image);
    const detail = item.recipient ? "For " + item.recipient : item.occasion || item.patterns.Skirt;
    card.append(frame, element("h3", item.title));
    if (detail) card.append(element("p", detail, "card-meta"));
    cards.append(card);
  }
  byId("count").textContent = visible.length === 1 ? "1 dress" : visible.length + " dresses";
  if (!visible.length) cards.append(element("p", "No dresses match that search.", "empty"));
  grid.replaceChildren(cards);
}

function showAngle(index) {
  const shot = selected.photos[index];
  photo.src = shot.full;
  photo.alt = selected.title + (selected.photos.length > 1 ? ", photo " + (index + 1) : "");
  byId("full").href = shot.full;
  Array.from(angles.children).forEach((button, i) => {
    button.setAttribute("aria-pressed", String(i === index));
  });
}

function showDress(item) {
  selected = item;
  byId("dress-title").textContent = item.title;
  byId("dress-date").textContent = dateFormat.format(new Date(item.exported));
  byId("commission").textContent = [item.recipient && "For " + item.recipient, item.occasion]
    .filter(Boolean).join(" · ");
  const rows = Object.entries(item.patterns);
  if (item.fabrics.length) rows.push(["Fabrics", item.fabrics.join(", ")]);
  if (item.accessories.length) rows.push(["Details", item.accessories.join(", ")]);
  byId("details").replaceChildren(...rows.flatMap(([key, value]) => [
    element("dt", key), element("dd", value),
  ]));
  angles.replaceChildren();
  if (item.photos.length > 1) {
    item.photos.forEach((_, index) => {
      const button = element("button");
      button.type = "button";
      button.setAttribute("aria-label", "Photo " + (index + 1));
      button.append(thumbnail(item, index));
      button.addEventListener("click", () => showAngle(index));
      angles.append(button);
    });
  }
  showAngle(0);
  const index = navigation.indexOf(item);
  previous.disabled = index <= 0;
  next.disabled = index >= navigation.length - 1;
  viewer.scrollTop = 0;
}

function openDress(item, button) {
  opener = button;
  navigation = visible.includes(item) ? visible : dresses;
  showDress(item);
  viewer.showModal();
}

function step(offset) {
  const item = navigation[navigation.indexOf(selected) + offset];
  if (item) showDress(item);
}

byId("close").addEventListener("click", () => viewer.close());
viewer.addEventListener("click", (event) => {
  if (event.target !== viewer) return;
  const bounds = viewer.getBoundingClientRect();
  if (event.clientX < bounds.left || event.clientX > bounds.right ||
      event.clientY < bounds.top || event.clientY > bounds.bottom) viewer.close();
});
viewer.addEventListener("close", () => opener?.focus());
viewer.addEventListener("keydown", (event) => {
  if (event.key === "ArrowLeft") step(-1);
  if (event.key === "ArrowRight") step(1);
});
previous.addEventListener("click", () => step(-1));
next.addEventListener("click", () => step(1));
search.addEventListener("input", render);
sort.addEventListener("change", render);

renderFeature();
render();
