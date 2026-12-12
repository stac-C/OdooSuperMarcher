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
    "depends": ["base", "website", "website_sale"],
    "data": [
        "security/ir.model.access.csv",
        "views/views.xml",
        "views/templates.xml",
    ],
    "demo": [
        "demo/demo.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "supermarche/static/src/css/supermarche.css",
        ],
    },
    "application": True,
    "installable": True,
}
