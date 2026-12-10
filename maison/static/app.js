const $ = (id) => document.getElementById(id);
const money = (n) => new Intl.NumberFormat('hu-HU', { style: 'currency', currency: 'HUF', maximumFractionDigits: 0 }).format(n);
const states = { queued: 'Várakozik', retrying: 'Újrapróbálás folyamatban', failed: 'Üzemeltetői beavatkozás szükséges', fulfilled: 'Feladás előkészítve' };
let orders = JSON.parse(sessionStorage.getItem('maison-orders') || '[]');
let pending = JSON.parse(sessionStorage.getItem('maison-pending') || 'null');
function save() { sessionStorage.setItem('maison-orders', JSON.stringify(orders)); sessionStorage.setItem('maison-pending', JSON.stringify(pending)); }
async function request(path, options = {}) {
  const response = await fetch(path, { ...options, signal: AbortSignal.timeout(6000) });
  const data = await response.json();
  if (!response.ok) { const error = new Error(data.error || 'A kérés sikertelen.'); error.status = response.status; throw error; }
  return data;
}
function element(tag, text, className) { const node = document.createElement(tag); node.textContent = text; if (className) node.className = className; return node; }
async function catalog() {
  try {
    const products = await request('/api/products');
    $('products').replaceChildren(); $('product').replaceChildren();
    for (const [i, p] of products.entries()) {
      const card = element('article', '', 'product-card');
      const art = element('div', '', 'device device-' + i); art.append(element('div', '', 'phone'));
      card.append(art, element('p', `Készleten · ${p.stock} db`, 'stock'), element('h3', p.name), element('p', money(p.price), 'price'));
      $('products').append(card);
      const option = element('option', `${p.name} · ${money(p.price)}`); option.value = p.sku; $('product').append(option);
    }
  } catch { $('products').textContent = 'A katalógus nem elérhető. Frissítsd az oldalt az újrapróbáláshoz.'; }
}
async function send() {
  $('submit').disabled = true; $('retry-send').hidden = true; $('message').textContent = 'Rendelés beküldése…';
  try {
    const order = await request('/api/orders', { method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': pending.key, 'Order-Token': pending.token }, body: JSON.stringify(pending.payload) });
    if (!orders.some((o) => o.id === order.id)) orders.unshift({ id: order.id, token: pending.token });
    pending = null; save(); $('message').textContent = 'A rendelést fogadtuk. A feldolgozás állapota lent követhető.'; await refresh(); await catalog();
  } catch (error) {
    $('message').textContent = error.status ? error.message : 'A kapcsolat megszakadt. Az újrapróbálás ugyanazt a rendelést küldi be.';
    if (error.status && error.status < 500) { pending = null; save(); } else { $('retry-send').hidden = false; }
  } finally { $('submit').disabled = !!pending; }
}
$('order-form').addEventListener('submit', (event) => {
  event.preventDefault();
  if (!pending) pending = { key: crypto.randomUUID(), token: crypto.randomUUID() + crypto.randomUUID(), payload: { customer: $('customer').value, items: [{ sku: $('product').value, quantity: Number($('quantity').value) }] } };
  save(); send();
});
$('retry-send').addEventListener('click', send);
async function refresh() {
  const list = [];
  for (const order of orders.slice(0, 10)) {
    const card = element('article', '', 'order');
    try {
      const data = await request('/api/orders/' + order.id, { headers: { Authorization: 'Bearer ' + order.token } });
      card.append(element('span', states[data.status] || data.status, 'state ' + data.status), element('strong', money(data.total)), element('p', order.id, 'order-id'), element('p', `Feldolgozási próbálkozások: ${data.attempts}`, 'hint'));
      if (data.shipment) card.append(element('p', data.shipment, 'hint'));
      if (data.status === 'failed') card.append(element('p', 'A rendelés megmaradt. Az üzemeltető a szállítói kapcsolat helyreállítása után újraindíthatja.', 'hint'));
    } catch { card.append(element('p', 'Az állapot most nem kérdezhető le. A következő frissítés újrapróbálja.')); }
    list.push(card);
  }
  if (list.length) $('orders').replaceChildren(...list);
}
if (pending) { $('submit').disabled = true; $('retry-send').hidden = false; $('message').textContent = 'Egy korábbi beküldés eredménye bizonytalan. Próbáld újra ugyanazzal a kulccsal.'; }
catalog(); refresh(); setInterval(refresh, 3000);
