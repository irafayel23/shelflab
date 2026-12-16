import reflex as rx

from . import database
from .state import CartLine, ORDER_STATUSES, Order, Product, SHOP_SORTS, StoreState as State


BRAND_NAME = "ShelfLab"
BRAND_ASSET = "/shelflab-mark.png"


def icon(name: str, size: int = 18) -> rx.Component:
    return rx.icon(name, size=size, stroke_width=1.8)


def brand_mark(size: int = 40) -> rx.Component:
    return rx.image(src=BRAND_ASSET, alt="", width=f"{size}px", height=f"{size}px", class_name="brand-mark")


def brand() -> rx.Component:
    return rx.hstack(
        brand_mark(),
        rx.text(BRAND_NAME, class_name="brand-word"),
        align="center",
        spacing="3",
    )


def notice(message: rx.Var[str]) -> rx.Component:
    return rx.cond(
        message != "",
        rx.hstack(
            icon("circle-alert"),
            rx.text(message),
            class_name="notice notice-error",
            align="center",
            role="alert",
        ),
    )


def labeled(label: str, field_id: str, control: rx.Component) -> rx.Component:
    return rx.box(rx.el.label(label, html_for=field_id), control, class_name="field")


def photo_class(item: rx.Var[Product]) -> rx.Var[str]:
    category = item["category"].lower()
    name = item["name"].lower()
    return rx.match(
        category,
        ("paper", rx.cond(name == "weekly desk pad", "photo-planner", "photo-notebook")),
        ("writing", rx.cond(name == "pastel highlighters", "photo-highlighters", "photo-pen")),
        ("organization", rx.cond(name == "index tabs", "photo-tabs", "photo-folder")),
        "",
    ).to(str)


def login() -> rx.Component:
    return rx.el.main(
        rx.box(
            brand(),
            rx.box(
                rx.heading("Stationery,", rx.el.br(), rx.el.em("sorted."), as_="h1"),
                rx.text("Shop desk essentials or manage your inventory."),
                class_name="login-cover-copy",
            ),
            rx.box(
                rx.box(class_name="cover-print photo-notebook"),
                rx.box(class_name="cover-print photo-highlighters"),
                rx.box(class_name="cover-print photo-tabs"),
                class_name="cover-art",
                aria_hidden="true",
            ),
            class_name="login-cover",
        ),
        rx.box(
            rx.box(
                rx.hstack(
                    rx.button(
                        "Sign in",
                        type="button",
                        on_click=State.set_auth_mode("login"),
                        aria_pressed=State.auth_mode == "login",
                        class_name=rx.cond(State.auth_mode == "login", "tab selected auth-tab", "tab auth-tab"),
                    ),
                    rx.button(
                        "Create account",
                        type="button",
                        on_click=State.set_auth_mode("register"),
                        aria_pressed=State.auth_mode == "register",
                        class_name=rx.cond(State.auth_mode == "register", "tab selected auth-tab", "tab auth-tab"),
                    ),
                    class_name="tabs auth-switch",
                    spacing="1",
                ),
                rx.cond(
                    State.auth_mode == "login",
                    rx.box(
                        rx.heading("Welcome back", as_="h2", class_name="login-title"),
                        rx.text("Sign in to ShelfLab with your shopper or admin account.", class_name="muted login-intro"),
                        rx.form(
                            labeled(
                                "Username", "username",
                                rx.input(id="username", name="username", placeholder="Enter your username",
                                         auto_complete="username", required=True, max_length=50),
                            ),
                            labeled(
                                "Password", "password",
                                rx.input(id="password", name="password", type="password",
                                         placeholder="Enter your password", auto_complete="current-password",
                                         required=True, max_length=128),
                            ),
                            notice(State.auth_error),
                            rx.button("Sign in", icon("arrow-right", 17), type="submit", class_name="button-primary sign-in"),
                            on_submit=State.sign_in,
                            class_name="login-form",
                        ),
                        rx.hstack(
                            rx.text("New to ShelfLab?", class_name="muted small"),
                            rx.button(
                                "Create a shopper account",
                                type="button",
                                on_click=State.set_auth_mode("register"),
                                class_name="text-link-button",
                            ),
                            align="center",
                            spacing="2",
                            class_name="auth-footer",
                        ),
                    ),
                    rx.box(
                        rx.heading("Create account", as_="h2", class_name="login-title"),
                        rx.text("Join as a shopper to browse stationery, save a cart, and track orders.", class_name="muted login-intro"),
                        rx.form(
                            labeled(
                                "Display name", "reg-name",
                                rx.input(id="reg-name", name="name", placeholder="e.g. Mia Santos",
                                         auto_complete="name", required=True, max_length=60),
                            ),
                            labeled(
                                "Username", "reg-username",
                                rx.input(id="reg-username", name="username", placeholder="e.g. mia_desk",
                                         auto_complete="username", required=True, max_length=30),
                            ),
                            rx.box(
                                labeled(
                                    "Password", "reg-password",
                                    rx.input(id="reg-password", name="password", type="password",
                                             placeholder="Min. 8 characters", auto_complete="new-password",
                                             required=True, max_length=128),
                                ),
                                labeled(
                                    "Confirm password", "reg-confirm",
                                    rx.input(id="reg-confirm", name="confirm_password", type="password",
                                             placeholder="Repeat password", auto_complete="new-password",
                                             required=True, max_length=128),
                                ),
                                class_name="editor-columns",
                            ),
                            notice(State.auth_error),
                            rx.button("Create shopper account", icon("arrow-right", 17), type="submit", class_name="button-primary sign-in"),
                            on_submit=State.sign_up,
                            class_name="login-form",
                        ),
                        rx.hstack(
                            rx.text("Already have an account?", class_name="muted small"),
                            rx.button(
                                "Sign in instead",
                                type="button",
                                on_click=State.set_auth_mode("login"),
                                class_name="text-link-button",
                            ),
                            align="center",
                            spacing="2",
                            class_name="auth-footer",
                        ),
                    ),
                ),
                class_name="login-panel",
            ),
            class_name="login-side",
        ),
        class_name="login-layout",
    )


