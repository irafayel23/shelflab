from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
import re
from typing import TypedDict

import reflex as rx

from . import database as db
from .database import Row


ROLE_HOME = {"admin": "/admin", "user": "/shop"}
LOW_STOCK = 5
OVERSTOCK = 40
FREE_DELIVERY_CENTS = 30000  # ₱300.00
CATEGORIES = ("Paper", "Writing", "Organization", "Desk", "Uncategorized")
ORDER_STATUSES = db.ORDER_STATUSES
SHOP_SORTS = ("Featured", "Price: Low to high", "Price: High to low", "Name: A–Z")


class Product(TypedDict):
    id: int
    version: int
    name: str
    category: str
    description: str
    price: str
    price_cents: int
    price_input: str
    stock: int
    stock_input: str
    archived: bool
    has_orders: bool
    image_url: str
    in_cart: int
    wishlisted: bool
    status: str
    tone: str


class CartLine(TypedDict):
    id: int
    name: str
    category: str
    image_url: str
    quantity: int
    subtotal: str
    issue: str
    can_add: bool


class Order(TypedDict):
    id: int
    number: str
    customer: str
    placed_at: str
    items: str
    units: int
    total: str
    total_cents: int
    status: str
    status_tone: str
    status_step: int
    note: str


class CategoryShare(TypedDict):
    name: str
    count: int
    percent: int
    percent_css: str
    tone: str


EMPTY_PRODUCT: Product = {
    "id": 0, "version": 0, "name": "", "category": "", "description": "",
    "price": "", "price_cents": 0, "price_input": "", "stock": 0, "stock_input": "",
    "archived": False, "has_orders": False, "image_url": "", "in_cart": 0,
    "wishlisted": False, "status": "", "tone": "",
}


def money(cents: int) -> str:
    whole, remainder = divmod(cents, 100)
    return f"₱{whole:,}.{remainder:02d}"


def status_tone(status: str) -> str:
    return {
        "Confirmed": "blue",
        "Preparing": "amber",
        "Completed": "green",
    }.get(status, "muted")


def status_step_num(status: str) -> int:
    return {
        "Confirmed": 1,
        "Preparing": 2,
        "Completed": 3,
    }.get(status, 1)


def product_view(row: Row) -> Product:
    stock = row["stock"]
    if row["archived"]:
        status, tone = "Archived", "muted"
    elif stock == 0:
        status, tone = "Out of stock", "red"
    elif stock <= LOW_STOCK:
        status, tone = "Low stock", "amber"
    elif stock >= OVERSTOCK:
        status, tone = "Overstock", "blue"
    else:
        status, tone = "In stock", "green"
    keys = row.keys()
    has_orders = bool(row["has_orders"]) if "has_orders" in keys else False
    image_url = str(row["image_url"] or "") if "image_url" in keys else ""
    return {
        "id": row["id"], "version": row["version"], "name": row["name"],
        "category": row["category"], "description": row["description"],
        "price": money(row["price"]), "price_cents": int(row["price"]),
        "price_input": f"{Decimal(row['price']) / 100:.2f}",
        "stock": stock, "stock_input": str(stock), "archived": bool(row["archived"]),
        "has_orders": has_orders, "image_url": image_url,
        "in_cart": 0, "wishlisted": False, "status": status, "tone": tone,
    }


def cart_line(row: Row) -> CartLine:
    issue = ""
    if row["archived"]:
        issue = "Item unavailable. Remove it to check out."
    elif row["quantity"] > row["stock"]:
        issue = f"Only {row['stock']} left in stock."
    keys = row.keys()
    image_url = str(row["image_url"] or "") if "image_url" in keys else ""
    return {
        "id": row["id"], "name": row["name"], "category": row["category"],
        "image_url": image_url, "quantity": row["quantity"],
        "subtotal": money(row["price"] * row["quantity"]),
        "issue": issue, "can_add": not row["archived"] and row["quantity"] < row["stock"],
    }


