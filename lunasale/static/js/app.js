/* Luna Sale front end — talks to the Flask API with fetch().
   Each page has <body data-page="..."> and runs its own function below. */

// ---------- helpers ----------
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const rupees = (n) => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const CATEGORY_ICONS = { Electronics: "🎧", Fashion: "👕", Home: "🏠", Books: "📚", Sports: "🏋️" };
function catClass(cat) {
  let h = 0; for (const ch of cat || "") h = (h + ch.charCodeAt(0)) % 6;
  return "cat-" + h;
}
// Used only when a product has no image URL
const NAME_ICONS = [
  ["earbud", "🎧"], ["headphone", "🎧"], ["watch", "⌚"], ["power bank", "🔋"], ["keyboard", "⌨️"],
  ["phone", "📱"], ["laptop", "💻"], ["t-shirt", "👕"], ["shirt", "👕"], ["jacket", "🧥"], ["shoe", "👟"],
  ["wallet", "👛"], ["bag", "👜"], ["bottle", "🧴"], ["mug", "☕"], ["lamp", "💡"], ["candle", "🕯️"],
  ["book", "📘"], ["python", "🐍"], ["habit", "📗"], ["yoga", "🧘"], ["dumbbell", "🏋️"],
];
function iconFor(p) {
  const n = (p.name || "").toLowerCase();
  const hit = NAME_ICONS.find(([k]) => n.includes(k));
  return hit ? hit[1] : CATEGORY_ICONS[p.category] || "🛍️";
}
function thumb(p, extra = "") {
  if (p.image_url) return `<img class="thumb ${extra}" src="${esc(p.image_url)}" alt="${esc(p.name)}" loading="lazy">`;
  return `<div class="thumb ${catClass(p.category || p.name)} ${extra}" aria-hidden="true">${iconFor(p)}</div>`;
}

async function api(path, options = {}) {
  const res = await fetch("/api" + path, {
    method: options.method || "GET",
    headers: options.body ? { "Content-Type": "application/json" } : {},
    body: options.body ? JSON.stringify(options.body) : undefined,
    credentials: "same-origin",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || "Something went wrong");
    err.status = res.status;
    throw err;
  }
  return data;
}

let toastTimer;
function toast(msg, isError = false) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show" + (isError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.className = "toast"), 2600);
}

function setCartCount(n) {
  const el = $("#cartCount");
  el.textContent = n;
  el.classList.toggle("hidden", !n);
}

function goLogin() {
  location.href = "/login?next=" + encodeURIComponent(location.pathname + location.search);
}

// ---------- shared: who is logged in ----------
let currentUser = null;
async function loadUser() {
  const { user } = await api("/auth/me");
  currentUser = user;
  $("#loginLink").classList.toggle("hidden", !!user);
  $("#logoutBtn").classList.toggle("hidden", !user);
  $("#ordersLink").classList.toggle("hidden", !user);
  $("#adminLink").classList.toggle("hidden", !(user && user.is_admin));
  if (user) {
    api("/cart").then((c) => setCartCount(c.count)).catch(() => {});
  }
  return user;
}

$("#logoutBtn").addEventListener("click", async () => {
  await api("/auth/logout", { method: "POST" });
  location.href = "/";
});

async function addToCart(productId, quantity = 1) {
  if (!currentUser) return goLogin();
  try {
    const cart = await api("/cart/items", { method: "POST", body: { product_id: productId, quantity } });
    setCartCount(cart.count);
    toast("Added to cart ✓");
  } catch (e) {
    toast(e.message, true);
  }
}