def signed_header(role: str) -> rx.Component:
    return rx.el.header(
        rx.hstack(
            rx.hstack(brand(), rx.text(role, class_name="role-label"), align="center", spacing="4"),
            rx.hstack(
                rx.text(State.display_name, class_name="header-user"),
                rx.button(icon("log-out", 16), "Log out", on_click=State.sign_out, class_name="button-outline"),
                align="center", spacing="3",
            ),
            justify="between", align="center",
            class_name="shell header-inner",
        ),
        class_name="site-header",
    )


def stock_badge(product: rx.Var[Product]) -> rx.Component:
    return rx.el.span(
        rx.el.span(class_name="badge-dot"),
        product["status"],
        class_name="stock-badge tone-" + product["tone"],
    )


def order_status_badge(order: rx.Var[Order]) -> rx.Component:
    return rx.el.span(
        rx.el.span(class_name="badge-dot"),
        order["status"],
        class_name="stock-badge tone-" + order["status_tone"],
    )


def category_icon(category: rx.Var[str], size: int = 23) -> rx.Component:
    return rx.match(
        category.lower(),
        ("paper", icon("notebook-pen", size)),
        ("writing", icon("pen-line", size)),
        ("organization", icon("folder", size)),
        icon("package", size),
    )


def table_thumbnail(item: rx.Var[Product]) -> rx.Component:
    photo = photo_class(item)
    return rx.cond(
        item["image_url"] != "",
        rx.box(
            rx.image(src=item["image_url"], alt=item["name"], class_name="thumb-img"),
            class_name="table-product-thumb",
        ),
        rx.cond(
            photo != "",
            rx.box(class_name="table-product-thumb table-thumb-sprite " + photo),
            rx.box(category_icon(item["category"]), class_name="table-product-icon"),
        ),
    )


def heading(title: str, subtitle: str, action: rx.Component) -> rx.Component:
    return rx.hstack(
        rx.box(
            rx.heading(title, as_="h1", class_name="page-title"),
            rx.text(subtitle, class_name="muted page-subtitle"),
        ),
        action,
        justify="between", align="center", class_name="page-heading",
    )


