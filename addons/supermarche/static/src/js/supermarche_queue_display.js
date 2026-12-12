/** @odoo-module **/

import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

export class SupermarcheQueueDisplay extends Interaction {
    static selector = ".sm-queue-display";

    async start() {
        this.refresh().catch((error) => this.showError(error));
        this.refreshTimer = window.setInterval(() => {
            this.refresh().catch((error) => this.showError(error));
        }, 5000);
    }

    destroy() {
        window.clearInterval(this.refreshTimer);
    }

    async refresh() {
        const response = await fetch("/file-attente/etat", {
            credentials: "same-origin",
        });
        if (!response.ok) {
            throw new Error(`Queue status request failed: ${response.status}`);
        }
        const state = await response.json();
        this.el.querySelector("[data-queue-status]").textContent = "";
        this.el.querySelector("[data-queue-waiting]").textContent =
            String(state.waiting_count);
        const calledContainer = this.el.querySelector("[data-queue-called]");
        calledContainer.replaceChildren();

        if (!state.called.length) {
            const emptyMessage = document.createElement("p");
            emptyMessage.className = "sm-queue-empty";
            emptyMessage.textContent = "Les prochains numéros appelés s'afficheront ici.";
            calledContainer.append(emptyMessage);
            return;
        }

        for (const ticket of state.called) {
            const card = document.createElement("article");
            card.className = "sm-queue-called-card";
            const label = document.createElement("span");
            label.textContent = "À la caisse";
            const number = document.createElement("strong");
            number.textContent = ticket.number;
            card.append(label, number);
            calledContainer.append(card);
        }
    }

    showError(error) {
        console.error("Impossible d'actualiser l'affichage de la file.", error);
        this.el.querySelector("[data-queue-status]").textContent =
            "La mise à jour est momentanément indisponible.";
    }
}

export class SupermarcheQueueKiosk extends Interaction {
    static selector = ".sm-queue-kiosk";

    dynamicContent = {
        "[data-print-ticket]": {
            "t-on-click": () => window.print(),
        },
    };
}

registry
    .category("public.interactions")
    .add("supermarche.queue_display", SupermarcheQueueDisplay);
registry
    .category("public.interactions")
    .add("supermarche.queue_kiosk", SupermarcheQueueKiosk);
