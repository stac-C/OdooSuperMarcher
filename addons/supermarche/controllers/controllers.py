from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request


class SupermarcheController(http.Controller):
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
