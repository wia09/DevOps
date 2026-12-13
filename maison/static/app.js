"use strict";
const $ = (id) => document.getElementById(id);
const escapeHTML = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const money = (n) =>
  new Intl.NumberFormat("hu-HU", {
    style: "currency",
    currency: "HUF",
    maximumFractionDigits: 0,
  }).format(n);
const date = (n) =>
  n
    ? new Date(n * 1000).toLocaleString("hu-HU", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    : "Adat betöltése…";
const shortId = (id) => String(id).slice(0, 8).toUpperCase();
const paths = {
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  phone:
    "M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z M10 5h4 M11 19h2",
  package: "m3 7 9-5 9 5v10l-9 5-9-5V7z m0 0 9 5 9-5 M12 12v10 M7.5 4.5l9 5",
  flask:
    "M9 3h6 M10 3v6L4 19a1.5 1.5 0 0 0 1.3 2h13.4a1.5 1.5 0 0 0 1.3-2L14 9V3 M7 14h10 M10 17h.01 M14 18h.01",
  layers: "m12 2 10 5-10 5L2 7l10-5z M2 12l10 5 10-5 M2 17l10 5 10-5",
  github:
    "M9 19c-4 1-4-2-6-2 M15 22v-4c0-1 .3-1.6-.5-2 3-.4 6-1.5 6-6a5 5 0 0 0-1.5-3.5 4 4 0 0 0 0-3.5s-1.2-.4-4 1a14 14 0 0 0-7 0c-2.8-1.4-4-1-4-1a4 4 0 0 0 0 3.5A5 5 0 0 0 2.5 10c0 4.5 3 5.6 6 6-.7.4-.5 1-.5 2v4",
  external:
    "M14 3h7v7 M21 3 10 14 M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5",
  menu: "M4 6h16 M4 12h16 M4 18h16",
  book: "M12 5C8 2 5 3 2 4v16c3-1 6-2 10 1 4-3 7-2 10-1V4c-3-1-6-2-10 1z M12 5v16",
  "arrow-right": "M4 12h16 m-6-6 6 6-6 6",
  "arrow-up-right": "M5 19 19 5 M5 5h14v14",
  cart: "M2 3h3l3 13h11l3-9H6 M9 21h.01 M18 21h.01",
  database:
    "M21 5c0 2-4 3-9 3S3 7 3 5s4-3 9-3 9 1 9 3z M3 5v14c0 2 4 3 9 3s9-1 9-3V5 M3 12c0 2 4 3 9 3s9-1 9-3",
  workflow: "M3 3h6v6H3z M15 15h6v6h-6z M6 9v9h9 M9 6h9v9",
  "check-circle": "M22 11a10 10 0 1 1-6-8 M8 11l4 4L22 4",
  shield: "m12 2 9 4v6c0 5-9 10-9 10S3 17 3 12V6l9-4z M8 12l3 3 5-6",
  server:
    "M4 3h16v7H4z M4 14h16v7H4z M7 6.5h.01 M7 17.5h.01 M11 6.5h6 M11 17.5h6",
  clock: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M12 6v6l4 2",
  activity: "M2 12h4l3-9 6 18 3-9h4",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M12 11v6 M12 7h.01",
  lock: "M5 10h14v12H5z M8 10V6a4 4 0 0 1 8 0v4 M12 15v2",
  plus: "M12 5v14 M5 12h14",
  minus: "M5 12h14",
  refresh: "M20 7a9 9 0 1 0 1 9 M20 2v5h-5",
  copy: "M9 9h12v12H9z M15 9V3H3v12h6",
  check: "m5 12 4 4L20 5",
  trash: "M3 6h18 M9 6V3h6v3 M5 6l1 15h12l1-15 M10 10v7 M14 10v7",
};
const icon = (name) =>
  `<span data-icon="${name}" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="${paths[name] || paths.info}"></path></svg></span>`;
function hydrate(root = document) {
  root.querySelectorAll("[data-icon]:empty").forEach((el) => {
    el.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[el.dataset.icon] || paths.info}"></path></svg>`;
    el.setAttribute("aria-hidden", "true");
  });
}
function read(key, fallback) {
  try {
    return JSON.parse(sessionStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
}
function store(key, value) {
  try {
    sessionStorage.setItem(key, JSON.stringify(value));
  } catch {
    toast("A böngésző nem tudja megőrizni a követési adatokat.", true);
  }
}
let orders = read("maison-orders", []);
if (!Array.isArray(orders)) orders = [];
orders = orders.filter(
  (o) => o && typeof o.id === "string" && typeof o.token === "string",
);
let pending = read("maison-pending", null);
if (!pending?.payload || !pending.key || !pending.token) pending = null;
let cart = read("maison-cart", {});
if (!cart || Array.isArray(cart) || typeof cart !== "object") cart = {};
cart = Object.fromEntries(
  Object.entries(cart).filter(
    ([sku, q]) =>
      /^phone-[abc]$/.test(sku) && Number.isInteger(q) && q > 0 && q <= 10,
  ),
);
let products = [],
  selected = orders[0]?.id,
  filter = "all",
  sending = false,
  labBusy = false,
  refreshing = false,
  lastSnapshot = "",
  toastTimer,
  correction = null;
const details = new Map();
const titles = {
  overview: "Áttekintés",
  shop: "Készülékek",
  orders: "Rendelések",
  lab: "Bemutatóműhely",
  project: "A projekt működése",
};
const labels = {
  queued: "Feldolgozás alatt",
  retrying: "Újrapróbálás",
  failed: "Beavatkozás szükséges",
  fulfilled: "Teljesült",
};
const badge = (status) =>
  `<span class="status-badge ${Object.hasOwn(labels, status) ? status : "neutral"}">${escapeHTML(labels[status] || "Betöltés…")}</span>`;
const productName = (sku) => products.find((p) => p.sku === sku)?.name || sku;
function save() {
  store("maison-orders", orders);
  store("maison-pending", pending);
  store("maison-cart", cart);
}
function toast(message, error = false) {
  clearTimeout(toastTimer);
  $("toast").textContent = message;
  $("toast").className = "toast" + (error ? " error" : "");
  $("toast").hidden = false;
  toastTimer = setTimeout(() => {
    $("toast").hidden = true;
  }, 5000);
}
async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    signal: AbortSignal.timeout(6000),
  });
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(data.error || "A kérés sikertelen.");
    error.status = response.status;
    throw error;
  }
  return { data, status: response.status };
}
function newRequest(payload) {
  return {
    key: crypto.randomUUID(),
    token: crypto.randomUUID() + crypto.randomUUID(),
    payload,
    origin: "shop",
  };
}
function postOrder(req) {
  return request("/api/orders", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": req.key,
      "Order-Token": req.token,
    },
    body: JSON.stringify(req.payload),
  });
}
function remember(req, result) {
  let item = orders.find((o) => o.id === result.id);
  if (!item) {
    item = {
      id: result.id,
      token: req.token,
      key: req.key,
      payload: req.payload,
    };
    orders.unshift(item);
  }
  details.set(result.id, { ...details.get(result.id), ...result });
  selected = result.id;
  save();
}
function navigate() {
  const page = location.hash.slice(1).split("/")[0] || "overview";
  const view = Object.hasOwn(titles, page) ? page : "overview";
  document.querySelectorAll("[data-view]").forEach((el) => {
    el.hidden = el.dataset.view !== view;
  });
  document.querySelectorAll("[data-nav]").forEach((el) => {
    el.classList.toggle("active", el.dataset.nav === view);
    if (el.dataset.nav === view) el.setAttribute("aria-current", "page");
    else el.removeAttribute("aria-current");
  });
  $("breadcrumb-title").textContent = titles[view];
  document.title = `${titles[view]} · Maison Orders`;
  closeMenu();
  window.scrollTo(0, 0);
}
const modelInfo = {
  "phone-a": {
    art: "art-a",
    tag: "MINDENNAPI TÁRS",
    description: "Letisztult forma. Minden, ami a hétköznapokhoz kell.",
    specs: ["128 GB", "Zsályazöld"],
  },
  "phone-b": {
    art: "art-b",
    tag: "TÖBB LEHETŐSÉG",
    description: "Több hely az emlékeidnek, meleg árnyalatban.",
    specs: ["256 GB", "Homokkő"],
  },
  "phone-c": {
    art: "art-c",
    tag: "TÁGABB HORIZONT",
    description: "Nagyobb tárhely a legnagyobb terveidhez.",
    specs: ["512 GB", "Óceánkék"],
  },
};
async function catalog() {
  try {
    const result = await request("/api/products");
    products = result.data;
    renderProducts();
    renderCart();
    return products;
  } catch (error) {
    if (!products.length)
      $("products").innerHTML =
        `<div class="surface empty-state"><h3>A katalógus nem elérhető.</h3><p>Ellenőrizd a szolgáltatást, majd frissítsd az oldalt.</p></div>`;
    throw error;
  }
}
function renderProducts() {
  $("products").innerHTML = products
    .map((p) => {
      const meta = modelInfo[p.sku] || modelInfo["phone-a"];
      return `<article class="product-card"><div class="device-art ${meta.art}" aria-hidden="true"><span class="device-tag">${meta.tag}</span><div class="phone-back"><div class="camera"><i></i><i></i><i></i></div></div><div class="phone-front"></div></div><div class="product-info"><p class="product-stock">${p.stock > 0 ? `Készleten · ${p.stock} db` : "Átmenetileg elfogyott"}</p><h3>${escapeHTML(p.name)}</h3><p class="product-description">${meta.description}</p><div class="product-specs">${meta.specs.map((s) => `<span>${s}</span>`).join("")}</div><p class="product-price">${money(p.price)}</p><button class="button secondary full" data-add="${escapeHTML(p.sku)}" aria-label="${escapeHTML(p.name)} kosárba" ${p.stock <= 0 || pending || sending || labBusy ? "disabled" : ""}>${icon("plus")}Kosárba teszem</button></div></article>`;
    })
    .join("");
}
function renderCart() {
  let total = 0,
    count = 0;
  const entries = products.filter((p) => cart[p.sku]);
  $("cart-items").innerHTML = entries.length
    ? entries
        .map((p) => {
          const q = cart[p.sku];
          total += q * p.price;
          count += q;
          return `<div class="cart-row"><span class="mini-device">${icon("phone")}</span><div class="cart-row-body"><strong>${escapeHTML(p.name)}</strong><small>${money(p.price)} / db</small><div class="quantity-control"><button type="button" data-cart="minus" data-sku="${p.sku}" aria-label="${escapeHTML(p.name)} mennyiség csökkentése" ${pending || sending || labBusy ? "disabled" : ""}>${icon("minus")}</button><span>${q}</span><button type="button" data-cart="plus" data-sku="${p.sku}" aria-label="${escapeHTML(p.name)} mennyiség növelése" ${pending || sending || labBusy || q >= Math.min(10, p.stock) ? "disabled" : ""}>${icon("plus")}</button><button type="button" class="cart-remove" data-cart="remove" data-sku="${p.sku}" aria-label="${escapeHTML(p.name)} eltávolítása" ${pending || sending || labBusy ? "disabled" : ""}>${icon("trash")}</button></div></div></div>`;
        })
        .join("")
    : `<div class="cart-empty">${icon("cart")}A kosarad még üres.<br>Válassz egy készüléket a kezdéshez.</div>`;
  $("cart-count").textContent = count;
  $("cart-total").textContent = money(total);
  $("submit").disabled = !count || !!pending || sending || labBusy;
  $("customer").disabled = !!pending || sending || labBusy;
  $("retry-send").hidden = !pending;
  $("retry-send").disabled = sending || labBusy;
}
function changeCart(sku, action) {
  if (pending || sending || labBusy) return;
  const p = products.find((p) => p.sku === sku);
  if (!p) return;
  const q = (cart[sku] || 0) + (action === "plus" ? 1 : -1);
  if (action === "remove" || q <= 0) delete cart[sku];
  else if (q <= Math.min(10, p.stock)) cart[sku] = q;
  else {
    toast("Ebből a készülékből nem adhatsz többet a kosárhoz.", true);
    return;
  }
  save();
  renderCart();
  if (action === "plus") toast(`${p.name} a kosárban.`);
}
async function sendPending() {
  if (!pending || sending || labBusy) return;
  const req = pending;
  sending = true;
  renderCart();
  renderProducts();
  $("message").className = "form-message";
  $("message").textContent = "A rendelés beküldése folyamatban…";
  try {
    const result = await postOrder(req);
    remember(req, result.data);
    pending = null;
    if (req.origin !== "lab") cart = {};
    save();
    $("message").textContent =
      "A rendelést fogadtuk. A feldolgozást a rendelési központban követheted.";
    toast(
      result.status === 200
        ? "A korábban beküldött rendelést találtuk meg."
        : "A rendelésed megérkezett. Követheted a feldolgozást.",
    );
    filter = "all";
    location.hash = "orders";
    await refreshOrders();
    await catalog().catch(() => {});
  } catch (error) {
    $("message").className = "form-message error";
    if (error.status && error.status < 500) {
      pending = null;
      save();
      $("message").textContent = error.message;
      toast(error.message, true);
    } else {
      $("message").textContent =
        "Nem érkezett biztos válasz. Az újrapróbálás ugyanazzal a kulccsal és tartalommal küldi el a rendelést, így nem készül dupla példány.";
    }
  } finally {
    sending = false;
    lockControls();
  }
}
function emptyOrders(text = "Még nincs követett rendelés.") {
  return `<div class="empty-state">${icon("package")}<h3>${text}</h3><p>Indíts rendelést a katalógusból, vagy próbáld ki a bemutatóműhely egyik folyamatát.</p><a class="button secondary" href="#shop">Készülékek megtekintése${icon("arrow-right")}</a></div>`;
}
function renderOrders(force = false) {
  const snapshot = JSON.stringify([
    orders.map((o) => [o.id, details.get(o.id)]),
    selected,
    filter,
    products,
  ]);
  if (!force && snapshot === lastSnapshot) return;
  lastSnapshot = snapshot;
  const visible = orders.filter((o) => {
    const s = details.get(o.id)?.status;
    return (
      filter === "all" ||
      (filter === "active" ? ["queued", "retrying"].includes(s) : s === filter)
    );
  });
  document.querySelectorAll("[data-filter]").forEach((el) => {
    el.classList.toggle("active", el.dataset.filter === filter);
    el.setAttribute(
      "aria-pressed",
      el.dataset.filter === filter ? "true" : "false",
    );
  });
  $("order-total-count").textContent =
    `${orders.length} követett rendelés · automatikus frissítés`;
  if (!visible.some((o) => o.id === selected)) selected = visible[0]?.id;
  $("orders").innerHTML = visible.length
    ? visible
        .map((o) => {
          const d = details.get(o.id);
          return `<button class="order-row ${selected === o.id ? "selected" : ""}" data-order-id="${escapeHTML(o.id)}" aria-pressed="${selected === o.id}"><span class="order-row-icon">${icon("package")}</span><span class="order-row-body"><strong>#${shortId(o.id)}</strong><small>${d?.loadError ? escapeHTML(d.loadError) : date(d?.created)}</small></span><span class="order-row-right"><strong>${d?.total != null ? money(d.total) : "—"}</strong>${badge(d?.status)}</span></button>`;
        })
        .join("")
    : emptyOrders(
        orders.length ? "Ehhez a szűrőhöz nincs rendelés." : undefined,
      );
  renderDetail();
  $("recent-orders").innerHTML = orders.length
    ? orders
        .slice(0, 3)
        .map((o) => {
          const d = details.get(o.id);
          return `<div class="recent-row"><span class="order-row-icon">${icon("package")}</span><div class="order-row-body"><strong>#${shortId(o.id)}</strong><small>${date(d?.created)}</small></div>${badge(d?.status)}<strong class="recent-total">${d?.total != null ? money(d.total) : "—"}</strong><a href="#orders" data-open-order="${escapeHTML(o.id)}" aria-label="${shortId(o.id)} rendelés megnyitása">${icon("arrow-up-right")}</a></div>`;
        })
        .join("")
    : emptyOrders();
}
function renderDetail() {
  const entry = orders.find((o) => o.id === selected),
    d = details.get(selected);
  if (!entry) {
    $("order-detail").innerHTML = "";
    return;
  }
  if (!d?.items) {
    $("order-detail").innerHTML =
      `<div class="empty-state">${icon("package")}<h3>${d?.loadError ? "A rendelés nem olvasható." : "Részletek betöltése…"}</h3><p>${escapeHTML(d?.loadError || "A rendelés állapotát a szerverről kérjük le.")}</p></div>`;
    return;
  }
  const complete = d.status === "fulfilled",
    failed = d.status === "failed";
  const timeline = [
    [
      "done",
      "check",
      "Rendelés rögzítve",
      `${date(d.created)} · A kérés ellenőrzése sikerült.`,
    ],
    [
      "done",
      "database",
      "Készlet lefoglalva",
      "A rendelés és a feldolgozási feladat egy tranzakcióban került az adatbázisba.",
    ],
    [
      complete ? "done" : failed ? "error" : "current",
      "workflow",
      failed
        ? "A feldolgozás beavatkozásra vár"
        : d.status === "retrying"
          ? "A háttérmunkás újrapróbálkozik"
          : "Háttérfeldolgozás",
      `${d.attempts} feldolgozási kísérlet${d.error ? " · Legutóbbi hiba: " + d.error : "."}${failed ? " Az üzemeltetési eljárás alapján újraindítható." : ""}`,
    ],
    [
      complete ? "done" : "",
      "check-circle",
      complete ? "Feladási bizonylat elkészült" : "Feladási bizonylat",
      complete
        ? `${date(d.updated)} · ${Math.max(0, d.updated - d.created).toFixed(1)} mp telt el a rögzítés óta.`
        : "A szállítási szimulátor visszaigazolására vár.",
    ],
  ];
  $("order-detail").innerHTML =
    `<div class="detail-heading"><div><p class="eyebrow">RENDELÉS RÉSZLETEI</p><h2>#${shortId(entry.id)}</h2><p>${escapeHTML(entry.payload?.customer || "Korábban rögzített rendelés")} · ${date(d.created)}</p></div>${badge(d.status)}</div><p class="detail-label">A RENDELÉSED TARTALMA</p><ul class="order-items">${d.items.map((i) => `<li><span class="mini-device">${icon("phone")}</span><div><strong>${escapeHTML(productName(i.sku))}</strong><small>${i.quantity} db × ${money(i.price)}</small></div><strong>${money(i.quantity * i.price)}</strong></li>`).join("")}</ul><div class="order-sum"><span>Rendelés összege</span><strong>${money(d.total)}</strong></div><ol class="timeline">${timeline.map(([cls, ico, title, text]) => `<li class="${cls}"><span class="timeline-point" data-icon="${ico}"></span><div><strong>${title}</strong><p>${escapeHTML(text)}</p></div></li>`).join("")}</ol>${complete ? `<div class="shipment">Feladási bizonylat · szimulált kiszállítás<strong>${escapeHTML(d.shipment)}</strong><button class="button secondary" data-receipt="${escapeHTML(entry.id)}">${icon("arrow-up-right")}Demó bizonylat letöltése</button></div>` : ""}<div class="detail-actions">${entry.key && entry.payload ? `<button class="button outline" data-replay="${escapeHTML(entry.id)}" ${sending || labBusy || pending ? "disabled" : ""}>${icon("copy")}Azonos kérés újraküldése</button><p>A korábbi kulccsal és tartalommal. Az API a meglévő rendelést adja vissza; új készletfoglalás nélkül.</p>` : "<p>A régi felületből megőrzött rendeléshez nincs újraküldési adat. A követése továbbra is működik.</p>"}</div><details class="technical"><summary>Technikai részletek</summary><p>Rendelésazonosító: ${escapeHTML(entry.id)}</p><p>Állapot: ${escapeHTML(d.status)} · Próbálkozások: ${d.attempts}</p><p>Utolsó állapotváltozás: ${date(d.updated)}</p><p>A lépések a pillanatnyi adatbázis-állapotot mutatják; ez nem külön eseménynapló.</p></details>`;
  hydrate($("order-detail"));
}
async function refreshOrders() {
  if (refreshing) return;
  refreshing = true;
  try {
    await Promise.all(
      orders.map(async (o) => {
        try {
          const result = await request(
            "/api/orders/" + encodeURIComponent(o.id),
            { headers: { Authorization: "Bearer " + o.token } },
          );
          details.set(o.id, result.data);
        } catch (error) {
          details.set(o.id, {
            ...details.get(o.id),
            loadError: error.status
              ? "A rendelési hozzáférés nem érvényes vagy a rendelés hiányzik."
              : "A kapcsolat átmenetileg megszakadt.",
          });
        }
      }),
    );
    renderOrders();
  } finally {
    refreshing = false;
  }
}
async function systemStatus() {
  const results = await Promise.allSettled([
    request("/readyz"),
    fetch("/metrics", { signal: AbortSignal.timeout(6000) }).then((r) => {
      if (!r.ok) throw new Error("Metrics unavailable");
      return r.text();
    }),
  ]);
  const ready = results[0].status === "fulfilled";
  $("connection-pill").classList.toggle("offline", !ready);
  $("connection-text").textContent = ready
    ? "API elérhető"
    : "Nincs API-kapcsolat";
  for (const id of ["api-state", "db-state"]) {
    $(id).textContent = ready ? "Elérhető" : "Nem igazolt";
    $(id).className = "health-state " + (ready ? "good" : "bad");
  }
  if (ready) {
    const version = results[0].value.data.version;
    $("footer-version").textContent = version;
    $("environment").textContent =
      version === "dev" ? "FEJLESZTŐI KÖRNYEZET" : "VERZIÓ: " + version;
  }
  let measured = false;
  if (results[1].status === "fulfilled") {
    const raw = results[1].value;
    const metric = (name) => {
      const line = raw.split("\n").find((l) => l.startsWith(name + " "));
      return line ? Number(line.slice(name.length + 1)) : NaN;
    };
    const heartbeat = metric("maison_worker_heartbeat_age_seconds");
    const healthy = Number.isFinite(heartbeat) && heartbeat <= 15;
    $("worker-state").textContent = healthy ? "Aktív" : "Nincs friss életjel";
    $("worker-state").className = "health-state " + (healthy ? "good" : "bad");
    const eligible = metric("maison_slo_eligible_orders"),
      good = metric("maison_slo_good_orders");
    const values = {
      done: metric('maison_jobs{state="done"}'),
      waiting:
        metric('maison_jobs{state="pending"}') +
        metric('maison_jobs{state="processing"}'),
      failed: metric('maison_jobs{state="dead"}'),
      slo:
        eligible > 0
          ? ((100 * good) / eligible).toLocaleString("hu-HU", {
              maximumFractionDigits: 1,
            }) + "%"
          : "—",
    };
    document.querySelectorAll("[data-stat]").forEach((el) => {
      const v = values[el.dataset.stat];
      el.textContent = typeof v === "string" ? v : Number.isFinite(v) ? v : "—";
    });
    measured = true;
  } else {
    $("worker-state").textContent = "Nem mérhető";
    $("worker-state").className = "health-state bad";
    document.querySelectorAll("[data-stat]").forEach((el) => {
      el.textContent = "—";
    });
  }
  $("status-updated").textContent = measured
    ? "Utolsó mérés: " + new Date().toLocaleTimeString("hu-HU")
    : "A metrikák nem elérhetők. A korábbi mérés nem tekinthető frissnek.";
}
function labLog(title, text, http = "", kind = "") {
  const row = document.createElement("div");
  row.className = "lab-log-entry " + kind;
  row.innerHTML = `<span class="log-mark">${kind === "error" ? "!" : kind === "warning" ? "↻" : "✓"}</span><div class="lab-log-content"><strong>${escapeHTML(title)}</strong><p>${escapeHTML(text)}</p></div>${http ? `<span class="lab-log-http">${escapeHTML(http)}</span>` : ""}`;
  $("lab-result").append(row);
}
function labState(text, state = "neutral") {
  $("lab-status").textContent = text;
  $("lab-status").className = "status-badge " + state;
}
function lockControls() {
  for (const id of ["lab-order", "lab-duplicate", "lab-invalid"])
    $(id).disabled = labBusy || sending || !!pending;
  renderCart();
  renderProducts();
  renderOrders(true);
}
function labActions(orderId, allowCorrection = false) {
  const actions = document.createElement("div");
  actions.className = "lab-result-actions";
  if (allowCorrection)
    actions.innerHTML =
      '<button class="button primary" data-lab-action="correct">Javított kérés elküldése' +
      icon("arrow-right") +
      "</button>";
  if (orderId)
    actions.innerHTML += `<a href="#orders" class="button secondary" data-open-order="${escapeHTML(orderId)}">Rendelés megnyitása${icon("arrow-right")}</a>`;
  $("lab-result").append(actions);
}
async function availableProduct() {
  await catalog();
  const p = products.find((p) => p.stock > 0);
  if (!p)
    throw new Error(
      "A bemutatóhoz legalább egy készleten lévő termék szükséges. A készlet véges; feltöltéséhez lásd az üzemeltetési leírást.",
    );
  return p;
}
async function createInLab(req) {
  req.origin = "lab";
  pending = req;
  save();
  try {
    const response = await postOrder(req);
    remember(req, response.data);
    pending = null;
    save();
    return response;
  } catch (error) {
    if (error.status && error.status < 500) {
      pending = null;
      save();
    } else {
      $("message").textContent =
        "Egy műhelyben indított kérés válasza bizonytalan. Azonos tartalommal biztonságosan újraküldhető.";
      labLog(
        "A beküldés eredménye bizonytalan",
        "A kérés megmaradt. A Készülékek oldalon a Beküldés újrapróbálása gomb ugyanazt a kérést küldi el.",
        "",
        "warning",
      );
    }
    throw error;
  }
}
async function waitForOrder(entry) {
  let last = "";
  for (let i = 0; i < 20; i++) {
    const { data } = await request(
      "/api/orders/" + encodeURIComponent(entry.id),
      { headers: { Authorization: "Bearer " + entry.token } },
    );
    details.set(entry.id, data);
    renderOrders();
    if (data.status !== last) {
      labLog(
        labels[data.status] || data.status,
        `Rendelés #${shortId(data.id)} · ${data.attempts} kísérlet · ${date(data.updated)}`,
        "GET 200",
        data.status === "retrying" ? "warning" : "",
      );
      last = data.status;
    }
    if (data.status === "fulfilled") {
      labLog(
        "Feladási bizonylat megérkezett",
        `${data.shipment} · ${(data.updated - data.created).toFixed(1)} mp a rendelés rögzítésétől.`,
        "GET 200",
      );
      return true;
    }
    if (data.status === "failed") {
      labLog(
        "Üzemeltetői beavatkozás szükséges",
        "A háttérfeldolgozás kimerítette az újrapróbálásokat. A rendelés tartósan megmaradt; a runbook alapján helyreállítható.",
        "",
        "error",
      );
      return false;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  labLog(
    "A rendelés továbbra is feldolgozás alatt áll",
    "A követés a Rendelések oldalon automatikusan folytatódik.",
    "",
    "warning",
  );
  return false;
}
async function runLab(type) {
  if (labBusy || sending || pending) {
    toast("Előbb fejezd be a folyamatban lévő beküldést.", true);
    return;
  }
  labBusy = true;
  lockControls();
  const correcting = type === "correct";
  if (!correcting) {
    $("lab-result").replaceChildren();
    correction = null;
  } else $("lab-result").querySelector(".lab-result-actions")?.remove();
  $("lab-title").textContent = {
    success: "Sikeres rendelés · élő folyamat",
    duplicate: "Ismételt beküldés · azonos rendelés",
    invalid: "Hibás kérés · visszagörgetett tranzakció",
    correct: "Hibás kérés javítása · teljes folyamat",
  }[type];
  labState("Fut…", "queued");
  try {
    if (type === "success" || correcting) {
      const req = correcting
        ? correction
        : newRequest({
            customer: "Bemutató · sikeres út",
            items: [{ sku: (await availableProduct()).sku, quantity: 1 }],
          });
      if (!req) throw new Error("Indítsd újra a hibaút bemutatóját.");
      const result = await createInLab(req);
      labLog(
        correcting ? "A javított kérés elfogadva" : "Rendelés elfogadva",
        `#${shortId(result.data.id)} · ${money(result.data.total)} · A készletfoglalás és a háttérfeladat létrejött.`,
        "POST " + result.status,
      );
      const done = await waitForOrder(
        orders.find((o) => o.id === result.data.id),
      );
      labState(
        done ? "Sikeresen teljesült" : "Követés folytatható",
        done ? "fulfilled" : "retrying",
      );
      labActions(result.data.id);
      correction = null;
    } else if (type === "duplicate") {
      let entry = orders.find((o) => o.key && o.payload);
      if (!entry) {
        const p = await availableProduct(),
          req = newRequest({
            customer: "Bemutató · ismételt kérés",
            items: [{ sku: p.sku, quantity: 1 }],
          });
        const first = await createInLab(req);
        entry = orders.find((o) => o.id === first.data.id);
        labLog(
          "Első kérés elfogadva",
          `#${shortId(entry.id)} · Ez az egyetlen új rendelés.`,
          "POST " + first.status,
        );
      } else
        labLog(
          "Meglévő rendelés kiválasztva",
          `#${shortId(entry.id)} · Az eredeti kérés változatlan tartalmát és kulcsát használjuk.`,
        );
      const before = (await request("/api/products")).data;
      const replay = await postOrder(entry);
      if (replay.status !== 200 || replay.data.id !== entry.id)
        throw new Error(
          "Az ismételt kérés eredménye eltér a várt meglévő rendeléstől.",
        );
      labLog(
        "Azonos rendelés érkezett vissza",
        `#${shortId(replay.data.id)} · Az első elfogadás 201-es, az ismétlés 200-as választ ad.`,
        "POST " + replay.status,
      );
      const after = (await request("/api/products")).data;
      const unchanged = before.every(
        (p) => after.find((a) => a.sku === p.sku)?.stock === p.stock,
      );
      labLog(
        unchanged
          ? "A készlet változatlan"
          : "A mérési ablakban változott a készlet",
        unchanged
          ? before
              .map(
                (p) =>
                  `${p.name}: ${p.stock} → ${after.find((a) => a.sku === p.sku).stock} db`,
              )
              .join(" · ")
          : "Másik böngészőlap párhuzamos rendelése is változtathat a készleten. Az API ugyanazt a rendelésazonosítót adta vissza.",
        "GET 200",
        unchanged ? "" : "warning",
      );
      labState("Ismétlés ellenőrizve", "fulfilled");
      labActions(entry.id);
    } else if (type === "invalid") {
      const p = await availableProduct();
      const before = p.stock;
      const req = newRequest({
        customer: "Bemutató · hibás kérés",
        items: [
          { sku: p.sku, quantity: 1 },
          { sku: "zz-demo-missing-product", quantity: 1 },
        ],
      });
      labLog(
        "Két tételt küldünk együtt",
        `${p.name} (1 db) + ismeretlen termék (1 db). A létező tétel készlete a kérés előtt ${before} db.`,
      );
      try {
        await createInLab(req);
        throw new Error("A hibás terméket a szerver váratlanul elfogadta.");
      } catch (error) {
        if (error.status !== 404) throw error;
        labLog(
          "A szerver elutasította a hibás terméket",
          error.message,
          "POST " + error.status,
          "warning",
        );
      }
      const after = (await request("/api/products")).data.find(
        (item) => item.sku === p.sku,
      )?.stock;
      const same = before === after;
      labLog(
        same
          ? "A készletfoglalás visszagördült"
          : "A készlet eltér az előző mintától",
        same
          ? `${p.name}: ${before} → ${after} db. Az elutasított kérés nem hagyott részleges készletfoglalást.`
          : "Párhuzamos kérés is módosíthatta a készletet. A tranzakció viselkedését elkülönített egységteszt is ellenőrzi.",
        "GET 200",
        same ? "" : "warning",
      );
      correction = {
        ...req,
        payload: { ...req.payload, items: [{ sku: p.sku, quantity: 1 }] },
      };
      labLog(
        "A javított kérés elküldhető",
        "Eltávolítjuk az ismeretlen terméket. Az elutasított kérés kulcsával újra lehet próbálkozni, mert abból nem jött létre rendelés.",
      );
      labState("Várt hiba ellenőrizve", "fulfilled");
      labActions(null, true);
    }
  } catch (error) {
    labLog(
      "A bemutató megszakadt",
      error.message || "A kapcsolat megszakadt.",
      error.status ? "HTTP " + error.status : "",
      "error",
    );
    labState("Ellenőrzés szükséges", "failed");
  } finally {
    labBusy = false;
    lockControls();
    await Promise.allSettled([catalog(), refreshOrders(), systemStatus()]);
  }
}
async function downloadReceipt(id) {
  const entry = orders.find((o) => o.id === id);
  if (!entry) return;
  try {
    const { data } = await request(
      "/api/orders/" + encodeURIComponent(id) + "/receipt",
      { headers: { Authorization: "Bearer " + entry.token } },
    );
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2) + "\n"], {
        type: "application/json",
      }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "maison-bizonylat-" + id + ".json";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast("A demó feladási bizonylat letöltése elindult.");
  } catch (error) {
    toast(error.message || "A bizonylat most nem tölthető le.", true);
  }
}
async function replayOrder(id) {
  if (sending || labBusy || pending) return;
  const entry = orders.find((o) => o.id === id);
  if (!entry?.key || !entry.payload) return;
  sending = true;
  lockControls();
  try {
    const result = await postOrder(entry);
    if (result.status !== 200 || result.data.id !== entry.id)
      throw new Error("Az ismételt kérés eltérő rendelést adott vissza.");
    toast("HTTP 200 · ugyanaz a rendelés, új készletfoglalás nélkül.");
    await refreshOrders();
  } catch (error) {
    toast(
      error.message ||
        "Nem érkezett biztos válasz. Ugyanez a kérés biztonságosan újraküldhető.",
      true,
    );
  } finally {
    sending = false;
    lockControls();
  }
}
$("order-form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (pending || sending || labBusy) return;
  const items = products
    .filter((p) => cart[p.sku])
    .map((p) => ({ sku: p.sku, quantity: cart[p.sku] }));
  if (!items.length) return;
  pending = newRequest({ customer: $("customer").value.trim(), items });
  save();
  sendPending();
});
$("retry-send").addEventListener("click", sendPending);
$("lab-order").addEventListener("click", () => runLab("success"));
$("lab-duplicate").addEventListener("click", () => runLab("duplicate"));
$("lab-invalid").addEventListener("click", () => runLab("invalid"));
const mobile = window.matchMedia("(max-width:680px)");
function closeMenu() {
  $("sidebar").classList.remove("open");
  $("sidebar").inert = mobile.matches;
  $("menu-toggle").setAttribute("aria-expanded", "false");
}
$("menu-toggle").addEventListener("click", () => {
  const open = $("sidebar").classList.toggle("open");
  $("sidebar").inert = mobile.matches && !open;
  $("menu-toggle").setAttribute("aria-expanded", String(open));
  if (open) $("menu-close").focus();
});
$("menu-close").addEventListener("click", () => {
  closeMenu();
  $("menu-toggle").focus();
});
mobile.addEventListener("change", closeMenu);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeMenu();
});
document.addEventListener("click", (event) => {
  const target = event.target.closest("button,a");
  if (!target) return;
  if (target.dataset.add) changeCart(target.dataset.add, "plus");
  if (target.dataset.cart) changeCart(target.dataset.sku, target.dataset.cart);
  if (target.dataset.filter) {
    filter = target.dataset.filter;
    renderOrders(true);
  }
  if (target.dataset.orderId) {
    selected = target.dataset.orderId;
    renderOrders(true);
  }
  if (target.dataset.openOrder) {
    selected = target.dataset.openOrder;
    filter = "all";
    renderOrders(true);
  }
  if (target.dataset.replay) replayOrder(target.dataset.replay);
  if (target.dataset.receipt) downloadReceipt(target.dataset.receipt);
  if (target.dataset.labAction === "correct") runLab("correct");
});
window.addEventListener("hashchange", navigate);
hydrate();
navigate();
renderCart();
renderOrders();
if (pending) {
  $("message").textContent =
    "Van egy korábbi, bizonytalan eredményű beküldés. Előbb ugyanazt a kérést próbáld újra.";
  if (pending.payload.customer) $("customer").value = pending.payload.customer;
}
lockControls();
Promise.allSettled([catalog(), refreshOrders(), systemStatus()]);
setInterval(() => {
  if (!document.hidden) refreshOrders();
}, 2000);
setInterval(() => {
  if (!document.hidden) systemStatus();
}, 5000);
setInterval(() => {
  if (!document.hidden && !sending && !labBusy) catalog().catch(() => {});
}, 15000);
