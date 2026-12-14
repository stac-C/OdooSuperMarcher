# Architecture de la plateforme — Supermarché La Maison

## 1. Périmètre et état

Cette architecture décrit la plateforme Odoo 19 de gestion d'un supermarché, en
distinguant les composants présents dans le dépôt des éléments de déploiement
mentionnés dans le README.

- **Environnement local présent** : Odoo 19, PostgreSQL 16 et l'addon
  `supermarche`, lancés avec Docker Compose.
- **Base cible locale** : `supermarche_prod`, sélectionnée par `dbfilter`.
- **Déploiement Render** : le README le décrit comme un déploiement de
  démonstration, mais aucun `render.yaml` n'est présent dans le dépôt.
- **Import CSV** : le README mentionne trois CSV, mais aucun dossier `data/`
  contenant ces fichiers n'est présent. Ne pas considérer cet import comme
  configuré dans l'état actuel du dépôt.
- **Comptes et exemples** : le README décrit des comptes métier et des données
  d'exemple. Les données de démonstration ne représentent ni le stock initial,
  ni des opérations commerciales réelles.

## 2. Vue d'ensemble technique

```mermaid
flowchart TB
    subgraph Clients["Utilisateurs et interfaces"]
        Admin["Rostand<br/>Administration"]
        POSUser["Claudy<br/>Point de Vente"]
        Sales["Jessica<br/>Ventes"]
        Accounting["Princesse<br/>Comptabilité"]
        Inventory["Yagami<br/>Inventaire"]
        Browser["Navigateur web"]
        Kiosk["Kiosque file d'attente"]
    end

    subgraph Compose["Docker Compose local"]
        subgraph Odoo["Service Odoo 19"]
            Core["Odoo : base, ventes,<br/>achats, stock, comptabilité,<br/>PdV et site web"]
            Custom["Addon supermarche<br/>site, catalogue, lots,<br/>alertes et file d'attente"]
            Filestore[("Filestore Odoo<br/>volume odoo-web-data")]
        end
        DB[("PostgreSQL 16<br/>base supermarche_prod<br/>volume odoo-db-data")]
    end

    Browser -->|"HTTP :8069"| Core
    Kiosk -->|"HTTP file-attente"| Custom
    Admin --> Browser
    POSUser --> Browser
    Sales --> Browser
    Accounting --> Browser
    Inventory --> Browser
    Core --> Custom
    Core <--> DB
    Core <--> Filestore
    Custom -->|"commandes et tickets"| DB
    Custom -->|"tâche planifiée quotidienne"| DB
```

### Composants

| Composant | Responsabilité |
|---|---|
| Navigateur Odoo | Interface d'administration, achats, ventes, inventaire, comptabilité et PdV. |
| Site web / eCommerce Odoo | Catalogue et parcours boutique définis par les modules Odoo et les vues de l'addon. |
| Addon `supermarche` | Identité société/site, pages boutique, catégories, produits d'exemple, règles de lots/péremption, alertes de stock et file d'attente liée au PdV. |
| PostgreSQL 16 | Persistance des données métier Odoo et de la configuration de la base. |
| Filestore Odoo | Fichiers et pièces jointes conservés dans le volume `odoo-web-data`. |
| Docker Compose | Réseau local entre Odoo et PostgreSQL, exposition locale du port 8069 et volumes nommés. |

## 3. Modules fonctionnels

Les modules nécessaires au parcours du README sont :

- **Achats** : demandes de prix, commandes et factures fournisseurs.
- **Inventaire / Stock** : réceptions, livraisons, niveaux de stock et mouvements.
- **Point de Vente** : sessions de caisse, commandes, paiements et tickets.
- **Ventes** : devis, commandes clients, livraisons et factures.
- **Comptabilité / Facturation** : validation des factures et enregistrement des
  paiements.
- **Localisation camerounaise** : configuration de la société en CM/XAF. Les
  taxes et moyens de paiement doivent être vérifiés avant toute écriture
  comptable ou opération de caisse.
- **Addon `supermarche`** : expérience web du supermarché, gestion des lots et
  péremptions, notifications de seuil de réapprovisionnement, ainsi que file
  d'attente à l'accueil et son raccordement au PdV.