// ---------- page: home (list + search + filter) ----------
async function pageHome() {
  const params = new URLSearchParams(location.search);
  const state = { q: params.get("q") || "", category: params.get("category") || "", sort: params.get("sort") || "newest", page: 1 };
  $("#navSearch").value = state.q;
  $("#sortSelect").value = state.sort;

  const { categories } = await api("/products/categories");
  const chips = $("#categoryChips");
  chips.innerHTML = ["", ...categories].map((c) =>
    `<button class="chip ${c === state.category ? "active" : ""}" data-cat="${esc(c)}">${c ? esc(c) : "All"}</button>`).join("");
  chips.addEventListener("click", (e) => {
    const b = e.target.closest(".chip"); if (!b) return;
    state.category = b.dataset.cat; state.page = 1;
    $$(".chip", chips).forEach((x) => x.classList.toggle("active", x === b));
    load();
  });
  $("#sortSelect").addEventListener("change", (e) => { state.sort = e.target.value; state.page = 1; load(); });

  // live search on the home page (no page reload)
  $("#searchForm").addEventListener("submit", (e) => {
    e.preventDefault(); state.q = $("#navSearch").value.trim(); state.page = 1; load();
  });
  let typing;
  $("#navSearch").addEventListener("input", () => {
    clearTimeout(typing);
    typing = setTimeout(() => { state.q = $("#navSearch").value.trim(); state.page = 1; load(); }, 350);
  });

  async function load() {
    const grid = $("#productGrid");
    grid.innerHTML = Array(8).fill('<div class="skeleton"></div>').join("");
    const qs = new URLSearchParams({ page: state.page, sort: state.sort });
    if (state.q) qs.set("q", state.q);
    if (state.category) qs.set("category", state.category);
    history.replaceState(null, "", "/?" + qs.toString());

    const data = await api("/products?" + qs.toString());
    $("#resultInfo").textContent = state.q
      ? `${data.total} result${data.total === 1 ? "" : "s"} for “${state.q}”`
      : `${data.total} products`;

    if (!data.products.length) {
      grid.innerHTML = `<div class="empty" style="grid-column:1/-1"><h2>No products found</h2><p class="muted">Try a different search or category.</p></div>`;
    } else {
      grid.innerHTML = data.products.map((p) => `
        <article class="product">
          <a class="thumb-link" href="/product/${p.id}">${thumb(p)}</a>
          <div class="product-body">
            <span class="product-cat">${esc(p.category)}</span>
            <a class="product-name" href="/product/${p.id}">${esc(p.name)}</a>
            ${p.stock === 0 ? '<span class="stock-low">Out of stock</span>' : p.stock <= 5 ? `<span class="stock-low">Only ${p.stock} left</span>` : ""}
            <div class="product-foot">
              <span class="price">${rupees(p.price)}</span>
              <button class="icon-btn" data-add="${p.id}" ${p.stock === 0 ? "disabled" : ""} aria-label="Add ${esc(p.name)} to cart">+</button>
            </div>
          </div>
        </article>`).join("");
    }

    const pager = $("#pager");
    pager.innerHTML = data.pages > 1
      ? Array.from({ length: data.pages }, (_, i) => `<button class="${i + 1 === data.page ? "active" : ""}" data-page="${i + 1}">${i + 1}</button>`).join("")
      : "";
  }

  $("#productGrid").addEventListener("click", (e) => {
    const b = e.target.closest("[data-add]"); if (b) addToCart(Number(b.dataset.add));
  });
  $("#pager").addEventListener("click", (e) => {
    const b = e.target.closest("[data-page]"); if (!b) return;
    state.page = Number(b.dataset.page); load(); window.scrollTo({ top: 0, behavior: "smooth" });
  });

  load();
}