def stat(label: str, value: rx.Var, symbol: str, tone: str, featured: bool = False) -> rx.Component:
    return rx.hstack(
        rx.box(icon(symbol, 22), class_name=f"stat-icon stat-{tone}"),
        rx.box(rx.text(label, class_name="stat-label"), rx.text(value, class_name="stat-value")),
        align="center", spacing="4",
        class_name="stat stat-featured" if featured else "stat",
    )


def search_box(placeholder: str, value: rx.Var[str] | None = None, on_change=None) -> rx.Component:
    return rx.input(
        rx.input.slot(icon("search", 17)),
        value=State.query if value is None else value,
        placeholder=placeholder,
        aria_label=placeholder,
        max_length=100,
        on_change=State.search if on_change is None else on_change,
        class_name="search-field",
    )


def empty(symbol: str, title: str, body: str, action: rx.Component | None = None) -> rx.Component:
    children: list[rx.Component] = [
        rx.box(icon(symbol, 23), class_name="empty-icon"),
        rx.text(title, class_name="empty-title"),
        rx.text(body, class_name="muted"),
    ]
    if action is not None:
        children.append(rx.box(action, margin_top="10px"))
    return rx.vstack(*children, align="center", spacing="2", class_name="empty")


def inventory_row(item: rx.Var[Product]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.hstack(
                table_thumbnail(item),
                rx.box(rx.text(item["name"], class_name="item-name"),
                       rx.text(item["description"], class_name="item-description")),
                spacing="3", align="center",
            ),
        ),
        rx.table.cell(rx.el.span(item["category"], class_name="category-pill")),
        rx.table.cell(item["price"], class_name="money-cell"),
        rx.table.cell(item["stock"], class_name="num-cell"),
        rx.table.cell(stock_badge(item)),
        rx.table.cell(
            rx.hstack(
                rx.button(icon("pencil", 15), "Edit", on_click=State.open_editor(item["id"]),
                          class_name="button-subtle", size="1"),
                rx.button(
                    rx.cond(item["archived"], icon("archive-restore", 15), icon("archive", 15)),
                    rx.cond(item["archived"], "Restore", "Archive"),
                    on_click=State.ask_archive(item["id"]), class_name="button-subtle", size="1",
                ),
                rx.icon_button(
                    icon("trash-2", 14),
                    on_click=State.ask_delete(item["id"]),
                    disabled=item["has_orders"],
                    title=rx.cond(
                        item["has_orders"],
                        "Products in past orders can only be archived",
                        "Delete product",
                    ),
                    aria_label="Delete " + item["name"],
                    class_name="button-subtle button-danger",
                    size="1",
                ),
                spacing="2", justify="end",
            ),
        ),
    )


def inventory() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.box(rx.heading("Products", as_="h2", class_name="section-title"),
                   rx.text(State.visible_products.length(), " shown", class_name="muted small")),
            rx.hstack(
                search_box("Search inventory"),
                rx.select.root(
                    rx.select.trigger(aria_label="Filter category", class_name="filter-field"),
                    rx.select.content(
                        rx.foreach(State.admin_categories, lambda cat: rx.select.item(cat, value=cat)),
                    ),
                    value=State.admin_category,
                    on_change=State.filter_admin_category,
                ),
                rx.select.root(
                    rx.select.trigger(aria_label="Filter inventory", class_name="filter-field"),
                    rx.select.content(
                        rx.select.item("All items", value="All items"),
                        rx.select.item("Active", value="Active"),
                        rx.select.item("Low stock", value="Low stock"),
                        rx.select.item("Out of stock", value="Out of stock"),
                        rx.select.item("Archived", value="Archived"),
                    ),
                    value=State.stock_filter,
                    on_change=State.filter_stock,
                ),
                class_name="inventory-filters",
            ),
            justify="between", align="center", class_name="panel-heading inventory-heading",
        ),
        rx.cond(
            State.visible_products.length() > 0,
            rx.table.root(
                rx.table.header(rx.table.row(
                    rx.table.column_header_cell("Item"),
                    rx.table.column_header_cell("Category"),
                    rx.table.column_header_cell("Price"),
                    rx.table.column_header_cell("Stock"),
                    rx.table.column_header_cell("Status"),
                    rx.table.column_header_cell("Actions", text_align="right"),
                )),
                rx.table.body(rx.foreach(State.visible_products, inventory_row)),
                class_name="data-table",
            ),
            empty("search", "No products found", "Try a different search or filter."),
        ),
        class_name="panel",
    )


