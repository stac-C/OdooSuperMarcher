from datetime import datetime, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class SupermarcheStockLot(models.Model):
    _inherit = "stock.lot"

    @api.depends(
        "product_id.use_expiration_date",
        "product_id.product_tmpl_id.expiration_time",
    )
    def _compute_expiration_date(self):
        for lot in self:
            duration = lot.product_id.product_tmpl_id.expiration_time
            if not lot.product_id.use_expiration_date:
                lot.expiration_date = False
            elif not lot.expiration_date:
                lot.expiration_date = (
                    datetime.now() + timedelta(days=duration)
                    if duration > 0
                    else False
                )

    @api.constrains("product_id", "expiration_date")
    def _check_expiration_date_for_supermarche_products(self):
        for lot in self:
            if lot.product_id.use_expiration_date and not lot.expiration_date:
                raise ValidationError(
                    _(
                        "Une date de péremption est obligatoire pour le lot %(lot)s "
                        "du produit %(product)s. Saisissez-la à la réception ou "
                        "renseignez d'abord la durée de conservation du produit.",
                        lot=lot.name or _("Nouveau"),
                        product=lot.product_id.display_name,
                    )
                )


class SupermarcheStockAlerts(models.Model):
    _inherit = "product.product"

    @api.model
    def cron_notify_supermarche_stock_alerts(self):
        self.env["stock.lot"]._alert_date_exceeded()
        self._notify_replenishment_alerts()

    @api.model
    def _notify_replenishment_alerts(self):
        orderpoints = self.env["stock.warehouse.orderpoint"].search([
            ("active", "=", True),
            ("product_min_qty", ">", 0),
        ])
        activity_type = self.env.ref("mail.mail_activity_data_todo")
        model_id = self.env["ir.model"]._get_id("stock.warehouse.orderpoint")

        for orderpoint in orderpoints:
            available = orderpoint.product_id.with_context(
                location=orderpoint.location_id.id
            ).qty_available
            if available > orderpoint.product_min_qty:
                continue

            recipients = self._get_stock_alert_recipients(orderpoint)
            for recipient in recipients:
                existing = self.env["mail.activity"].search_count([
                    ("res_model_id", "=", model_id),
                    ("res_id", "=", orderpoint.id),
                    ("user_id", "=", recipient.id),
                    ("summary", "=", _("Seuil de réapprovisionnement atteint")),
                ])
                if existing:
                    continue
                self.env["mail.activity"].create({
                    "activity_type_id": activity_type.id,
                    "res_model_id": model_id,
                    "res_id": orderpoint.id,
                    "user_id": recipient.id,
                    "summary": _("Seuil de réapprovisionnement atteint"),
                    "note": _(
                        "Le stock de %(product)s est de %(available)s, "
                        "au niveau ou sous le seuil minimum de %(minimum)s. "
                        "Vérifiez la règle et le fournisseur avant de confirmer un achat.",
                        product=orderpoint.product_id.display_name,
                        available=available,
                        minimum=orderpoint.product_min_qty,
                    ),
                    "date_deadline": fields.Date.today(),
                })

    @api.model
    def _get_stock_alert_recipients(self, orderpoint):
        group = self.env.ref("supermarche.group_supermarche_stock_manager")
        recipients = group.users.filtered(lambda user: user.active and not user.share)
        responsible = orderpoint.product_id.product_tmpl_id.responsible_id
        if responsible and responsible.active and not responsible.share:
            recipients |= responsible
        if not recipients:
            administrator = self.env.ref("base.user_admin")
            if administrator.active:
                recipients = administrator
        return recipients
