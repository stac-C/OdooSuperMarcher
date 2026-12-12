from odoo import fields, models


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
