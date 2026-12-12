from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSupermarcheStockLots(TransactionCase):
    def test_expiry_tracked_products_require_a_real_expiration_date(self):
        product = self.env.ref("supermarche.product_tomates").product_variant_id
        Lot = self.env["stock.lot"]

        with self.assertRaises(ValidationError):
            Lot.create({
                "name": "TEST-LOT-WITHOUT-EXPIRY",
                "product_id": product.id,
                "company_id": self.env.company.id,
            })

        expiration_date = fields.Datetime.now() + timedelta(days=30)
        lot = Lot.create({
            "name": "TEST-LOT-WITH-EXPIRY",
            "product_id": product.id,
            "company_id": self.env.company.id,
            "expiration_date": expiration_date,
        })
        self.assertEqual(lot.expiration_date, expiration_date)