// ---------- page: single product ----------
async function pageProduct() {
  const id = Number(location.pathname.split("/").pop());
  const box = $("#productDetail");
  try {
    const { product: p } = await api("/products/" + id);
    document.title = p.name + " · Luna Sale";
    let qty = 1;
    box.innerHTML = `
      ${thumb(p)}
      <div>
        <span class="product-cat">${esc(p.category)}</span>
        <h1>${esc(p.name)}</h1>
        <div class="price">${rupees(p.price)}</div>
        <p class="muted">${esc(p.description || "")}</p>
        <p>${p.stock > 0 ? `<strong>${p.stock}</strong> in stock` : '<span class="stock-low">Out of stock</span>'}</p>
        <div class="buy-row">
          <div class="qty"><button id="minus" aria-label="Less">−</button><span id="qtyVal">1</span><button id="plus" aria-label="More">+</button></div>
          <button class="btn primary" id="addBtn" ${p.stock === 0 ? "disabled" : ""}>Add to cart</button>
        </div>
      </div>`;
    $("#minus").onclick = () => { qty = Math.max(1, qty - 1); $("#qtyVal").textContent = qty; };
    $("#plus").onclick = () => { qty = Math.min(p.stock || 1, qty + 1); $("#qtyVal").textContent = qty; };
    $("#addBtn").onclick = () => addToCart(p.id, qty);
  } catch {
    box.innerHTML = `<div class="empty" style="grid-column:1/-1"><h2>Product not found</h2><a class="btn primary" href="/">Back to shop</a></div>`;
  }
}

// ---------- page: cart ----------
async function pageCart() {
  if (!currentUser) return goLogin();
  const list = $("#cartItems"), summary = $("#cartSummary");

  function render(cart) {
    setCartCount(cart.count);
    if (!cart.items.length) {
      list.innerHTML = `<div class="empty"><h2>Your cart is empty</h2><p class="muted">Find something you like.</p><a class="btn primary" href="/">Start shopping</a></div>`;
      summary.classList.add("hidden");
      return;
    }
    summary.classList.remove("hidden");
    list.innerHTML = cart.items.map((i) => `
      <div class="line">
        <a href="/product/${i.product_id}">${thumb({ ...i, category: "" })}</a>
        <div>
          <a class="line-name" href="/product/${i.product_id}">${esc(i.name)}</a>
          <div class="muted">${rupees(i.price)} each</div>
          <div class="line-actions">
            <div class="qty">
              <button data-dec="${i.id}" data-q="${i.quantity}" aria-label="Less">−</button>
              <span>${i.quantity}</span>
              <button data-inc="${i.id}" data-q="${i.quantity}" aria-label="More">+</button>
            </div>
            <button class="remove" data-remove="${i.id}">Remove</button>
          </div>
        </div>
        <strong>${rupees(i.line_total)}</strong>
      </div>`).join("");
    summary.innerHTML = `
      <h2>Order summary</h2>
      <div class="sum-row"><span>Items (${cart.count})</span><span>${rupees(cart.total)}</span></div>
      <div class="sum-row"><span>Delivery</span><span>Free</span></div>
      <div class="sum-row total"><span>Total</span><span>${rupees(cart.total)}</span></div>
      <a class="btn primary block" href="/checkout">Checkout</a>`;
  }

  list.addEventListener("click", async (e) => {
    const t = e.target;
    try {
      if (t.dataset.inc) render(await api(`/cart/items/${t.dataset.inc}`, { method: "PUT", body: { quantity: Number(t.dataset.q) + 1 } }));
      else if (t.dataset.dec) {
        const q = Number(t.dataset.q) - 1;
        render(q < 1
          ? await api(`/cart/items/${t.dataset.dec}`, { method: "DELETE" })
          : await api(`/cart/items/${t.dataset.dec}`, { method: "PUT", body: { quantity: q } }));
      } else if (t.dataset.remove) render(await api(`/cart/items/${t.dataset.remove}`, { method: "DELETE" }));
    } catch (err) { toast(err.message, true); }
  });

  render(await api("/cart"));
}