def order_row(order: rx.Var[Order]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.text(order["number"], class_name="item-name"),
            rx.text(order["placed_at"], class_name="item-description"),
        ),
        rx.table.cell(order["customer"]),
        rx.table.cell(rx.text(order["items"], class_name="order-items")),
        rx.table.cell(order["units"], class_name="num-cell"),
        rx.table.cell(order["total"], class_name="money-cell"),
        rx.table.cell(
            rx.select.root(
                rx.select.trigger(
                    aria_label="Order status for " + order["number"],
                    class_name="status-select tone-" + order["status_tone"],
                ),
                rx.select.content(
                    *[rx.select.item(st, value=st) for st in ORDER_STATUSES],
                ),
                value=order["status"],
                on_change=lambda val: State.set_order_status(order["id"], val),
                size="1",
            ),
        ),
    )


def order_log() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.box(
                rx.heading("Order history", as_="h2", class_name="section-title"),
                rx.text(
                    State.visible_orders.length(), " shown · ",
                    State.visible_orders_revenue_text, " · Philippine time",
                    class_name="muted small",
                ),
            ),
            rx.hstack(
                search_box("Search orders", value=State.order_query, on_change=State.search_orders),
                rx.select.root(
                    rx.select.trigger(aria_label="Filter order status", class_name="filter-field"),
                    rx.select.content(
                        rx.select.item("All statuses", value="All statuses"),
                        *[rx.select.item(st, value=st) for st in ORDER_STATUSES],
                    ),
                    value=State.order_status_filter,
                    on_change=State.filter_order_status,
                ),
                class_name="inventory-filters",
            ),
            justify="between", align="center", class_name="panel-heading inventory-heading",
        ),
        rx.cond(
            State.visible_orders.length() > 0,
            rx.table.root(
                rx.table.header(rx.table.row(
                    rx.table.column_header_cell("Order"),
                    rx.table.column_header_cell("Customer"),
                    rx.table.column_header_cell("Items"),
                    rx.table.column_header_cell("Units"),
                    rx.table.column_header_cell("Total"),
                    rx.table.column_header_cell("Fulfillment"),
                )),
                rx.table.body(rx.foreach(State.visible_orders, order_row)),
                class_name="data-table",
            ),
            empty(
                "receipt-text",
                rx.cond(State.orders.length() > 0, "No matching orders", "No orders yet"),
                rx.cond(
                    State.orders.length() > 0,
                    "Try clearing your search or status filter.",
                    "Completed customer orders will appear here.",
                ),
            ),
        ),
        class_name="panel",
    )


