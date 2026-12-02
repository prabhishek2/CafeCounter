const state = { menu: [], cart: new Map(), customers: [], isAdmin: false, pendingPage: null, roleLogin: false };
const $ = (selector) => document.querySelector(selector);
const money = (value) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(Number(value || 0));
const api = async (url, options = {}) => {
  const response = await fetch(url, { credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, ...options });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || data.detail || 'Request failed.');
  return data;
};
function notify(message, error = false) {
  const toast = $('#toast'); toast.textContent = message; toast.classList.toggle('error', error); toast.classList.add('show');
  clearTimeout(notify.timer); notify.timer = setTimeout(() => toast.classList.remove('show'), 2800);
}
function element(tag, className, text) { const node = document.createElement(tag); if (className) node.className = className; if (text !== undefined) node.textContent = text; return node; }

function showPage(name) {
  document.querySelectorAll('.page').forEach(page => page.classList.toggle('active', page.id === `page-${name}`));
  document.querySelectorAll('.nav-link').forEach(button => button.classList.toggle('active', button.dataset.page === name));
  if (name === 'menu') loadMenu();
  if (name === 'customers') loadCustomers();
}
document.querySelectorAll('.nav-link').forEach(button => button.addEventListener('click', () => {
  const page = button.dataset.page;
  if ((page === 'menu' || page === 'customers') && !state.isAdmin) return openAdminDialog(page);
  showPage(page);
}));

function openAdminDialog(page = null) {
  state.pendingPage = page;
  $('#login-error').textContent = '';
  $('#admin-password').value = '';
  $('#admin-dialog').classList.remove('hidden');
  setTimeout(() => $('#admin-password').focus(), 30);
}
function closeAdminDialog() {
  $('#admin-dialog').classList.add('hidden'); state.pendingPage = null;
  if (state.roleLogin) { $('#role-dialog').classList.remove('hidden'); state.roleLogin = false; }
}
$('#cancel-login').addEventListener('click', closeAdminDialog);
$('#admin-dialog').addEventListener('click', event => { if (event.target.id === 'admin-dialog') closeAdminDialog(); });
$('#role-customer').addEventListener('click', () => { $('#role-dialog').classList.add('hidden'); showPage('billing'); });
$('#role-admin').addEventListener('click', () => {
  $('#role-dialog').classList.add('hidden');
  if (state.isAdmin) return showPage('menu');
  state.roleLogin = true;
  openAdminDialog('menu');
});
$('#login-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('[type="submit"]'); button.disabled = true;
  try {
    await api('/api/login', { method: 'POST', body: JSON.stringify({ password: $('#admin-password').value }) });
    state.isAdmin = true; $('#admin-label').textContent = 'Admin signed in';
    const page = state.pendingPage; state.roleLogin = false; closeAdminDialog(); notify('Admin access granted.');
    if (page) showPage(page);
  } catch (error) { $('#login-error').textContent = error.message; $('#admin-password').select(); }
  finally { button.disabled = false; }
});
$('#admin-session').addEventListener('click', async () => {
  if (!state.isAdmin) return openAdminDialog();
  try { await api('/api/logout', { method: 'POST', body: '{}' }); }
  finally {
    state.isAdmin = false; $('#admin-label').textContent = 'Admin sign in';
    showPage('billing'); $('#role-dialog').classList.remove('hidden'); notify('Admin signed out.');
  }
});
async function checkAdminSession() {
  try { const session = await api('/api/session'); state.isAdmin = session.authenticated; }
  catch { state.isAdmin = false; }
  $('#admin-label').textContent = state.isAdmin ? 'Admin signed in' : 'Admin sign in';
}

