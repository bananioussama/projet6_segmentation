# Étape 1 — Définition du cas métier

## 1. Contexte de l'entreprise

D'après la documentation du jeu de données *Online Retail II* (UCI), l'entreprise est un **distributeur britannique de vente exclusivement en ligne** (sans magasin physique). Elle vend surtout des **articles cadeaux et de décoration pour toutes occasions**. **Une part importante de ses clients sont des grossistes** (*wholesalers*) : la clientèle est donc **mixte B2B / B2C**.

Les données couvrent les transactions du 01/12/2009 au 09/12/2011, soit environ 1 million de lignes de factures. Chaque ligne correspond à un produit acheté (ou annulé) dans une facture.

**Situation de départ (hypothèse de travail)** : l'équipe marketing envoie aujourd'hui les mêmes campagnes à toute sa base de clients. Cette approche pose trois problèmes :
- les clients à forte valeur reçoivent des promotions inutiles, ce qui détruit de la marge ;
- les clients en train de partir ne sont pas identifiés à temps ;
- les grossistes et les particuliers reçoivent le même discours, alors que leurs besoins diffèrent.

Aucune catégorie de clients n'existe dans les données. Les segments doivent donc être **découverts** à partir des comportements d'achat : c'est un problème d'**apprentissage non supervisé**.

## 2. Objectif business

> **Augmenter la valeur client sur 12 mois en adaptant chaque campagne au segment visé, à budget marketing constant.**

L'objectif se décline en trois leviers, qui correspondent aux trois familles de campagnes :

| Levier | Cible | Effet attendu |
|---|---|---|
| **Fidélisation** | clients récents, fréquents, à forte valeur | préserver le CA existant et éviter des remises inutiles |
| **Réactivation** | anciens bons clients dont l'activité baisse | réduire l'attrition (*churn*) avant que la perte soit définitive |
| **Montée en gamme** (*up-sell* / *cross-sell*) | clients réguliers à panier modeste ou à gamme étroite | augmenter le panier moyen et le nombre de références achetées |

Deux cas sont traités en complément :
- l'**accueil (*onboarding*) des nouveaux clients**, pour transformer un premier achat en deuxième achat ;
- la **gestion dédiée des comptes atypiques** (grossistes à très gros volumes), qui relèvent d'un suivi commercial individuel plutôt que de campagnes de masse.

## 3. Questions auxquelles la segmentation doit répondre

| N° | Question métier | Décision qu'elle éclaire |
|---|---|---|
| Q1 | Quels clients génèrent l'essentiel du chiffre d'affaires, et quelle est leur part de la base ? | protéger ces clients (fidélisation, service prioritaire) |
| Q2 | Quels clients, autrefois actifs, n'achètent plus depuis longtemps ? | cibler la réactivation et estimer le CA à risque |
| Q3 | Quels clients sont récents mais n'ont acheté qu'une ou deux fois ? | parcours d'accueil, incitation au 2e achat |
| Q4 | Quels clients achètent souvent, mais peu ou dans une gamme étroite ? | campagnes de montée en gamme et de ventes croisées |
| Q5 | Quels clients ont un comportement atypique (volumes de grossiste, annulations fréquentes) ? | traitement commercial individuel, contrôle des retours |
| Q6 | Combien de segments sont **exploitables** par l'équipe (taille suffisante, profils distincts) ? | dimensionner le plan de campagnes |
| Q7 | Quel est le rythme d'achat habituel de chaque segment ? | fixer la fréquence de contact et le bon moment de relance |

## 4. Utilisateurs de la segmentation

| Utilisateur | Usage | Exigence vis-à-vis de la segmentation |
|---|---|---|
| **Équipe marketing / CRM** (utilisateur principal) | ciblage des emailings, choix des offres, calendrier des campagnes | **4 à 6 segments** au maximum, chacun avec un nom et un profil compréhensibles |
| **Direction commerciale** | allocation du budget, suivi du CA par segment | part du CA et part des clients par segment |
| **Chargés de comptes clés** | suivi individuel des grossistes et des comptes atypiques | liste nominative des clients atypiques (points de bruit de DBSCAN, petit cluster de K-Means) |
| **Équipe data** | mise à jour périodique de la segmentation | pipeline reproductible (Spark), modèle ré-entraînable chaque mois ou chaque trimestre |

**Contraintes opérationnelles qui en découlent :**
- **Interprétabilité** : chaque segment doit pouvoir être décrit avec les variables d'origine (jours, nombre de factures, £), et non avec des composantes abstraites.
- **Taille minimale** : un segment trop petit ne justifie pas une campagne de masse. Il est alors traité comme une liste de comptes.
- **Stabilité** : les segments ne doivent pas changer à chaque relance de l'algorithme. La stabilité sera mesurée par l'ARI entre plusieurs graines.
- **Passage à l'échelle** : la méthode doit pouvoir être ré-exécutée sur une base beaucoup plus grande. C'est la raison du choix de Spark.

## 5. KPIs de succès des campagnes

Les KPIs se mesurent **par segment** et sur un **groupe témoin** non contacté (environ 10 % de chaque segment). On attribue ainsi l'effet à la campagne, et non à la tendance naturelle.