def editor_dialog() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(rx.cond(State.editor["id"] == 0, "Add product", "Edit product")),
            rx.dialog.description("Enter the details shown in the storefront.", class_name="muted dialog-intro"),
            rx.form(
                labeled("Item name", "product-name",
                        rx.input(id="product-name", name="name", default_value=State.editor["name"],
                                 required=True, max_length=80)),
                rx.box(
                    labeled("Category", "product-category",
                            rx.select.root(
                                rx.select.trigger(
                                    id="product-category", width="100%", aria_describedby="category-photo-hint",
                                ),
                                rx.select.content(
                                    rx.foreach(State.editor_categories, lambda category: rx.select.item(category, value=category)),
                                ),
                                name="category",
                                default_value=rx.cond(State.editor["category"] != "", State.editor["category"], "Uncategorized"),
                            )),
                    rx.text(
                        "Choose a category for an automatic picture, or paste a custom image URL below.",
                        id="category-photo-hint", class_name="muted small", margin_top="5px",
                    ),
                ),
                rx.box(
                    labeled(
                        "Image URL (optional)", "product-image-url",
                        rx.input(
                            id="product-image-url",
                            name="image_url",
                            value=State.editor_image_url,
                            on_change=State.set_editor_image_url,
                            placeholder="https://example.com/photo.jpg",
                            max_length=500,
                        ),
                    ),
                    rx.cond(
                        State.editor_preview_valid,
                        rx.hstack(
                            rx.image(src=State.editor_image_url, alt="Product preview", class_name="editor-preview-img"),
                            rx.box(
                                rx.text("Custom photo preview", class_name="small", font_weight="600"),
                                rx.text("Overrides the default category picture in the catalog.", class_name="muted small"),
                            ),
                            align="center",
                            spacing="3",
                            class_name="editor-preview",
                        ),
                    ),
                ),
                labeled("Description", "product-description",
                        rx.text_area(id="product-description", name="description",
                                     default_value=State.editor["description"], max_length=240, rows="3")),
                rx.box(
                    labeled("Price (₱)", "product-price",
                            rx.input(id="product-price", name="price", default_value=State.editor["price_input"],
                                     placeholder="0.00", input_mode="decimal", required=True, max_length=10)),
                    labeled("Stock quantity", "product-stock",
                            rx.input(id="product-stock", name="stock", default_value=State.editor["stock_input"],
                                     placeholder="0", input_mode="numeric", required=True, max_length=6)),
                    class_name="editor-columns",
                ),
                notice(State.editor_error),
                rx.hstack(
                    rx.dialog.close(rx.button("Cancel", type="button", class_name="button-outline")),
                    rx.button("Save product", type="submit", class_name="button-primary"),
                    justify="end", class_name="dialog-actions",
                ),
                on_submit=State.save, class_name="editor-form",
            ),
            max_width="500px", class_name="dialog",
        ),
        open=State.editor_open,
        on_open_change=State.toggle_editor,
    )


def archive_dialog() -> rx.Component:
    return rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title(rx.cond(State.archive_target["archived"], "Restore product?", "Archive product?")),
            rx.alert_dialog.description(
                State.archive_target["name"],
                rx.cond(State.archive_target["archived"],
                        " will be visible in the shop again.", " will be hidden from the shop."),
                class_name="muted dialog-intro",
            ),
            rx.hstack(
                rx.alert_dialog.cancel(rx.button("Cancel", class_name="button-outline")),
                rx.button(rx.cond(State.archive_target["archived"], "Restore", "Archive"),
                          on_click=State.confirm_archive, class_name="button-primary"),
                justify="end", class_name="dialog-actions",
            ),
            max_width="390px", class_name="dialog",
        ),
        open=State.archive_open,
        on_open_change=State.toggle_archive,
    )


def delete_dialog() -> rx.Component:
    return rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Delete product permanently?"),
            rx.alert_dialog.description(
                State.delete_target["name"],
                " will be removed from the catalog and any active carts. This cannot be undone.",
                class_name="muted dialog-intro",
            ),
            rx.hstack(
                rx.alert_dialog.cancel(rx.button("Cancel", class_name="button-outline")),
                rx.button("Delete product", on_click=State.confirm_delete, class_name="button-danger-solid"),
                justify="end", class_name="dialog-actions",
            ),
            max_width="410px", class_name="dialog",
        ),
        open=State.delete_open,
        on_open_change=State.toggle_delete,
    )


def waiting() -> rx.Component:
    return rx.center(rx.spinner(), rx.text("Checking your session"), spacing="3", class_name="waiting")


def admin() -> rx.Component:
    return rx.cond(
        State.access == "admin",
        rx.box(
            signed_header("Admin"),
            rx.el.main(
                heading(
                    "Store overview",
                    "Manage inventory, pricing, stock alerts, and fulfillment.",
                    rx.button(icon("plus", 19), "Add product", on_click=State.open_editor(0),
                              size="3", class_name="button-primary"),
                ),
                rx.box(
                    stat("Total revenue", State.total_revenue_text, "banknote", "forest", featured=True),
                    stat("Active products", State.active_count, "boxes", "green"),
                    stat("Low or out of stock", State.low_count, "triangle-alert", "amber"),
                    stat("Total orders", State.orders.length(), "receipt-text", "blue"),
                    class_name="stats",
                ),
                rx.hstack(
                    rx.hstack(
                        rx.button(icon("layout-list", 16), "Inventory",
                                  class_name=rx.cond(State.tab == "inventory", "tab selected", "tab"),
                                  aria_pressed=State.tab == "inventory", on_click=State.show_tab("inventory")),
                        rx.button(icon("receipt-text", 16), "Orders",
                                  rx.cond(State.orders.length() > 0, rx.el.span(State.orders.length(), class_name="tab-pill")),
                                  class_name=rx.cond(State.tab == "orders", "tab selected", "tab"),
                                  aria_pressed=State.tab == "orders", on_click=State.show_tab("orders")),
                        class_name="tabs", spacing="1",
                    ),
                    rx.hstack(rx.el.span(class_name="live-dot"), rx.text("Live updates"), class_name="live-label",
                              align="center", spacing="2"),
                    justify="between", align="center", class_name="dashboard-nav",
                ),
                rx.cond(State.tab == "inventory", inventory(), order_log()),
                editor_dialog(),
                archive_dialog(),
                delete_dialog(),
                class_name="shell main",
            ),
        ),
        waiting(),
    )


