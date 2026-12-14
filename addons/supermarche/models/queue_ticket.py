from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class SupermarcheQueueTicket(models.Model):
    _name = "supermarche.queue.ticket"
    _description = "Ticket de file d'attente du supermarché"
    _inherit = ["mail.thread"]
    _order = "create_date, id"

    name = fields.Char(
        string="Numéro",
        required=True,
        copy=False,
        readonly=True,
        default="Nouveau",
        tracking=True,
    )
    state = fields.Selection(
        [
            ("waiting", "En attente"),
            ("called", "Appelé"),
            ("served", "Servi"),
            ("absent", "Absent"),
        ],
        string="Statut",
        default="waiting",
        required=True,
        tracking=True,
    )
    session_digest = fields.Char(required=True, copy=False, index=True)
    called_at = fields.Datetime(readonly=True, copy=False)
    served_at = fields.Datetime(readonly=True, copy=False)
    called_by = fields.Many2one("res.users", readonly=True, copy=False)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    pos_order_id = fields.Many2one("pos.order", string="Commande de caisse", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        for vals in vals_list:
            vals["name"] = sequence.next_by_code("supermarche.queue.ticket")
            vals["state"] = "waiting"
        return super().create(vals_list)

    @api.model
    def issue_for_session(self, session_digest):
        self.env.cr.execute(
            "SELECT pg_advisory_xact_lock(hashtext(%s))",
            [session_digest],
        )
        ticket = self.search(
            [
                ("session_digest", "=", session_digest),
                ("state", "in", ["waiting", "called"]),
            ],
            order="id desc",
            limit=1,
        )
        if ticket:
            return ticket
        return self.create({"session_digest": session_digest})

    @api.model
    def call_next(self):
        self._check_queue_operator()
        if self.search_count([
            ("state", "=", "called"),
            ("called_by", "=", self.env.user.id),
            ("company_id", "=", self.env.company.id),
        ]):
            raise UserError(
                _("Terminez le ticket déjà appelé avant d'appeler le client suivant.")
            )
        self.env.cr.execute(
            f"""
                SELECT id
                  FROM {self._table}
                 WHERE state = %s AND company_id = %s
                 ORDER BY create_date, id
                 LIMIT 1
                 FOR UPDATE SKIP LOCKED
            """,
            ["waiting", self.env.company.id],
        )
        row = self.env.cr.fetchone()
        if not row:
            return False

        ticket = self.sudo().browse(row[0])
        ticket.write({
            "state": "called",
            "called_at": fields.Datetime.now(),
            "called_by": self.env.user.id,
        })
        return {"id": ticket.id, "name": ticket.name}

    def action_mark_served(self):
        self._check_queue_operator()
        for ticket in self:
            if ticket.state != "called":
                raise UserError(_("Seul un ticket appelé peut être marqué comme servi."))
            ticket.sudo().write({"state": "served", "served_at": fields.Datetime.now()})
        return True

    def action_mark_absent(self):
        self._check_queue_operator()
        for ticket in self:
            if ticket.state != "called":
                raise UserError(_("Seul un ticket appelé peut être marqué comme absent."))
            ticket.sudo().write({"state": "absent"})
        return True

    def _mark_served_from_pos_order(self, order):
        self.ensure_one()
        if self.state != "called":
            raise UserError(_("Le ticket de caisse n'est plus en cours d'appel."))
        if self.pos_order_id and self.pos_order_id != order:
            raise UserError(_("Ce ticket est déjà associé à une autre commande."))
        self.write({
            "pos_order_id": order.id,
            "state": "served",
            "served_at": fields.Datetime.now(),
        })

    @api.model
    def public_display_state(self):
        waiting_count = self.search_count([
            ("state", "=", "waiting"),
            ("company_id", "=", self.env.company.id),
        ])
        called_tickets = self.search(
            [
                ("state", "=", "called"),
                ("company_id", "=", self.env.company.id),
            ],
            order="called_at desc, id desc",
            limit=5,
        )
        return {
            "waiting_count": waiting_count,
            "called": [
                {"number": ticket.name, "called_at": fields.Datetime.to_string(ticket.called_at)}
                for ticket in called_tickets
            ],
        }

    def _check_queue_operator(self):
        user = self.env.user
        if user.has_group("base.group_system"):
            return
        if (
            user.has_group("supermarche.group_supermarche_cashier")
            or user.has_group("point_of_sale.group_pos_manager")
        ):
            return
        raise AccessError(_("Vous n'avez pas les droits pour gérer la file d'attente."))


class SupermarchePosOrder(models.Model):
    _inherit = "pos.order"

    supermarche_queue_ticket_id = fields.Many2one(
        "supermarche.queue.ticket",
        string="Ticket de file",
        copy=False,
        readonly=True,
    )

    @api.model
    def _load_pos_data_fields(self, config):
        return [
            *super()._load_pos_data_fields(config),
            "supermarche_queue_ticket_id",
        ]

    _supermarche_queue_ticket_unique_order = models.Constraint(
        "UNIQUE(supermarche_queue_ticket_id)",
        "Un ticket de file ne peut être associé qu'à une seule commande.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        tickets_by_order = []
        for vals in vals_list:
            ticket_id = vals.get("supermarche_queue_ticket_id")
            ticket = self.env["supermarche.queue.ticket"].browse(ticket_id).exists()
            if ticket_id and (
                not ticket
                or ticket.state != "called"
                or ticket.pos_order_id
            ):
                raise UserError(_("Le ticket de file n'est plus disponible pour cette commande."))
            tickets_by_order.append(ticket)

        orders = super().create(vals_list)
        for order, ticket in zip(orders, tickets_by_order):
            if ticket:
                ticket.sudo().write({"pos_order_id": order.id})
                if order.state in ("paid", "done", "invoiced"):
                    ticket.sudo()._mark_served_from_pos_order(order)
        return orders

    def write(self, vals):
        if "supermarche_queue_ticket_id" in vals:
            ticket_id = vals["supermarche_queue_ticket_id"] or False
            if any(
                order.supermarche_queue_ticket_id.id != ticket_id
                for order in self
            ):
                raise UserError(_("Le ticket de file associé à une commande ne peut pas être modifié."))
        result = super().write(vals)
        if vals.get("state") in ("paid", "done", "invoiced"):
            for order in self.filtered("supermarche_queue_ticket_id"):
                ticket = order.supermarche_queue_ticket_id
                if ticket.state == "called":
                    ticket.sudo()._mark_served_from_pos_order(order)
        return result
