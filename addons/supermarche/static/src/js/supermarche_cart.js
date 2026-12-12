/** @odoo-module **/

import { rpc } from "@web/core/network/rpc";
import { redirect } from "@web/core/utils/urls";
import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

export class SupermarcheAddToCart extends Interaction {
    static selector = ".sm-page";

    dynamicContent = {
        ".sm-add-to-cart": {
            "t-on-click.prevent": this.locked(this.addToCart),
        },
    };

    async addToCart(ev) {
        const button = ev.currentTarget;
        const productId = Number(button.dataset.productId);
        const quantityInput = button.closest(".sm-detail-cart")?.querySelector(".sm-cart-quantity");
        const quantity = quantityInput ? Number(quantityInput.value) : 1;
        const feedback = button
            .closest(".sm-product-body, .sm-detail-cart")
            ?.querySelector(".sm-cart-feedback");

        if (!Number.isSafeInteger(productId) || productId <= 0 ||
            !Number.isSafeInteger(quantity) || quantity <= 0) {
            if (feedback) {
                feedback.textContent = "Veuillez saisir une quantité entière supérieure à zéro.";
            }
            return;
        }

        button.disabled = true;
        if (feedback) {
            feedback.textContent = "";
        }

        try {
            await this.waitFor(rpc("/shop/cart/add", {
                product_template_id: Number(button.dataset.productTemplateId || productId),
                product_id: productId,
                quantity,
            }));
            redirect("/shop/cart");
        } catch (error) {
            console.error("Échec de l'ajout du produit au panier.", error);
            if (feedback) {
                feedback.textContent = "L'ajout au panier a échoué. Veuillez réessayer.";
            }
            button.disabled = false;
        }
    }
}

registry
    .category("public.interactions")
    .add("supermarche.add_to_cart", SupermarcheAddToCart);
