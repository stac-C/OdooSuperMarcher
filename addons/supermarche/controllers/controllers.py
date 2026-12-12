import hashlib

from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request


class SupermarcheController(http.Controller):
    def _queue_session_digest(self):
        return hashlib.sha256(request.session.sid.encode("utf-8")).hexdigest()

    def _get_categories(self):
        return request.env["product.public.category"].sudo().search(
            [("parent_id", "=", False)],
            order="sequence, name",
        )

    def _get_banners(self):
        return request.env["supermarche.banner"].sudo().search(
            [("active", "=", True)],
            order="sequence, id",
        )

    @http.route(
        "/shop/cart/update",
        type="http",
        auth="public",
        methods=["GET"],
        website=True,
        sitemap=False,
    )
    def cart_update_landing(self, **kwargs):
        return request.redirect("/shop/cart")

    @http.route(
        "/file-attente",
        type="http",
        auth="public",
        methods=["GET"],
        website=True,
        sitemap=False,
    )
    def queue_kiosk(self, **kwargs):
        ticket_id = request.session.get("supermarche_queue_ticket_id")
        ticket = request.env["supermarche.queue.ticket"].sudo().browse(ticket_id).exists()
        if ticket and ticket.session_digest != self._queue_session_digest():
            ticket = request.env["supermarche.queue.ticket"]
        return request.render(
            "supermarche.queue_kiosk",
            {"ticket": ticket},
        )

    @http.route(
        "/file-attente/ticket",
        type="http",
        auth="public",
        methods=["POST"],
        website=True,
        sitemap=False,
    )
    def queue_issue_ticket(self, **kwargs):
        ticket = request.env["supermarche.queue.ticket"].sudo().issue_for_session(
            self._queue_session_digest()
        )
        request.session["supermarche_queue_ticket_id"] = ticket.id
        return request.redirect("/file-attente")

    @http.route(
        "/file-attente/affichage",
        type="http",
        auth="public",
        methods=["GET"],
        website=True,
        sitemap=False,
    )
    def queue_display(self, **kwargs):
        return request.render("supermarche.queue_display", {})

    @http.route(
        "/file-attente/etat",
        type="http",
        auth="public",
        methods=["GET"],
        website=True,
        csrf=False,
        sitemap=False,
    )
    def queue_display_state(self, **kwargs):
        state = request.env["supermarche.queue.ticket"].sudo().public_display_state()
        return request.make_json_response(state)

    @http.route("/a-propos", type="http", auth="public", website=True, sitemap=True)
    def about(self, **kwargs):
        return request.render(
            "supermarche.about",
            {"page_name": "supermarche"},
        )

    @http.route("/supermarche", type="http", auth="public", website=True)
    def home(self, search=None, category=None, **kwargs):
        domain = [("sale_ok", "=", True), ("is_published", "=", True)]

        if search:
            domain.append(("name", "ilike", search))

        selected_category = None
        if category:
            try:
                category_id = int(category)
            except (TypeError, ValueError):
                category_id = 0
            selected_category = (
                request.env["product.public.category"].sudo().browse(category_id).exists()
            )
            if selected_category:
                domain.append(("public_categ_ids", "in", selected_category.ids))

        products = (
            request.env["product.template"]
            .sudo()
            .search(domain, order="website_sequence desc, name", limit=24)
        )

        return request.render(
            "supermarche.home",
            {
                "page_name": "supermarche",
                "products": products,
                "categories": self._get_categories(),
                "banners": self._get_banners(),
                "search_term": search or "",
                "selected_category": selected_category,
            },
        )

    @http.route(
        "/supermarche/produit/<int:product_id>",
        type="http",
        auth="public",
        website=True,
        sitemap=True,
    )
    def product_detail(self, product_id, **kwargs):
        product = (
            request.env["product.template"]
            .sudo()
            .browse(product_id)
            .exists()
        )
        if not product or not product.is_published or not product.sale_ok:
            raise NotFound()

        related = (
            request.env["product.template"]
            .sudo()
            .search(
                [
                    ("id", "!=", product.id),
                    ("sale_ok", "=", True),
                    ("is_published", "=", True),
                    ("public_categ_ids", "in", product.public_categ_ids.ids),
                ],
                limit=4,
                order="website_sequence desc",
            )
        )

        return request.render(
            "supermarche.product_detail",
            {
                "page_name": "supermarche",
                "product": product,
                "related_products": related,
                "categories": self._get_categories(),
            },
        )