def product_card(item: rx.Var[Product]) -> rx.Component:
    photo = photo_class(item)
    return rx.el.article(
        rx.box(
            rx.cond(
                item["image_url"] != "",
                rx.image(src=item["image_url"], alt=item["name"], class_name="product-custom-img"),
                rx.cond(
                    photo == "",
                    rx.box(category_icon(item["category"], 34), class_name="product-blank-icon"),
                ),
            ),
            rx.cond(
                item["stock"] <= 5,
                stock_badge(item),
            ),
            rx.cond(item["in_cart"] > 0, rx.el.span(item["in_cart"], " in cart", class_name="in-cart")),
            class_name=rx.cond(
                item["image_url"] != "",
                "product-top product-custom-wrap",
                rx.cond(photo != "", "product-top product-photo " + photo, "product-top product-blank"),
            ),
        ),
        rx.box(
            rx.box(
                rx.text(item["category"], class_name="product-category"),
                rx.heading(item["name"], as_="h3", class_name="product-title"),
                rx.text(item["description"], class_name="muted product-description"),
                class_name="product-copy",
            ),
            rx.hstack(
                rx.box(rx.text(item["price"], class_name="product-price"),
                       rx.text(item["stock"], " available", class_name="muted small")),
                rx.cond(
                    item["in_cart"] > 0,
                    rx.hstack(
                        rx.icon_button(
                            icon("minus", 14),
                            on_click=State.change_cart(item["id"], -1),
                            aria_label="Decrease " + item["name"],
                            class_name="button-subtle stepper-btn",
                        ),
                        rx.text(item["in_cart"], class_name="stepper-qty"),
                        rx.icon_button(
                            icon("plus", 14),
                            on_click=State.change_cart(item["id"], 1),
                            disabled=item["stock"] <= item["in_cart"],
                            aria_label="Increase " + item["name"],
                            class_name="button-primary stepper-btn",
                        ),
                        align="center",
                        spacing="1",
                        class_name="card-stepper",
                    ),
                    rx.button(
                        icon("plus", 16),
                        rx.cond(item["stock"] == 0, "Sold out", "Add"),
                        on_click=State.change_cart(item["id"], 1),
                        disabled=item["stock"] <= item["in_cart"],
                        class_name="button-primary",
                        aria_label="Add " + item["name"] + " to cart",
                    ),
                ),
                justify="between", align="end", class_name="product-bottom",
            ),
            class_name="product-details",
        ),
        class_name="product-card",
    )


def cart_item(line: rx.Var[CartLine]) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.text(line["name"], class_name="item-name"),
            rx.text(line["subtotal"], class_name="money-cell"),
            justify="between", align="start",
        ),
        rx.hstack(
            rx.hstack(
                rx.icon_button(icon("minus", 14), on_click=State.change_cart(line["id"], -1),
                               aria_label="Decrease quantity for " + line["name"], class_name="button-subtle"),
                rx.text(line["quantity"], class_name="cart-quantity"),
                rx.icon_button(icon("plus", 14), on_click=State.change_cart(line["id"], 1),
                               disabled=~line["can_add"], aria_label="Increase quantity for " + line["name"],
                               class_name="button-subtle"),
                align="center", spacing="1",
            ),
            rx.button("Remove", on_click=State.change_cart(line["id"], 0),
                      aria_label="Remove " + line["name"], class_name="button-subtle", size="1"),
            justify="between", align="center", class_name="cart-line-actions",
        ),
        rx.cond(line["issue"] != "", rx.text(line["issue"], class_name="cart-issue")),
        class_name="cart-line",
    )


