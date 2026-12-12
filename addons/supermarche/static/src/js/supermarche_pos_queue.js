/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";

patch(PosOrder.prototype, {
    setup(vals) {
        super.setup(...arguments);
        this.supermarche_queue_ticket_id = vals.supermarche_queue_ticket_id || false;
    },

    serializeForORM(opts) {
        const data = super.serializeForORM(...arguments);
        if (this.supermarche_queue_ticket_id) {
            data.supermarche_queue_ticket_id = this.supermarche_queue_ticket_id;
        }
        return data;
    },
});

patch(ControlButtons.prototype, {
    setup() {
        super.setup(...arguments);
        this.orm = useService("orm");
    },

    async callNextSupermarcheTicket() {
        const order = this.pos.getOrder();
        if (!order) {
            this.notification.add("Aucune commande de caisse n'est ouverte.", {
                type: "warning",
            });
            return;
        }
        if (order.supermarche_queue_ticket_id) {
            this.notification.add(
                "Terminez la commande en cours avant d'appeler un autre ticket.",
                { type: "warning" }
            );
            return;
        }

        try {
            const ticket = await this.orm.call(
                "supermarche.queue.ticket",
                "call_next",
                []
            );
            if (!ticket) {
                this.notification.add("Aucun client n'attend actuellement.", {
                    type: "info",
                });
                return;
            }
            order.supermarche_queue_ticket_id = ticket.id;
            this.notification.add(`Ticket ${ticket.name} appelé.`, {
                type: "success",
            });
        } catch (error) {
            console.error("Impossible d'appeler le prochain ticket.", error);
            this.notification.add(
                "L'appel du ticket a échoué. Vérifiez vos droits ou réessayez.",
                { type: "danger" }
            );
        }
    },
});