// ---------- page: checkout ----------
async function pageCheckout() {
  if (!currentUser) return goLogin();
  const cart = await api("/cart");
  if (!cart.items.length) { location.href = "/cart"; return; }
  $("#checkoutForm").shipping_name.value = currentUser.name;
  $("#checkoutSummary").innerHTML = `
    <h2>Your items</h2>
    ${cart.items.map((i) => `<div class="sum-row"><span>${esc(i.name)} × ${i.quantity}</span><span>${rupees(i.line_total)}</span></div>`).join("")}
    <div class="sum-row total"><span>Total</span><span>${rupees(cart.total)}</span></div>`;

  const submitBtn = $("#checkoutForm button");
  submitBtn.disabled = false; // page is ready now
  $("#checkoutForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = submitBtn; btn.disabled = true;
    try {
      const body = Object.fromEntries(new FormData(e.target));
      const { order } = await api("/orders", { method: "POST", body });
      location.href = "/orders?placed=" + order.id;
    } catch (err) {
      $("#checkoutError").textContent = err.message; btn.disabled = false;
    }
  });
}

// ---------- page: my orders ----------
function orderCard(o, { cancellable }) {
  const date = new Date(o.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
  return `
    <div class="card">
      <div class="order-head">
        <div><h3>Order #${o.id}</h3><span class="muted" style="font-size:14px">${date}</span></div>
        <span class="badge ${o.status}">${o.status}</span>
      </div>
      <ul class="order-items">
        ${o.items.map((i) => `<li><span>${esc(i.product_name)} × ${i.quantity}</span><span>${rupees(i.unit_price * i.quantity)}</span></li>`).join("")}
      </ul>
      <div class="order-foot">
        <span class="muted" style="font-size:14px">Deliver to: ${esc(o.shipping_name)}, ${esc(o.shipping_address)}</span>
        <div class="row" style="align-items:center">
          <strong>${rupees(o.total)}</strong>
          ${cancellable && o.status === "placed" ? `<button class="btn danger small" data-cancel="${o.id}">Cancel</button>` : ""}
        </div>
      </div>
    </div>`;
}

async function pageOrders() {
  if (!currentUser) return goLogin();
  const box = $("#ordersList");
  const placed = new URLSearchParams(location.search).get("placed");
  if (placed) { toast(`Order #${placed} placed! 🎉`); history.replaceState(null, "", "/orders"); }

  async function load() {
    const { orders } = await api("/orders");
    box.innerHTML = orders.length
      ? orders.map((o) => orderCard(o, { cancellable: true })).join("")
      : `<div class="card empty"><h2>No orders yet</h2><a class="btn primary" href="/">Start shopping</a></div>`;
  }
  box.addEventListener("click", async (e) => {
    const id = e.target.dataset.cancel; if (!id) return;
    if (!confirm(`Cancel order #${id}?`)) return;
    try { await api(`/orders/${id}/cancel`, { method: "POST" }); toast("Order cancelled"); load(); }
    catch (err) { toast(err.message, true); }
  });
  load();
}

// ---------- pages: login / register ----------
function authPage(formId, endpoint) {
  if (currentUser) { location.href = "/"; return; }
  $(formId).addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector("button"); btn.disabled = true;
    try {
      await api(endpoint, { method: "POST", body: Object.fromEntries(new FormData(e.target)) });
      const next = new URLSearchParams(location.search).get("next");
      location.href = next && next.startsWith("/") && !next.startsWith("//") ? next : "/";
    } catch (err) {
      $("#authError").textContent = err.message; btn.disabled = false;
    }
  });
}