| KPI | Définition | Segments concernés |
|---|---|---|
| **Taux de réachat à 90 jours** | clients ayant au moins une nouvelle facture dans les 90 jours / clients ciblés | nouveaux, fidèles |
| **Taux de réactivation** | clients inactifs ayant racheté / clients inactifs ciblés | à risque, perdus |
| **Taux d'attrition (*churn*)** | clients sans achat depuis plus de X jours (X fixé selon le délai d'achat habituel du segment) | tous, en priorité à risque |
| **Panier moyen** | CA / nombre de factures | montée en gamme |
| **Nombre de références distinctes par client** | largeur de gamme achetée | ventes croisées |
| **Fréquence d'achat** | nombre de factures par période | fidèles, nouveaux |
| **CA incrémental** | CA du groupe ciblé − CA du groupe témoin | tous |
| **ROI de campagne** | (marge incrémentale − coût de la campagne) / coût de la campagne | tous |
| **Taux de désinscription** | désinscriptions / emails envoyés | tous (garde-fou contre la sur-sollicitation) |

Les KPIs d'engagement (taux d'ouverture et de clic) servent d'indicateurs avancés. Ils ne sont **pas** présents dans les données transactionnelles : ils seraient fournis par l'outil d'emailing.

## 6. Du cas métier aux variables : grille de traduction

Chaque variable construite à l'Étape 4 doit répondre à au moins une question ci-dessus. Une variable sans rôle métier n'est pas retenue.

| Variable prévue | Dimension comportementale | Questions | Rôle dans la décision |
|---|---|---|---|
| **Recency** (jours depuis le dernier achat) | activité récente | Q2, Q3 | séparer les clients actifs des clients en voie d'attrition, et déclencher la réactivation |
| **Frequency** (nombre de factures distinctes) | engagement / habitude | Q1, Q3, Q4 | distinguer les acheteurs occasionnels des réguliers |
| **Monetary** (CA total, en £) | valeur économique | Q1, Q5 | identifier les clients à protéger en priorité |
| **Panier moyen** (CA / facture) | intensité de chaque achat | Q4, Q5 | repérer le potentiel de montée en gamme ; un panier très élevé signale un grossiste |
| **Nombre de produits distincts** | largeur de gamme | Q4 | potentiel de ventes croisées |
| **Quantité totale** | volume physique | Q5 | signature des achats de gros (B2B) |
| **Ancienneté** (jours depuis le 1er achat) | cycle de vie | Q3 | séparer les nouveaux clients des clients installés |
| **Délai moyen entre deux achats** | rythme d'achat | Q7, Q2 | fixer le moment de la relance ; une Recency très supérieure à ce délai indique un risque |
| **Taux d'annulation** | qualité de la relation / retours | Q5 | repérer les clients problématiques (insatisfaction, litiges) |
| **Pays principal / client hors Royaume-Uni** | géographie | Q5 | adapter le canal, la langue et les frais de port ; un client export est souvent un grossiste |

Le socle **RFM** (Recency, Frequency, Monetary) est le standard du marketing relationnel. Les autres variables l'enrichissent sur deux dimensions que le RFM ne capte pas :
- le **comportement d'achat** (panier, gamme, rythme) ;
- le **risque** (annulations, atypisme).

La redondance probable entre certaines variables (Monetary, Frequency et Quantité totale, par exemple) sera vérifiée par la matrice de corrélation et la PCA (Étapes 4 et 5).

## 7. Segments attendus (hypothèses à confronter aux résultats)

Avant toute modélisation, le marketing s'attend à retrouver des profils de ce type. **Ce ne sont que des hypothèses** : seuls les résultats du clustering (Étapes 6 à 8) diront s'ils existent réellement dans les données.

| Segment hypothétique | Signature attendue | Campagne associée |
|---|---|---|
| Champions | Recency faible, Frequency et Monetary élevées | fidélisation, programme VIP, sans remise |
| Clients fidèles | achats réguliers, valeur moyenne | montée en gamme, ventes croisées |
| Nouveaux clients | ancienneté faible, une ou deux factures | parcours d'accueil, incitation au 2e achat |
| Clients à risque | bonne valeur passée, Recency en hausse | réactivation ciblée |
| Clients perdus | Recency très élevée, faible valeur | réactivation à bas coût, ou abandon |
| Grossistes / atypiques | volumes et paniers extrêmes | suivi par un chargé de comptes |

## 8. Périmètre, hypothèses et limites

- **Unité d'analyse** : le **client identifié** (`Customer ID`). Les transactions sans identifiant (achats anonymes) sont exclues de la segmentation. Leur part sera mesurée à l'Étape 2, et cette exclusion sera discutée comme une limite.
- **Période** : l'historique complet 2009-2011. La date de référence pour la Recency sera fixée à l'Étape 4.
- **Données disponibles** : uniquement transactionnelles. Pas de données sociodémographiques, ni de canal d'acquisition, ni de réaction aux campagnes passées.
- **Monnaie** : livre sterling (£). Les montants ne sont pas corrigés de l'inflation, ce qui est négligeable sur 2 ans.
- **Données personnelles** : les identifiants sont pseudonymisés dans le jeu UCI. En production, la segmentation relèverait du RGPD (finalité marketing, information des clients, droit d'opposition au profilage).
- **Marge** : les données ne contiennent pas les coûts. Le ROI est donc approché par le CA incrémental.

## 9. Critères de réussite de la segmentation

La segmentation sera jugée réussie si elle satisfait à la fois des critères **statistiques** et **métier** :
1. des groupes compacts et bien séparés : silhouette, Davies-Bouldin et Calinski-Harabasz, justifiés à l'Étape 9 ;
2. des groupes **stables** d'une exécution à l'autre (ARI élevé entre graines) ;
3. **4 à 6 segments**, aucun trop marginal pour une campagne, sauf un groupe « atypiques » assumé ;
4. des profils **nommables** et **actionnables** : chaque segment reçoit une action marketing et un KPI de suivi (Étape 11) ;
5. une méthode **ré-exécutable à grande échelle** (Étape 10).