async function loadMenu() {
  try { state.menu = await api('/api/menu'); renderMenu(); renderMenuTable(); }
  catch (error) { notify(error.message, true); $('#menu-grid').replaceChildren(element('div', 'loading', error.message)); }
}
function renderMenu() {
  const grid = $('#menu-grid'); grid.replaceChildren();
  if (!state.menu.length) { grid.append(element('div', 'loading', 'No menu items yet. Add items in Menu Management.')); return; }
  state.menu.forEach((item, index) => {
    const card = element('article', 'menu-card');
    card.append(element('div', 'food-icon', ['🍛','🥘','🍜','🥤','🍰','🍽️'][index % 6]));
    card.append(element('div', 'menu-name', item.item_name));
    const bottom = element('div', 'menu-card-bottom'); bottom.append(element('span', 'price', money(item.price)));
    const add = element('button', 'add-button', '+'); add.type = 'button'; add.title = `Add ${item.item_name}`; add.addEventListener('click', () => addToCart(item)); bottom.append(add); card.append(bottom); grid.append(card);
  });
}
function renderMenuTable() {
  const body = $('#menu-table'); body.replaceChildren();
  if (!state.menu.length) { const row = body.insertRow(); const cell = row.insertCell(); cell.colSpan = 5; cell.className = 'loading'; cell.textContent = 'No menu items found.'; return; }
  state.menu.forEach((item, index) => {
    const row = body.insertRow(); row.insertCell().textContent = String(index + 1); row.insertCell().textContent = item.item_name; row.insertCell().textContent = money(item.price);
    const badge = element('span', 'active-badge', 'Active'); row.insertCell().append(badge);
    const actions = element('div', 'row-actions'); const edit = element('button', 'small-action', 'Edit price'); const del = element('button', 'small-action delete', 'Delete');
    edit.addEventListener('click', async () => { const value = prompt(`New price for ${item.item_name}:`, item.price); if (value === null) return; if (!Number(value) || Number(value) <= 0) return notify('Enter a valid price.', true); try { await api(`/api/menu/${encodeURIComponent(item.item_name)}`, { method: 'PUT', body: JSON.stringify({ price: Number(value) }) }); notify('Price updated.'); loadMenu(); } catch (error) { notify(error.message, true); } });
    del.addEventListener('click', async () => { if (!confirm(`Remove ${item.item_name} from the menu?`)) return; try { await api(`/api/menu/${encodeURIComponent(item.item_name)}`, { method: 'DELETE' }); notify('Menu item removed.'); loadMenu(); } catch (error) { notify(error.message, true); } });
    actions.append(edit, del); const cell = row.insertCell(); cell.className = 'align-right'; cell.append(actions);
  });
}
function addToCart(item) { const current = state.cart.get(item.item_name) || { ...item, quantity: 0 }; current.quantity += 1; state.cart.set(item.item_name, current); renderCart(); }
function changeQuantity(name, amount) { const item = state.cart.get(name); if (!item) return; item.quantity += amount; if (item.quantity < 1) state.cart.delete(name); renderCart(); }
function renderCart() {
  const list = $('#cart-list'); list.replaceChildren();
  if (!state.cart.size) list.append(element('div', 'empty-cart', 'Your bill is empty. Add an item from the menu.'));
  let subtotal = 0;
  state.cart.forEach(item => {
    const line = item.quantity * Number(item.price); subtotal += line;
    const row = element('div', 'cart-row'); const details = element('div'); details.append(element('div', 'cart-name', item.item_name));
    const meta = element('div', 'cart-meta'); const controls = element('div', 'qty-controls');
    const minus = element('button', '', '−'); minus.addEventListener('click', () => changeQuantity(item.item_name, -1));
    const qty = element('span', '', String(item.quantity)); const plus = element('button', '', '+'); plus.addEventListener('click', () => changeQuantity(item.item_name, 1)); controls.append(minus, qty, plus);
    const remove = element('button', 'remove-item', '×'); remove.title = 'Remove item'; remove.addEventListener('click', () => { state.cart.delete(item.item_name); renderCart(); }); meta.append(controls, remove); details.append(meta); row.append(details, element('div', 'cart-line-total', money(line))); list.append(row);
  });
  const tax = Math.round(subtotal * 0.12 * 100) / 100; const total = subtotal + tax;
  $('#subtotal').textContent = money(subtotal); $('#tax').textContent = money(tax); $('#total').textContent = money(total); $('#points-preview').textContent = `${Math.floor(total / 100)} points`;
}
$('#refresh-menu').addEventListener('click', loadMenu);
$('#clear-cart').addEventListener('click', () => { state.cart.clear(); renderCart(); $('#receipt').classList.add('hidden'); });
$('#lookup-customer').addEventListener('click', async () => {
  const phone = $('#phone').value.trim(); if (!phone) return notify('Enter a phone number first.', true);
  try { const customers = await api('/api/customers'); const found = customers.find(c => c.phone === phone); const status = $('#customer-status'); status.textContent = found ? `Customer found · ${found.points} loyalty points` : 'New customer · points will be added after billing'; status.classList.toggle('found', Boolean(found)); }
  catch (error) { notify(error.message, true); }
});
$('#generate-bill').addEventListener('click', async () => {
  const phone = $('#phone').value.trim(); if (!phone) return notify('Enter the customer mobile number.', true);
  const items = [...state.cart.values()].map(({ item_name, quantity }) => ({ item_name, quantity }));
  try {
    const bill = await api('/api/checkout', { method: 'POST', body: JSON.stringify({ phone, items }) });
    state.cart.clear(); renderCart(); showReceipt(bill); notify(`Bill generated · ${bill.points_earned} points earned.`);
    $('#customer-status').textContent = `Customer points after bill: ${bill.total_points}`; $('#customer-status').classList.add('found');
  } catch (error) { notify(error.message, true); }
});
function showReceipt(bill) {
  const receipt = $('#receipt'); receipt.replaceChildren(); receipt.classList.remove('hidden');
  receipt.append(element('h3', '', 'Bill generated'));
  const customer = element('div', 'receipt-line'); customer.append(element('span', '', `Customer · ${bill.phone}`), element('strong', '', `${bill.points_earned} points earned`)); receipt.append(customer);
  bill.items.forEach(item => { const line = element('div', 'receipt-line'); line.append(element('span', '', `${item.item_name} × ${item.quantity}`), element('span', '', money(item.total))); receipt.append(line); });
  [['Subtotal', bill.subtotal], ['Tax (12%)', bill.tax], ['Total payable', bill.total]].forEach(([label, value], index) => { const line = element('div', `receipt-line${index === 2 ? ' receipt-total' : ''}`); line.append(element('span', '', label), element('strong', '', money(value))); receipt.append(line); });
  const actions = element('div', 'receipt-actions'); const print = element('button', 'primary-button', 'Print bill'); print.addEventListener('click', () => window.print()); actions.append(print); receipt.append(actions);
}

