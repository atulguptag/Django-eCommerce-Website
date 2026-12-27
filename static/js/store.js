"use strict";

const one = (selector, root = document) => root.querySelector(selector);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const store = document.body.dataset;
const currency = new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2, trailingZeroDisplay: "stripIfInteger",
});
const money = value => currency.format(Number(value));
const pack = option => [option.size, option.flavour].filter(Boolean).join(" · ");
function productName(product) {
  if (!product.brand || product.name.toLowerCase().startsWith(product.brand.toLowerCase())) return product.name;
  return product.brand + " " + product.name;
}

const categoryFilter = one(".category-filter");
if (categoryFilter && matchMedia("(max-width: 760px)").matches &&
    !location.hash.includes("filters") && !one(":checked", categoryFilter)) {
  categoryFilter.open = false;
}

const menu = one("#menu");
function toggleMenu(open) {
  one("#navigation").classList.toggle("show", open);
  menu.setAttribute("aria-expanded", String(open));
}
menu.onclick = () => toggleMenu(menu.getAttribute("aria-expanded") !== "true");
document.addEventListener("click", event => {
  if (!menu.contains(event.target)) toggleMenu(false);
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape") toggleMenu(false);
});

const slides = all(".slide");
const dots = all(".slide-dots button");
function showSlide(index) {
  slides.forEach((slide, i) => {
    slide.hidden = i !== index;
    dots[i].setAttribute("aria-pressed", String(i === index));
  });
}
dots.forEach((button, i) => button.onclick = () => showSlide(i));
all(".slide-buttons button").forEach((button, i) => {
  button.onclick = () => showSlide((slides.findIndex(s => !s.hidden) + (i ? 1 : -1) + slides.length) % slides.length);
});

function productDetail() {
  all(".thumbnails button").forEach(button => button.onclick = () => {
    one("#main-photo").src = one("img", button).src;
    all(".thumbnails button").forEach(b => b.setAttribute("aria-pressed", String(b === button)));
  });
  if (!one("#options")) return;
  const data = one("#detail").dataset;
  const product = { name: one("#detail h1").textContent, brand: data.brand, sample: data.sample === "true" };
  const options = JSON.parse(one("#options").textContent);
  const direct = one("#direct");

  function select(option) {
    const url = new URL(location.href);
    url.searchParams.set("variant", option.id);
    history.replaceState(history.state, "", url);
    one("#price").textContent = money(option.price);
    one("#mrp").textContent = option.discount ? money(option.mrp) : "";
    one("#saving").textContent = option.discount ? option.discount + "% off" : "";
    all("[data-size]").forEach(button => {
      button.setAttribute("aria-pressed", String(button.dataset.size === option.size));
      button.onclick = () => {
        const matches = options.filter(o => o.size === button.dataset.size);
        select(matches.find(o => o.flavour === option.flavour) || matches[0]);
      };
    });
    const flavours = one("#flavours");
    if (flavours) {
      const matches = options.filter(o => o.size === option.size);
      flavours.hidden = !matches.some(o => o.flavour);
      all("button", flavours).forEach(b => b.remove());
      for (const match of matches) {
        const button = document.createElement("button");
        button.className = "choice";
        button.textContent = match.flavour || "Standard";
        button.setAttribute("aria-pressed", String(match === option));
        button.onclick = () => { select(match); one('#flavours [aria-pressed="true"]').focus(); };
        flavours.append(button);
      }
    }
    if (direct) {
      const name = [productName(product), pack(option)].filter(Boolean).join(" — ");
      const text = `Hi ${store.store}, I’m interested in ${product.sample ? "[Sample] " : ""}${name} listed at ${money(option.price)}. Could you share more details?`;
      direct.href = store.whatsapp + "?text=" + encodeURIComponent(text);
    }
  }
  select(options.find(o => o.id === data.selected) || options[0]);
}
productDetail();
