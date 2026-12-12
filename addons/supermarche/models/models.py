from odoo import api, fields, models


class SupermarcheBanner(models.Model):
    _name = "supermarche.banner"
    _description = "Bannière promotionnelle du supermarché"
    _order = "sequence, id"

    name = fields.Char(string="Titre", required=True)
    subtitle = fields.Char(string="Sous-titre")
    label = fields.Char(string="Texte du bouton", default="Découvrir")
    url = fields.Char(string="Lien", default="/supermarche")
    color = fields.Char(string="Couleur", default="#167d45")
    sequence = fields.Integer(string="Séquence", default=10)
    active = fields.Boolean(default=True)


class SupermarcheWebsiteMenu(models.Model):
    _inherit = "website.menu"

    @api.model
    def configure_supermarche_navigation(self):
        website = self.env.ref("website.default_website")
        menu_labels = {
            "/": {"name": "Accueil", "sequence": 10},
            "/shop": {"name": "Boutique", "url": "/supermarche", "sequence": 20},
            "/supermarche": {"name": "Boutique", "sequence": 20},
            "/contactus": {"name": "Contact", "sequence": 50},
        }
        for menu in website.menu_id.child_id:
            if menu.url in menu_labels:
                menu.write(menu_labels[menu.url])


class SupermarcheWebsite(models.Model):
    _inherit = "website"

    @api.model
    def configure_supermarche_identity(self):
        website = self.env.ref("website.default_website")
        website.write({
            "name": "Supermarché La Maison",
            "homepage_url": "/supermarche",
        })


class SupermarcheDashboard(models.Model):
    _inherit = "spreadsheet.dashboard"

    @api.model
    def configure_supermarche_dashboard(self):
        dashboard = self.env.ref(
            "spreadsheet_dashboard_website_sale.spreadsheet_dashboard_ecommerce"
        )
        dashboard.with_context(lang="en_US").write({"name": "Online Store"})
        dashboard.with_context(lang="fr_CA").write({"name": "Boutique en ligne"})


class SupermarcheCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def configure_supermarche_company(self):
        company = self.env.ref("base.main_company")
        company.write({"name": "Supermarché La Maison"})


class SupermarcheOperations(models.Model):
    _inherit = "product.template"

    @api.model
    def configure_supermarche_operations(self):
        tracked_products = self.browse()
        catalog_products = self.browse()
        product_xmlids = {
            "supermarche.product_tomates": True,
            "supermarche.product_bananes": True,
            "supermarche.product_riz": True,
            "supermarche.product_huile": True,
            "supermarche.product_jus": True,
            "supermarche.product_eau": True,
            "supermarche.product_savon": False,
            "supermarche.product_lessive": False,
        }
        for xmlid, use_expiration in product_xmlids.items():
            product = self.env.ref(xmlid, raise_if_not_found=False)
            if not product:
                continue
            catalog_products |= product
            if use_expiration:
                tracked_products |= product

        if not catalog_products:
            return

        catalog_products.write({
            "is_storable": True,
            "available_in_pos": True,
            "purchase_ok": True,
        })
        unassigned_products = catalog_products.filtered(lambda product: not product.responsible_id)
        if unassigned_products:
            administrator = self.env.ref("base.user_admin")
            unassigned_products.write({"responsible_id": administrator.id})
        tracked_products.write({
            "tracking": "lot",
            "use_expiration_date": True,
        })

        warehouse = self.env["stock.warehouse"].search(
            [("company_id", "=", self.env.company.id)],
            limit=1,
        )
        if warehouse:
            fefo = self.env.ref("product_expiry.removal_fefo")
            warehouse.lot_stock_id.write({"removal_strategy_id": fefo.id})

        point_of_sale_configs = self.env["pos.config"].search([
            ("company_id", "=", self.env.company.id),
        ])
        for index, config in enumerate(point_of_sale_configs, start=1):
            values = {}
            if config.name.strip().casefold() == "boulangerie":
                values["name"] = f"Supermarché La Maison - Caisse {index}"
            if not config.receipt_header:
                values["receipt_header"] = "Supermarché La Maison"
            if not config.receipt_footer:
                values["receipt_footer"] = "Merci de votre visite !\nÀ bientôt."
            if values:
                config.write(values)
