{
    "name": "Supermarché La Maison",
    "summary": "Boutique en ligne professionnelle pour produits alimentaires et essentiels",
    "description": """
Expérience de vente en ligne complète pour un supermarché local :
catalogue, rayons, recherche, fiches produits, panier et promotions.
""",
    "author": "Supermarché La Maison",
    "website": "https://www.supermarche-lamaison.example",
    "category": "Website/eCommerce",
    "version": "19.0.1.0",
    "license": "LGPL-3",
    "depends": [
        "base",
        "website",
        "website_sale",
        "spreadsheet_dashboard_website_sale",
        "point_of_sale",
        "purchase",
        "account",
        "product_expiry",
    ],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "data/queue_data.xml",
        "views/views.xml",
        "views/queue_views.xml",
        "views/queue_templates.xml",
        "views/templates.xml",
        "demo/demo.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "supermarche/static/src/css/supermarche.css",
        ],
        "web.assets_frontend_lazy": [
            "supermarche/static/src/js/supermarche_cart.js",
            "supermarche/static/src/js/supermarche_queue_display.js",
        ],
        "point_of_sale._assets_pos": [
            "supermarche/static/src/js/supermarche_pos_queue.js",
            "supermarche/static/src/xml/supermarche_pos_queue.xml",
        ],
    },
    "application": True,
    "installable": True,
}