def order_view(row: Row) -> Order:
    manila_time = datetime.fromisoformat(row["placed_at"]) + timedelta(hours=8)
    keys = row.keys()
    order_status = str(row["status"]) if "status" in keys and row["status"] else "Confirmed"
    note = str(row["note"] or "") if "note" in keys else ""
    return {
        "id": int(row["id"]),
        "number": f"#{row['id']:04d}",
        "customer": row["customer"],
        "placed_at": manila_time.strftime("%b %d, %Y · %I:%M %p"),
        "items": row["items"],
        "units": int(row["units"]),
        "total": money(int(row["total"])),
        "total_cents": int(row["total"]),
        "status": order_status,
        "status_tone": status_tone(order_status),
        "status_step": status_step_num(order_status),
        "note": note,
    }


class StoreState(rx.State):
    session_token: str = rx.SessionStorage(name="shelfside_session")
    access: str = ""
    display_name: str = ""
    auth_mode: str = "login"
    auth_error: str = ""
    show_login_password: bool = False
    show_reg_password: bool = False
    show_reg_confirm: bool = False
    reg_password: str = ""
    reg_confirm: str = ""
    products: list[Product] = []
    orders: list[Order] = []
    my_orders: list[Order] = []
    wishlist_ids: list[int] = []
    cart: list[CartLine] = []
    cart_total: int = 0
    query: str = ""
    tab: str = "inventory"
    shop_tab: str = "catalog"
    stock_filter: str = "All items"
    admin_category: str = "All categories"
    shop_category: str = ""
    shop_sort: str = "Featured"
    in_stock_only: bool = False
    quick_view_id: int = 0
    order_note: str = ""
    order_query: str = ""
    order_status_filter: str = "All statuses"
    editor_open: bool = False
    editor: Product = EMPTY_PRODUCT
    editor_image_url: str = ""
    editor_error: str = ""
    archive_open: bool = False
    archive_target: Product = EMPTY_PRODUCT
    delete_open: bool = False
    delete_target: Product = EMPTY_PRODUCT
    confirmation: str = ""
    _watch_generation: int = 0

    @rx.var
    def visible_products(self) -> list[Product]:
        query = self.query.strip().casefold()
        items = [
            item for item in self.products
            if query in " ".join((item["name"], item["category"], item["description"])).casefold()
            and (self.stock_filter != "Active" or not item["archived"])
            and (self.stock_filter != "Archived" or item["archived"])
            and (self.stock_filter != "Low stock" or (not item["archived"] and item["stock"] <= LOW_STOCK))
            and (self.stock_filter != "Out of stock" or (not item["archived"] and item["stock"] == 0))
            and (self.admin_category == "All categories" or item["category"] == self.admin_category)
            and (not self.shop_category or item["category"] == self.shop_category)
            and (not self.in_stock_only or item["stock"] > 0)
        ]
        if self.access == "user":
            if self.shop_sort == "Price: Low to high":
                items.sort(key=lambda p: (p["price_cents"], p["name"].casefold()))
            elif self.shop_sort == "Price: High to low":
                items.sort(key=lambda p: (-p["price_cents"], p["name"].casefold()))
            elif self.shop_sort == "Name: A–Z":
                items.sort(key=lambda p: p["name"].casefold())
        return items

    @rx.var
    def saved_products(self) -> list[Product]:
        return [item for item in self.products if item["wishlisted"]]

    @rx.var
    def saved_count(self) -> int:
        return sum(1 for item in self.products if item["wishlisted"])

    @rx.var
    def quick_view_product(self) -> Product:
        if not self.quick_view_id:
            return EMPTY_PRODUCT
        return next((item for item in self.products if item["id"] == self.quick_view_id), EMPTY_PRODUCT)

    @rx.var
    def quick_view_open(self) -> bool:
        return self.quick_view_id != 0 and self.quick_view_product["id"] != 0

    @rx.var
    def visible_orders(self) -> list[Order]:
        q = self.order_query.strip().casefold()
        return [
            order for order in self.orders
            if (not q or q in " ".join((order["number"], order["customer"], order["items"], order["status"], order["note"])).casefold())
            and (self.order_status_filter == "All statuses" or order["status"] == self.order_status_filter)
        ]

    @rx.var
    def shop_categories(self) -> list[str]:
        return sorted({item["category"] for item in self.products}, key=str.casefold)

    @rx.var
    def admin_categories(self) -> list[str]:
        return ["All categories", *sorted({item["category"] for item in self.products}, key=str.casefold)]

    @rx.var
    def editor_categories(self) -> list[str]:
        existing = self.editor["category"]
        if existing and existing not in CATEGORIES:
            return [*CATEGORIES, existing]
        return list(CATEGORIES)

    @rx.var
    def active_count(self) -> int:
        return sum(not item["archived"] for item in self.products)

    @rx.var
    def low_count(self) -> int:
        return sum(item["status"] in ("Low stock", "Out of stock") for item in self.products)

    @rx.var
    def total_revenue_text(self) -> str:
        return money(sum(order["total_cents"] for order in self.orders))

    @rx.var
    def visible_orders_revenue_text(self) -> str:
        return money(sum(order["total_cents"] for order in self.visible_orders))

    @rx.var
    def cart_count(self) -> int:
        return sum(line["quantity"] for line in self.cart)

    @rx.var
    def cart_has_issue(self) -> bool:
        return any(line["issue"] for line in self.cart)

    @rx.var
    def cart_total_text(self) -> str:
        return money(self.cart_total)

    @rx.var
    def free_delivery_unlocked(self) -> bool:
        return self.cart_total >= FREE_DELIVERY_CENTS

    @rx.var
    def free_delivery_remaining_text(self) -> str:
        return money(max(0, FREE_DELIVERY_CENTS - self.cart_total))

    @rx.var
    def free_delivery_percent(self) -> str:
        pct = min(100, int((self.cart_total / FREE_DELIVERY_CENTS) * 100)) if FREE_DELIVERY_CENTS else 100
        return f"{pct}%"

    @rx.var
    def category_breakdown(self) -> list[CategoryShare]:
        active = [item for item in self.products if not item["archived"]]
        total = len(active)
        if not total:
            return []
        counts: dict[str, int] = {}
        for item in active:
            counts[item["category"]] = counts.get(item["category"], 0) + 1
        tones = {"Paper": "terracotta", "Writing": "espresso", "Organization": "gold", "Desk": "sage", "Uncategorized": "sage"}
        ordered_names = [cat for cat in CATEGORIES if cat in counts]
        for extra in sorted(counts):
            if extra not in ordered_names:
                ordered_names.append(extra)
        result: list[CategoryShare] = []
        for idx, name in enumerate(ordered_names):
            cnt = counts[name]
            pct = max(8, round((cnt / total) * 100))
            tone = tones.get(name, ("terracotta", "espresso", "gold", "sage")[idx % 4])
            result.append({
                "name": name,
                "count": cnt,
                "percent": pct,
                "percent_css": f"{pct}%",
                "tone": tone,
            })
        return result

    @rx.var
    def reg_password_hint(self) -> str:
        pw = self.reg_password
        confirm = self.reg_confirm
        if not pw and not confirm:
            return "Use at least 8 characters."
        if len(pw) < 8:
            rem = 8 - len(pw)
            return f"{rem} more character{'s' if rem != 1 else ''} needed."
        if not confirm:
            return "Good length — repeat password to confirm."
        if pw != confirm:
            return "Passwords do not match yet."
        return "Passwords match and meet length requirement."

    @rx.var
    def reg_password_ok(self) -> bool:
        return len(self.reg_password) >= 8 and self.reg_password == self.reg_confirm

    @rx.var
    def editor_preview_valid(self) -> bool:
        url = self.editor_image_url.strip()
        return url.startswith("https://") or url.startswith("http://") or url.startswith("/products/")

    def _clear_view(self) -> None:
        self.access = ""
        self.display_name = ""
        self.show_login_password = False
        self.show_reg_password = False
        self.show_reg_confirm = False
        self.reg_password = ""
        self.reg_confirm = ""
        self.products = []
        self.orders = []
        self.my_orders = []
        self.wishlist_ids = []
        self.cart = []
        self.cart_total = 0
        self.confirmation = ""
        self.query = ""
        self.stock_filter = "All items"
        self.admin_category = "All categories"
        self.shop_category = ""
        self.shop_sort = "Featured"
        self.in_stock_only = False
        self.quick_view_id = 0
        self.order_note = ""
        self.order_query = ""
        self.order_status_filter = "All statuses"
        self.tab = "inventory"
        self.shop_tab = "catalog"
        self.editor_open = False
        self.editor = EMPTY_PRODUCT
        self.editor_image_url = ""
        self.editor_error = ""
        self.archive_open = False
        self.archive_target = EMPTY_PRODUCT
        self.delete_open = False
        self.delete_target = EMPTY_PRODUCT
        self._watch_generation += 1

    def _deny(self):
        self._clear_view()
        account = db.account(self.session_token)
        if account is None:
            self.session_token = ""
            return rx.redirect("/")
        return rx.redirect(ROLE_HOME[account["role"]])

    def _allowed(self, role: str) -> bool:
        account = db.account(self.session_token)
        return self.access == role and account is not None and account["role"] == role

    def _fetch_snapshot(self, access: str, token: str):
        if access == "admin":
            return db.admin_snapshot(token)
        return db.shop_snapshot(token)

    def _apply_snapshot(self, snapshot) -> None:
        saved_set: set[int] = set()
        if self.access == "admin":
            products, orders = snapshot
            order_list = [order_view(row) for row in orders]
            if order_list != self.orders:
                self.orders = order_list
        else:
            products, cart, my_orders, wishlist_ids = snapshot
            saved_set = set(wishlist_ids)
            if wishlist_ids != self.wishlist_ids:
                self.wishlist_ids = wishlist_ids
            lines = [cart_line(row) for row in cart]
            total = sum(row["price"] * row["quantity"] for row in cart)
            if lines != self.cart:
                self.cart = lines
            if total != self.cart_total:
                self.cart_total = total
            shopper_orders = [order_view(row) for row in my_orders]
            if shopper_orders != self.my_orders:
                self.my_orders = shopper_orders
        product_list = [product_view(row) for row in products]
        quantities = {line["id"]: line["quantity"] for line in self.cart}
        for product in product_list:
            product["in_cart"] = quantities.get(product["id"], 0)
            product["wishlisted"] = product["id"] in saved_set
        if self.shop_category and not any(item["category"] == self.shop_category for item in product_list):
            self.shop_category = ""
        if (
            self.admin_category != "All categories"
            and not any(item["category"] == self.admin_category for item in product_list)
        ):
            self.admin_category = "All categories"
        if product_list != self.products:
            self.products = product_list

    def _refresh(self) -> None:
        snapshot = self._fetch_snapshot(self.access, self.session_token)
        self._apply_snapshot(snapshot)

    def _enter(self, role: str):
        self._clear_view()
        account = db.account(self.session_token)
        if account is None or account["role"] != role:
            return self._deny()
        self.access = role
        self.display_name = account["name"]
        try:
            self._refresh()
        except db.StoreError:
            return self._deny()
        return StoreState.watch(self._watch_generation)

    @rx.event
    def open_login(self):
        self._clear_view()
        self.auth_mode = "login"
        self.auth_error = ""
        account = db.account(self.session_token)
        if account is not None:
            return rx.redirect(ROLE_HOME[account["role"]])
        if self.session_token:
            self.session_token = ""
            self.auth_error = "Your session expired. Sign in again."

    @rx.event
    def set_auth_mode(self, mode: str):
        if mode in ("login", "register"):
            self.auth_mode = mode
            self.auth_error = ""
            self.show_login_password = False
            self.show_reg_password = False
            self.show_reg_confirm = False
            self.reg_password = ""
            self.reg_confirm = ""

    @rx.event
    def toggle_login_password(self):
        self.show_login_password = not self.show_login_password

    @rx.event
    def toggle_reg_password(self):
        self.show_reg_password = not self.show_reg_password

    @rx.event
    def toggle_reg_confirm(self):
        self.show_reg_confirm = not self.show_reg_confirm

    @rx.event
    def set_reg_password(self, value: str):
        self.reg_password = value

    @rx.event
    def set_reg_confirm(self, value: str):
        self.reg_confirm = value

    @rx.event
    def set_order_note(self, value: str):
        self.order_note = value

    @rx.event
    async def sign_in(self, form: dict[str, str]):
        username = form.get("username", "").strip().lower()
        password = form.get("password", "")
        result = await asyncio.to_thread(db.login, username, password, self.session_token)
        if result is None:
            self.auth_error = "Check your username and password."
            return
        self.session_token, role = result
        self.auth_error = ""
        return rx.redirect(ROLE_HOME[role])

    @rx.event
    async def sign_up(self, form: dict[str, str]):
        name = form.get("name", "").strip()
        username = form.get("username", "").strip().lower()
        password = form.get("password") or self.reg_password
        confirm = form.get("confirm_password") or self.reg_confirm
        if not name or len(name) > 60:
            self.auth_error = "Enter your display name (up to 60 characters)."
            return
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,29}", username):
            self.auth_error = "Username must be 3–30 characters using letters, numbers, dots, underscores, or hyphens."
            return
        if len(password) < 8 or len(password) > 128:
            self.auth_error = "Password must be at least 8 characters long."
            return
        if password != confirm:
            self.auth_error = "Passwords do not match."
            return
        try:
            token, role = await asyncio.to_thread(db.register, username, name, password, self.session_token)
        except db.StoreError as error:
            self.auth_error = str(error)
            return
        self.session_token = token
        self.auth_error = ""
        return rx.redirect(ROLE_HOME[role])

    @rx.event
    def sign_out(self):
        db.logout(self.session_token)
        self.session_token = ""
        self._clear_view()
        return rx.redirect("/")

    @rx.event
    def open_admin(self):
        return self._enter("admin")

    @rx.event
    def open_shop(self):
        return self._enter("user")

    @rx.event(background=True)
    async def watch(self, generation: int):
        from .shelfside import app

        # Limit remote polling while keeping the offline demo responsive.
        while True:
            await asyncio.sleep(5 if db.DATABASE_URL else 1)
            async with self:
                if (
                    generation != self._watch_generation
                    or not self.access
                    or self.router.session.client_token not in app.event_namespace.token_to_sid
                ):
                    return
                access = self.access
                token = self.session_token
            try:
                snapshot = await asyncio.to_thread(self._fetch_snapshot, access, token)
            except db.StoreError:
                async with self:
                    if generation != self._watch_generation:
                        return
                    redirect = self._deny()
                yield redirect
                return
            except Exception:
                continue
            async with self:
                if generation != self._watch_generation or self.access != access:
                    return
                self._apply_snapshot(snapshot)

    @rx.event
    def search(self, value: str):
        self.query = value

    @rx.event
    def filter_stock(self, value: str):
        if value in ("All items", "Active", "Low stock", "Out of stock", "Archived"):
            self.stock_filter = value

    @rx.event
    def filter_admin_category(self, value: str):
        if value in self.admin_categories:
            self.admin_category = value

    @rx.event
    def jump_low_stock(self):
        self.tab = "inventory"
        self.stock_filter = "Low stock"
        self.admin_category = "All categories"

    @rx.event
    def filter_category(self, value: str):
        if value == "all":
            self.shop_category = ""
        elif value.startswith("category:"):
            category = value.removeprefix("category:")
            if any(item["category"] == category for item in self.products):
                self.shop_category = category

    @rx.event
    def sort_shop(self, value: str):
        if value in SHOP_SORTS:
            self.shop_sort = value

    @rx.event
    def toggle_in_stock_only(self):
        self.in_stock_only = not self.in_stock_only

    @rx.event
    def open_quick_view(self, product_id: int):
        self.quick_view_id = product_id

    @rx.event
    def toggle_quick_view(self, is_open: bool):
        if not is_open:
            self.quick_view_id = 0

    @rx.event
    def show_tab(self, value: str):
        if value in ("inventory", "orders"):
            self.tab = value

    @rx.event
    def show_shop_tab(self, value: str):
        if value in ("catalog", "saved", "orders"):
            self.shop_tab = value

    @rx.event
    def search_orders(self, value: str):
        self.order_query = value

    @rx.event
    def filter_order_status(self, value: str):
        if value in ("All statuses", *ORDER_STATUSES):
            self.order_status_filter = value

    @rx.event
    def set_order_status(self, order_id: int, status: str):
        if not self._allowed("admin"):
            return self._deny()
        try:
            db.update_order_status(self.session_token, order_id, status)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        return rx.toast.success(f"Order #{order_id:04d} marked {status}.", position="bottom-left")

    @rx.event
    def quick_restock(self, product_id: int, delta: int):
        if not self._allowed("admin"):
            return self._deny()
        try:
            new_stock = db.quick_adjust_stock(self.session_token, product_id, delta)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        return rx.toast.success(
            f"Stock updated to {new_stock}.",
            id="restock-toast",
            position="bottom-left",
            duration=1800,
        )

    @rx.event
    def set_editor_image_url(self, value: str):
        self.editor_image_url = value

    @rx.event
    def open_editor(self, product_id: int):
        if not self._allowed("admin"):
            return self._deny()
        self._refresh()
        self.editor = next((item for item in self.products if item["id"] == product_id), EMPTY_PRODUCT)
        if product_id and not self.editor["id"]:
            return rx.toast.error("This product is no longer available.", position="bottom-left")
        self.editor_image_url = self.editor["image_url"]
        self.editor_error = ""
        self.editor_open = True

    @rx.event
    def toggle_editor(self, is_open: bool):
        if not is_open:
            self.editor_open = False

    @rx.event
    def save(self, form: dict[str, str]):
        if not self._allowed("admin"):
            return self._deny()
        if not self.editor_open:
            return
        name = form.get("name", "").strip()
        category = form.get("category", "").strip()
        description = form.get("description", "").strip()
        price = form.get("price", "").strip()
        stock = form.get("stock", "").strip()
        image_url = form.get("image_url", self.editor_image_url).strip()
        if not name or len(name) > 80 or len(description) > 240:
            self.editor_error = "Enter an item name and check the field lengths."
            return
        if category not in self.editor_categories:
            self.editor_error = "Choose a category from the list."
            return
        if image_url and (len(image_url) > 500 or not re.match(r"^(https?://|/products/)[^\s]+$", image_url)):
            self.editor_error = "Image URL must start with http://, https://, or /products/ (or leave blank)."
            return
        if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", price) or Decimal(price) <= 0:
            self.editor_error = "Enter a price above zero with up to two decimal places."
            return
        if not re.fullmatch(r"[0-9]{1,6}", stock):
            self.editor_error = "Enter a whole stock quantity from 0 to 999,999."
            return
        try:
            db.save_product(
                self.session_token, self.editor["id"], self.editor["version"],
                name, category, description, int(Decimal(price) * 100), int(stock), image_url,
            )
        except db.StoreError as error:
            self.editor_error = str(error)
            return
        added = not self.editor["id"]
        self.editor_open = False
        self._refresh()
        return rx.toast.success("Product added." if added else "Product updated.", position="bottom-left")

    @rx.event
    def ask_archive(self, product_id: int):
        if not self._allowed("admin"):
            return self._deny()
        self._refresh()
        product = next((item for item in self.products if item["id"] == product_id), None)
        if product is not None:
            self.archive_target = product
            self.archive_open = True

    @rx.event
    def toggle_archive(self, is_open: bool):
        if not is_open:
            self.archive_open = False

    @rx.event
    def confirm_archive(self):
        if not self._allowed("admin"):
            return self._deny()
        if not self.archive_open:
            return
        target = self.archive_target
        archive = not target["archived"]
        self.archive_open = False
        try:
            db.set_archived(self.session_token, target["id"], target["version"], archive)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        return rx.toast.success("Product archived." if archive else "Product restored.", position="bottom-left")

    @rx.event
    def ask_delete(self, product_id: int):
        if not self._allowed("admin"):
            return self._deny()
        self._refresh()
        product = next((item for item in self.products if item["id"] == product_id), None)
        if product is None:
            return
        if product["has_orders"]:
            return rx.toast.error("Items with order history can't be deleted. Archive it instead.", position="bottom-left")
        self.delete_target = product
        self.delete_open = True

    @rx.event
    def toggle_delete(self, is_open: bool):
        if not is_open:
            self.delete_open = False

    @rx.event
    def confirm_delete(self):
        if not self._allowed("admin"):
            return self._deny()
        if not self.delete_open:
            return
        target = self.delete_target
        self.delete_open = False
        try:
            db.delete_product(self.session_token, target["id"], target["version"])
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        return rx.toast.success("Product deleted.", position="bottom-left")

    @rx.event
    def toggle_wishlist(self, product_id: int):
        if not self._allowed("user"):
            return self._deny()
        try:
            saved = db.toggle_wishlist(self.session_token, product_id)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        return rx.toast.success(
            "Saved to wishlist." if saved else "Removed from saved.",
            id="wishlist-toast",
            position="bottom-left",
            duration=1800,
        )

    @rx.event
    def move_saved_to_cart(self):
        if not self._allowed("user"):
            return self._deny()
        self.confirmation = ""
        try:
            added = db.move_wishlist_to_cart(self.session_token)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        if not added:
            return rx.toast.info("No additional saved items could be added right now.", position="bottom-left")
        self.shop_tab = "catalog"
        return rx.toast.success(
            f"Added {added} saved item{'s' if added != 1 else ''} to cart.",
            id="cart-toast",
            position="bottom-left",
            duration=2200,
        )

    @rx.event
    def reorder_order(self, order_id: int):
        if not self._allowed("user"):
            return self._deny()
        self.confirmation = ""
        try:
            added = db.reorder(self.session_token, order_id)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        if not added:
            return rx.toast.info("Those items are currently out of stock or maxed in your cart.", position="bottom-left")
        self.shop_tab = "catalog"
        return rx.toast.success(
            f"Added items from order #{order_id:04d} to your cart.",
            id="cart-toast",
            position="bottom-left",
            duration=2400,
        )

    @rx.event
    def change_cart(self, product_id: int, change: int):
        if not self._allowed("user"):
            return self._deny()
        if change not in (-1, 0, 1):
            return
        self.confirmation = ""
        try:
            db.adjust_cart(self.session_token, product_id, change)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        if change == 1:
            return rx.toast.success("Added to cart.", id="cart-toast", position="bottom-left", duration=1800)

    @rx.event
    def clear_cart(self):
        if not self._allowed("user"):
            return self._deny()
        try:
            db.clear_cart(self.session_token)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self._refresh()
        return rx.toast.success("Cart cleared.", id="cart-toast", position="bottom-left", duration=1800)

    @rx.event
    def place_order(self, displayed_total: int):
        if not self._allowed("user"):
            return self._deny()
        try:
            number, total = db.checkout(self.session_token, displayed_total, self.order_note)
        except db.StoreError as error:
            self._refresh()
            return rx.toast.error(str(error), position="bottom-left")
        self.order_note = ""
        self._refresh()
        self.confirmation = f"Order #{number:04d} placed for {money(total)}."
        return rx.toast.success(f"Order #{number:04d} placed.", position="bottom-left")