$('#add-item-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = new FormData(event.currentTarget); const data = { item_name: form.get('item_name').trim(), price: Number(form.get('price')) };
  try { await api('/api/menu', { method: 'POST', body: JSON.stringify(data) }); event.currentTarget.reset(); notify('Menu item added.'); await loadMenu(); }
  catch (error) { notify(error.message, true); }
});

async function loadCustomers() {
  try { state.customers = await api('/api/customers'); $('#customer-count').textContent = String(state.customers.length); renderCustomers(); }
  catch (error) { notify(error.message, true); }
}
function renderCustomers() {
  const query = $('#customer-search').value.trim().toLowerCase(); const body = $('#customer-table'); body.replaceChildren();
  const shown = state.customers.filter(customer => customer.phone.toLowerCase().includes(query));
  if (!shown.length) { const row = body.insertRow(); const cell = row.insertCell(); cell.colSpan = 4; cell.className = 'loading'; cell.textContent = query ? 'No matching customers.' : 'No customers yet. Points are recorded after a bill.'; return; }
  shown.forEach((customer, index) => { const row = body.insertRow(); row.insertCell().textContent = String(index + 1); row.insertCell().textContent = customer.phone; const points = element('span', 'points-pill', `★ ${customer.points} points`); row.insertCell().append(points); row.insertCell().append(element('span', 'active-badge', 'Active')); });
}
$('#customer-search').addEventListener('input', renderCustomers);

checkAdminSession(); loadMenu(); renderCart();