def cart_panel() -> rx.Component:
    return rx.el.aside(
        rx.hstack(
            rx.hstack(brand_mark(30), rx.heading("Your cart", as_="h2", class_name="section-title"),
                      align="center", spacing="3"),
            rx.hstack(
                rx.cond(
                    State.cart_count > 0,
                    rx.button("Clear", on_click=State.clear_cart, class_name="text-link-button small"),
                ),
                rx.el.span(State.cart_count, class_name="cart-count"),
                align="center", spacing="2",
            ),
            justify="between", align="center", class_name="panel-heading cart-heading",
        ),
        rx.cond(
            State.cart_count > 0,
            rx.box(
                rx.foreach(State.cart, cart_item),
                rx.hstack(rx.text("Total"), rx.text(State.cart_total_text, class_name="total-value"),
                          justify="between", align="center", class_name="cart-total"),
                rx.button(
                    "Check out", icon("arrow-right", 17),
                    on_click=State.place_order(State.cart_total), disabled=State.cart_has_issue,
                    class_name="button-primary checkout",
                ),
                class_name="cart-content",
            ),
            rx.cond(
                State.confirmation != "",
                rx.box(
                    rx.vstack(
                        rx.hstack(
                            brand_mark(30), rx.text(State.confirmation),
                            align="center", class_name="notice notice-success", role="status", width="100%",
                        ),
                        rx.button(
                            icon("receipt-text", 15), "View my orders",
                            on_click=State.show_shop_tab("orders"),
                            class_name="button-outline",
                            width="100%",
                        ),
                        spacing="3",
                    ),
                    class_name="receipt",
                ),
                empty("shopping-basket", "Your cart is empty", "Add something from the shop to get started."),
            ),
        ),
        id="cart", class_name="panel cart-panel",
    )


def shopper_order_card(order: rx.Var[Order]) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.box(
                rx.hstack(
                    rx.text("Order ", order["number"], class_name="order-card-num"),
                    order_status_badge(order),
                    align="center", spacing="3", wrap="wrap",
                ),
                rx.text(order["placed_at"], " · Philippine time", class_name="muted small"),
            ),
            rx.box(
                rx.text(order["total"], class_name="order-card-total"),
                rx.text(order["units"], rx.cond(order["units"] == 1, " item", " items"), class_name="muted small", text_align="right"),
                class_name="order-card-price",
            ),
            justify="between", align="start", class_name="order-card-head",
        ),
        rx.text(order["items"], class_name="order-card-items"),
        class_name="order-card",
    )


def shopper_orders_view() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.box(
                rx.heading("Your orders", as_="h2", class_name="section-title"),
                rx.text("Track recent stationery checkouts and fulfillment status.", class_name="muted small"),
            ),
            rx.hstack(rx.el.span(class_name="live-dot"), rx.text("Live status"), class_name="live-label",
                      align="center", spacing="2"),
            justify="between", align="center", class_name="panel-heading",
        ),
        rx.cond(
            State.my_orders.length() > 0,
            rx.box(
                rx.foreach(State.my_orders, shopper_order_card),
                class_name="order-card-list",
            ),
            empty(
                "receipt-text",
                "No orders yet",
                "Once you check out from the catalog, your receipts and status updates will appear here.",
                rx.button(icon("shopping-bag", 16), "Browse catalog",
                          on_click=State.show_shop_tab("catalog"), class_name="button-primary"),
            ),
        ),
        class_name="panel",
    )


def mobile_cart_bar() -> rx.Component:
    return rx.cond(
        (State.shop_tab == "catalog") & (State.cart_count > 0),
        rx.el.a(
            rx.hstack(
                rx.hstack(
                    icon("shopping-basket", 18),
                    rx.text(State.cart_count, " in cart", font_weight="650"),
                    align="center", spacing="2",
                ),
                rx.hstack(
                    rx.text(State.cart_total_text, font_weight="700"),
                    icon("arrow-down", 16),
                    align="center", spacing="2",
                ),
                justify="between", align="center", width="100%",
            ),
            href="#cart",
            class_name="mobile-cart-bar",
        ),
    )