// ---------- page: admin ----------
async function pageAdmin() {
  if (!currentUser) return goLogin();
  if (!currentUser.is_admin) { location.href = "/"; return; }

  $$(".tab").forEach((t) => t.addEventListener("click", () => {
    $$(".tab").forEach((x) => x.classList.toggle("active", x === t));
    $("#tab-products").classList.toggle("hidden", t.dataset.tab !== "products");
    $("#tab-orders").classList.toggle("hidden", t.dataset.tab !== "orders");
    if (t.dataset.tab === "orders") loadOrders();
  }));

  const form = $("#productForm");
  let products = [];

  function resetForm() {
    form.reset(); form.id.value = "";
    $("#formTitle").textContent = "Add a product"; $("#saveBtn").textContent = "Add product";
    $("#cancelEdit").classList.add("hidden"); $("#adminError").textContent = "";
  }
  $("#cancelEdit").onclick = resetForm;

  async function loadProducts() {
    const data = await api("/products?per_page=50&sort=newest");
    products = data.products;
    $("#adminProducts tbody").innerHTML = products.map((p) => `
      <tr>
        <td><strong>${esc(p.name)}</strong></td>
        <td>${esc(p.category)}</td>
        <td>${rupees(p.price)}</td>
        <td>${p.stock}</td>
        <td class="actions">
          <button class="btn ghost small" data-edit="${p.id}">Edit</button>
          <button class="btn danger small" data-del="${p.id}">Delete</button>
        </td>
      </tr>`).join("");
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(form));
    const id = body.id; delete body.id;
    try {
      if (id) await api(`/products/${id}`, { method: "PUT", body });
      else await api("/products", { method: "POST", body });
      toast(id ? "Product updated" : "Product added");
      resetForm(); loadProducts();
    } catch (err) { $("#adminError").textContent = err.message; }
  });

  $("#adminProducts").addEventListener("click", async (e) => {
    const editId = e.target.dataset.edit, delId = e.target.dataset.del;
    if (editId) {
      const p = products.find((x) => x.id == editId);
      for (const k of ["id", "name", "category", "price", "stock", "image_url", "description"]) form[k].value = p[k] ?? "";
      $("#formTitle").textContent = "Edit product"; $("#saveBtn").textContent = "Save changes";
      $("#cancelEdit").classList.remove("hidden");
      form.scrollIntoView({ behavior: "smooth" });
    }
    if (delId && confirm("Delete this product?")) {
      try { await api(`/products/${delId}`, { method: "DELETE" }); toast("Product deleted"); loadProducts(); }
      catch (err) { toast(err.message, true); }
    }
  });

  async function loadOrders() {
    const { orders } = await api("/orders/all");
    $("#adminOrders tbody").innerHTML = orders.length ? orders.map((o) => `
      <tr>
        <td>#${o.id}</td>
        <td>${esc(o.shipping_name)}<br><span class="muted">${esc(o.email)}</span></td>
        <td>${o.items.reduce((n, i) => n + i.quantity, 0)}</td>
        <td>${rupees(o.total)}</td>
        <td>${new Date(o.created_at).toLocaleDateString("en-IN")}</td>
        <td>
          <select data-status="${o.id}" ${o.status === "cancelled" ? "disabled" : ""}>
            ${["placed", "shipped", "delivered", "cancelled"].map((s) => `<option ${s === o.status ? "selected" : ""}>${s}</option>`).join("")}
          </select>
        </td>
      </tr>`).join("") : `<tr><td colspan="6" class="muted">No orders yet</td></tr>`;
  }
  $("#adminOrders").addEventListener("change", async (e) => {
    const id = e.target.dataset.status; if (!id) return;
    try { await api(`/orders/${id}/status`, { method: "PUT", body: { status: e.target.value } }); toast("Status updated"); loadOrders(); }
    catch (err) { toast(err.message, true); loadOrders(); }
  });

  loadProducts();
}

// ---------- start ----------
const PAGES = {
  home: pageHome, product: pageProduct, cart: pageCart, checkout: pageCheckout, orders: pageOrders,
  login: () => authPage("#loginForm", "/auth/login"),
  register: () => authPage("#registerForm", "/auth/register"),
  admin: pageAdmin,
};

loadUser().then(() => {
  const run = PAGES[document.body.dataset.page];
  if (run) run();
  // On non-home pages, the search box takes you to the shop with results
}).catch(() => toast("Can't reach the server", true));
