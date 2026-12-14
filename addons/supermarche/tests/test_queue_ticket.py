from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSupermarcheQueueTicket(TransactionCase):
    def test_pos_order_loads_queue_ticket_field(self):
        config = self.env["pos.config"].search([], limit=1)
        fields = self.env["pos.order"]._load_pos_data_fields(config)

        self.assertIn("supermarche_queue_ticket_id", fields)

    def test_ticket_is_reused_while_waiting_or_called(self):
        digest = "waiting-session-digest"
        first = self.env["supermarche.queue.ticket"].issue_for_session(digest)
        second = self.env["supermarche.queue.ticket"].issue_for_session(digest)

        self.assertEqual(first, second)
        self.assertEqual(first.state, "waiting")

        first.call_next()
        called_again = self.env["supermarche.queue.ticket"].issue_for_session(digest)
        self.assertEqual(called_again, first)
        self.assertEqual(called_again.state, "called")

    def test_fifo_call_and_single_active_call_per_cashier(self):
        ticket_model = self.env["supermarche.queue.ticket"]
        first = ticket_model.issue_for_session("fifo-session-one")
        second = ticket_model.issue_for_session("fifo-session-two")

        call = ticket_model.call_next()
        self.assertEqual(call["id"], first.id)

        with self.assertRaises(UserError):
            ticket_model.call_next()

        first.action_mark_served()
        self.assertEqual(first.state, "served")

        next_call = ticket_model.call_next()
        self.assertEqual(next_call["id"], second.id)
        second.action_mark_absent()
        self.assertEqual(second.state, "absent")