Le tableau de bord `spreadsheet_dashboard_website_sale` n'est pas nécessaire au
parcours décrit par le README et n'est pas une dépendance de l'addon.

## 4. Flux métier

```mermaid
flowchart LR
    Supplier["Fournisseur réel"] --> Purchase["Demande de prix<br/>puis commande confirmée"]
    Purchase --> Receipt["Réception physique<br/>quantités reçues"]
    Receipt --> Lot["Lot et échéance<br/>si suivi requis"]
    Lot --> Stock["Stock disponible"]
    Purchase --> VendorBill["Facture fournisseur<br/>contrôle puis comptabilisation"]
    VendorBill --> Payment["Paiement selon<br/>les pièces réelles"]

    Stock --> POS["Vente en caisse"]
    POS --> POSPayment["Paiement reçu<br/>et ticket validé"]
    POS --> StockUpdate["Décrément du stock"]
    Stock --> Quote["Devis client réel"]
    Quote --> Delivery["Commande confirmée<br/>et livraison expédiée"]
    Delivery --> CustomerInvoice["Facture client"]

    Stock --> Alert["Alerte seuil / péremption"]
    Alert --> Buyer["Gestionnaire de stock"]
```

Les transitions qui modifient les stocks, encaissent un paiement ou comptabilisent
une facture doivent correspondre à une opération réelle. Pour des essais, utiliser
une copie de base ou des brouillons clairement identifiés et non comptabilisés.

## 5. Rôles d'accès

| Compte indiqué dans le README | Rôle attendu | Périmètre fonctionnel |
|---|---|---|
| Rostand | Administrateur | Paramétrage et administration de la plateforme. |
| Claudy | Point de Vente | Sessions de caisse et file d'attente associée. |
| Jessica | Ventes | Devis et commandes clients. |
| Princesse | Comptabilité | Factures et paiements selon les droits accordés. |
| Yagami | Inventaire | Stocks, lots et réceptions selon les droits accordés. |

Le README précise qu'aucun mot de passe n'a été défini et qu'aucune invitation
n'a été envoyée. La configuration SMTP est donc une étape préalable aux
invitations. Les permissions effectives doivent être vérifiées avec chaque
compte, et ne sont pas validées par un essai effectué uniquement avec
l'administrateur.

## 6. Déploiements et données

### Local

- Démarrage : `docker compose up -d`.
- URL de connexion documentée : `http://localhost:8069/web/login?db=supermarche_prod`.
- PostgreSQL et le filestore utilisent des volumes Docker nommés : les données
  locales persistent au redémarrage normal des conteneurs.
- La configuration Odoo limite la sélection de base à `supermarche_prod`.
- Les identifiants PostgreSQL et le mot de passe maître Odoo présents dans la
  configuration sont des valeurs de développement à remplacer avant toute
  exposition du service.

### Render — cible de démonstration décrite

Le README décrit une instance Odoo et un service PostgreSQL distincts, dans la
région de Francfort et sur une offre gratuite. Il décrit également un mot de
passe administrateur fourni par `ODOO_ADMIN_PASSWORD`.

Cette topologie est une cible documentaire, pas une configuration déployable
présente dans le dépôt : `render.yaml`, les trois CSV et la branche
`render-test-seeded` ne sont pas disponibles ici. De plus, le README avertit que
la base gratuite peut être temporaire et que le filestore n'a pas de disque
persistant configuré. Ce déploiement doit donc rester une démonstration, sans
données commerciales réelles.

## 7. Limites et prérequis avant usage réel

1. Créer et tester des sauvegardes de la base et du filestore.
2. Choisir un hébergement avec persistance et politique de sauvegarde vérifiées.
3. Remplacer les données d'exemple et définir le stock d'ouverture à partir d'un
   inventaire physique.
4. Valider la société, les taxes, l'entrepôt et les moyens de paiement CM/XAF.
5. Configurer SMTP, inviter les utilisateurs et vérifier leurs droits nominatifs.
6. Ne pas rejouer ou réimporter des données fictives dans une base opérationnelle.
