# Dictionnaire des variables — Projet 6 : segmentation des clients

*Fichier généré par `notebooks/03_feature_engineering.ipynb`. Population : 5 832 clients. Date de référence : 2011-12-10.*

## 1. Variables client (table `data/processed/features_clients.parquet`)

| Variable | Formule | Type | Unité | Questions métier | Justification métier | Transformation | Statut |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Customer ID | identifiant du client (pseudonymisé) | texte | — | — | clé d'agrégation (1 ligne = 1 client) | — | clé |
| Recency | date de référence − date du dernier achat net | entier | jours | Q2, Q3 | activité récente : sépare les clients actifs de ceux qui partent et déclenche la réactivation | aucune (asymétrie 0,89 < 1) | retenue |
| Frequency | nombre de factures de vente distinctes (hors ventes intégralement annulées) | entier | factures | Q1, Q3, Q4 | habitude d'achat : distingue occasionnels et réguliers | log1p (asymétrie 11,97) | retenue |
| Monetary | Σ montants des ventes nettes + Σ annulations résiduelles (négatives) | réel | £ | Q1, Q5 | valeur économique nette du client : clients à protéger en priorité | log1p (asymétrie 26,77) | retenue |
| PanierMoyen | Monetary / Frequency | réel | £ par facture | Q4, Q5 | intensité de chaque commande : panier faible = potentiel de montée en gamme ; très élevé = grossiste | log1p (asymétrie 16,59) | retenue (redondance à trois variables avec Monetary et Frequency, traitée par la PCA) |
| NbProduits | nombre de StockCode distincts achetés | entier | références | Q4 | largeur de gamme : potentiel de ventes croisées | log1p (asymétrie 6,18) | retenue |
| QuantiteTotale | Σ quantités vendues nettes − quantités retournées (≥ 0) | entier | unités | Q5 | volume physique (signature B2B) | — | écartée : redondante avec Monetary (ρ de Spearman = 0,95 ≥ 0,9) |
| Anciennete | date de référence − date du premier achat | entier | jours | Q3 | cycle de vie : nouveaux clients contre clients installés | aucune (asymétrie -0,61 ; log1p la porterait à -2,02) | retenue |
| DelaiMoyenAchats | (dernier − premier jour d'achat) / (nb de jours d'achat − 1) ; si un seul jour d'achat : Ancienneté (borne inférieure) | réel | jours | Q7, Q2 | rythme d'achat : fixe le moment de la relance ; une Recency très supérieure au délai signale un risque | log1p (asymétrie 1,39) ; imputé pour 1 661 clients | retenue |
| TauxAnnulation | min(1 ; montant annulé total / montant acheté brut) | réel | ratio ∈ [0 ; 1] | Q5 | qualité de la relation : retours, litiges, commandes annulées | winsorisation au p99 (0,294) ; 58 clients plafonnés | retenue |
| NbPays | nombre de pays distincts des achats | entier | pays | Q5 | géographie | — | écartée : quasi constante (12 clients sur 5 832 ont plus d'un pays) |
| PaysPrincipal | pays concentrant le plus de CA du client | texte | — | Q5 | adapter le canal, la langue et les frais de port | — | illustrative (profilage des segments, hors clustering) |
| HorsRU | 1 si le pays principal n'est pas le Royaume-Uni | binaire | 0/1 | Q5 | un client export est souvent un grossiste | — | illustrative : une variable binaire standardisée dominerait les distances et scinderait les clients par pays plutôt que par comportement |

Questions métier (cas métier, étape 1) : Q1 qui fait le CA ? · Q2 qui part ? · Q3 qui arrive ? · Q4 qui peut acheter plus ? · Q5 qui est atypique ? · Q6 combien de segments ? · Q7 quel rythme d'achat ?

**Variables du modèle (espace de clustering, 8 dimensions, standardisées)** : `Recency`, `log_Frequency`, `log_Monetary`, `log_PanierMoyen`, `log_NbProduits`, `Anciennete`, `log_DelaiMoyenAchats`, `TauxAnnulation_w`.

## 2. Table de transactions propres (`data/processed/transactions_propres.parquet`)

| Colonne | Type | Description |
| --- | --- | --- |
| Invoice | texte | numéro de facture ; préfixe C = annulation |
| StockCode | texte | code produit (codes de service retirés à l'étape 3) |
| Description | texte | libellé du produit |
| Quantity | entier | quantité (négative pour une annulation) |
| InvoiceDate | horodatage | date et heure de la facture |
| Price | réel (£) | prix unitaire (> 0) |
| Customer ID | texte | identifiant client (non manquant) |
| Country | texte | pays du client |
| Montant | réel (£) | Quantity × Price, arrondi au centime |
| TypeLigne | texte | vente / annulation |
| Apparie | booléen | ligne d'un couple vente / annulation qui se compense exactement |