def shop() -> rx.Component:
    return rx.cond(
        State.access == "user",
        rx.box(
            signed_header("Shop"),
            rx.el.main(
                heading(
                    "Shop stationery",
                    "Notebooks, writing tools and desk organizers.",
                    rx.cond(
                        State.shop_tab == "catalog",
                        rx.el.a(icon("shopping-basket", 17), "Cart (", State.cart_count, ")", href="#cart",
                                class_name="cart-link"),
                        rx.button(icon("arrow-left", 16), "Back to catalog",
                                  on_click=State.show_shop_tab("catalog"), class_name="button-outline"),
                    ),
                ),
                rx.hstack(
                    rx.hstack(
                        rx.button(
                            icon("store", 16), "Catalog",
                            class_name=rx.cond(State.shop_tab == "catalog", "tab selected", "tab"),
                            aria_pressed=State.shop_tab == "catalog",
                            on_click=State.show_shop_tab("catalog"),
                        ),
                        rx.button(
                            icon("receipt-text", 16), "My orders",
                            rx.cond(State.my_orders.length() > 0, rx.el.span(State.my_orders.length(), class_name="tab-pill")),
                            class_name=rx.cond(State.shop_tab == "orders", "tab selected", "tab"),
                            aria_pressed=State.shop_tab == "orders",
                            on_click=State.show_shop_tab("orders"),
                        ),
                        class_name="tabs", spacing="1",
                    ),
                    rx.cond(
                        State.shop_tab == "catalog",
                        rx.hstack(rx.el.span(class_name="live-dot"), rx.text("Live stock"), class_name="live-label",
                                  align="center", spacing="2"),
                    ),
                    justify="between", align="center", class_name="dashboard-nav",
                ),
                rx.cond(
                    State.shop_tab == "catalog",
                    rx.box(
                        rx.el.section(
                            rx.hstack(
                                rx.hstack(
                                    rx.button("All", on_click=State.filter_category("all"),
                                              aria_pressed=State.shop_category == "", class_name="category-chip"),
                                    rx.foreach(State.shop_categories, lambda category: rx.button(
                                        category, aria_pressed=State.shop_category == category,
                                        on_click=State.filter_category("category:" + category), class_name="category-chip",
                                    )),
                                    class_name="shop-filters", wrap="wrap", spacing="1",
                                ),
                                rx.hstack(
                                    rx.select.root(
                                        rx.select.trigger(aria_label="Sort products", class_name="sort-field"),
                                        rx.select.content(
                                            *[rx.select.item(opt, value=opt) for opt in SHOP_SORTS],
                                        ),
                                        value=State.shop_sort,
                                        on_change=State.sort_shop,
                                    ),
                                    search_box("Search products"),
                                    class_name="shop-controls",
                                ),
                                justify="between", align="center", class_name="shop-toolbar",
                            ),
                            rx.cond(
                                State.visible_products.length() > 0,
                                rx.box(rx.foreach(State.visible_products, product_card), class_name="product-grid"),
                                rx.box(empty("search", "No products found", "Try another search or category."), class_name="panel"),
                            ),
                        ),
                        cart_panel(),
                        class_name="shop-layout",
                    ),
                    shopper_orders_view(),
                ),
                mobile_cart_bar(),
                class_name="shell main",
            ),
            class_name="shop-page",
        ),
        waiting(),
    )


app = rx.App(
    stylesheets=["/shelfside.css"],
    head_components=[rx.el.link(rel="icon", type="image/png", href=BRAND_ASSET)],
)
app.register_lifespan_task(database.initialize)
app.add_page(login, route="/", title=f"Sign in | {BRAND_NAME}", on_load=State.open_login)
app.add_page(admin, route="/admin", title=f"Inventory | {BRAND_NAME}", on_load=State.open_admin)
app.add_page(shop, route="/shop", title=f"Shop | {BRAND_NAME}", on_load=State.open_shop)
