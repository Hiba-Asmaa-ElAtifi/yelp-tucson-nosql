# Yelp Tucson NoSQL

Dans le cadre du cours de Bases de données NoSQL (4e année, UIR, 2026–2027), nous avons réalisé le projet 13 : *Local Business Directory and Review Platform*.

L'objectif de ce projet était de concevoir la base de données d'une plateforme inspirée de Yelp, qui permet de rechercher des commerces locaux, de consulter leurs informations et leurs avis, d'en publier de nouveaux et d'analyser l'activité des utilisateurs.

Pour cela, nous avons utilisé MongoDB, une base de données documentaire. Ce choix s'explique par la nature des données : tous les commerces ne possèdent pas les mêmes caractéristiques, et le modèle documentaire permet à chacun d'avoir sa propre structure, sans colonnes vides.

Nous avons travaillé à partir du Yelp Open Dataset, en nous concentrant sur la ville de Tucson, en Arizona, entre 2012 et 2021. Après sélection et nettoyage, notre base contient 559 457 documents répartis dans cinq collections.

Le projet a été développé avec MongoDB 8.0.16, Python 3.12, PyMongo et Docker Compose. L'ensemble du traitement est automatisé, ce qui permet de reconstruire la base à partir des scripts de ce dépôt.

Projet réalisé par Alami Salma, El Atifi Hiba Asmaa, Belghali Fatima Zahra et Safaa Amaqdouf.

## Parcours du projet

| Semaine | Travail réalisé | Où le vérifier |
| --- | --- | --- |
| 1 | Choix du dataset et du périmètre, mise en place du projet et de Docker | [Configuration standalone](compose.yaml) |
| 2 | Filtrage, normalisation, validation et import dans cinq collections | [Scripts de préparation](scripts/) · [Rapport d'import](results/validate_import_report.json) |
| 3 | Développement des 12 requêtes de recherche, d’écriture et d’analyse | [Catalogue des requêtes](#les-12-requêtes) |
| 4 | Mesure de l’effet des index et comparaison des méthodes de calcul de moyenne | [Rapport Week 4](WEEK4_BENCHMARKS.md) · [Mesures](results/week4/) |
| 5 | Réplication, basculement et partitionnement des avis sur deux shards | [Guide Week 5](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/README_WEEK5.md) · [Validation](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/results/week5/reference/VALIDATION.md) |

La branche **`main`** contient les semaines 1 à 4. La branche **[`week5-replication-sharding`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/tree/week5-replication-sharding)** contient la mise en œuvre distribuée, ses scripts et ses résultats de référence.

## Organisation du dépôt

| Dossier ou fichier | Rôle |
| --- | --- |
| [`data/raw/`](data/raw/) | Dossier local des fichiers Yelp d’origine. Docker le monte en lecture seule. |
| [`data/processed/`](data/processed/) | Dossier local des cinq fichiers JSONL produits par le filtrage et utilisés pour l’import. |
| [`scripts/`](scripts/) | Préparation des données, contrôles, import et création des index. |
| [`src/queries/`](src/queries/) | Une implémentation Python par requête fonctionnelle. |
| [`src/benchmarks/`](src/benchmarks/) | Scripts de mesure des performances de la semaine 4. |
| [`results/`](results/) | Rapports JSON de filtrage et de validation. |
| [`results/week4/`](results/week4/) | Mesures CSV, plans d’exécution et preuves des benchmarks. |
| [`docs/`](docs/) | Dossier réservé à la documentation. Les guides disponibles sont à la racine. |
| [`compose.yaml`](compose.yaml) | Démarre MongoDB standalone et définit le service Python `pipeline`, les volumes et les variables. |
| [`Dockerfile`](Dockerfile) | Construit l’image Python utilisée par le service `pipeline`. |
| [`requirements.txt`](requirements.txt) | Fixe la version de PyMongo, le pilote Python de MongoDB. |
| [`.env.example`](.env.example) | Modèle facultatif pour configurer les variables locales. |
| [`.gitignore`](.gitignore) | Exclut notamment les jeux de données, la configuration locale et les caches Python. |
| [`WEEK4_BENCHMARKS.md`](WEEK4_BENCHMARKS.md) | Décrit le protocole, les résultats et les limites des mesures de performance. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Décrit le travail sur branche, la revue par pull request et les règles de gestion des données. |

Les fichiers `.gitkeep` conservent dans Git les dossiers qui peuvent être vides.

## Démarrer avec Docker

Depuis la racine du dépôt, avec Docker Desktop en mode conteneurs Linux :

```powershell
docker compose build pipeline
docker compose up -d --wait mongodb
docker compose ps
docker compose run --rm -T pipeline python scripts/check_mongodb_connection.py
```

La base par défaut est `yelp_tucson`. Pour MongoDB Compass depuis Windows, utilise `mongodb://localhost:27018`. Si le jeu de données est déjà importé, passe directement à [la validation et à une première requête](#vérifier-limport-et-lancer-une-requête).

## Préparer et importer les données

Place les cinq fichiers `yelp_academic_dataset_business.json`, `yelp_academic_dataset_review.json`, `yelp_academic_dataset_tip.json`, `yelp_academic_dataset_checkin.json` et `yelp_academic_dataset_user.json` dans `data/raw/`. Exécute d’abord les scripts de filtrage dans l’ordre du tableau : les événements utilisent les identifiants des commerces filtrés, puis les utilisateurs sont sélectionnés à partir des avis et des conseils retenus.

| Filtrage | Validation | Fichier produit dans `data/processed/` |
| --- | --- | --- |
| [`filter_business.py`](scripts/filter_business.py) sélectionne et normalise les commerces de Tucson | [`validate_business.py`](scripts/validate_business.py) vérifie les commerces et leur structure | `businesses.jsonl` |
| [`filter_review.py`](scripts/filter_review.py) retient les avis dans le périmètre | [`validate_review.py`](scripts/validate_review.py) contrôle les dates et références aux commerces | `reviews.jsonl` |
| [`filter_tip.py`](scripts/filter_tip.py) retient les conseils dans le périmètre | [`validate_tip.py`](scripts/validate_tip.py) contrôle les champs, dates et références | `tips.jsonl` |
| [`filter_checkin.py`](scripts/filter_checkin.py) filtre les dates de visite et calcule les compteurs | [`validate_checkin.py`](scripts/validate_checkin.py) rapproche dates et compteurs | `checkins.jsonl` |
| [`filter_user.py`](scripts/filter_user.py) extrait les utilisateurs référencés | [`validate_user.py`](scripts/validate_user.py) contrôle les profils et la couverture des références | `users.jsonl` |

Exemple pour la première paire. Répète la commande avec les scripts des lignes suivantes.

```powershell
docker compose run --rm -T pipeline python scripts/filter_business.py
docker compose run --rm -T pipeline python scripts/validate_business.py
```

| Autre script | Rôle |
| --- | --- |
| [`check_mongodb_connection.py`](scripts/check_mongodb_connection.py) | Vérifie que le service Python se connecte à MongoDB. |
| [`check_mongodb_before_import.py`](scripts/check_mongodb_before_import.py) | Affiche l’état des collections avant le chargement. |
| [`import_mongodb.py`](scripts/import_mongodb.py) | Lit les JSONL, transforme les documents et les insère dans les collections cibles. |
| [`check_mongodb_counts.py`](scripts/check_mongodb_counts.py) | Compare les volumes présents dans MongoDB aux volumes attendus. |
| [`validate_import.py`](scripts/validate_import.py) | Contrôle les volumes, les types et les relations après l’import. |
| [`create_indexes.py`](scripts/create_indexes.py) | Crée les index utilisés par les requêtes. Le second index composé de Q4 est décrit dans le rapport Week 4. |

Sur une base prête à être alimentée :

```powershell
docker compose run --rm -T pipeline python scripts/check_mongodb_before_import.py
docker compose run --rm -T pipeline python scripts/import_mongodb.py
docker compose run --rm -T pipeline python scripts/validate_import.py
docker compose run --rm -T pipeline python scripts/create_indexes.py
```

Le [rapport de validation d’import](results/validate_import_report.json) donne **559 457 documents** : 9 261 commerces, 375 076 avis, 117 497 utilisateurs, 49 876 conseils et 7 747 documents de visites. Les fichiers `filter_*_report.json` dans [`results/`](results/) décrivent les éléments retenus ou écartés. Les fichiers `validate_*_report.json` donnent les résultats des contrôles pour chaque type de document et pour l’import.

## Vérifier l’import et lancer une requête

```powershell
docker compose run --rm -T pipeline python scripts/validate_import.py
docker compose run --rm pipeline python src/queries/q4_recent_reviews.py
```

Pour essayer Q4, saisis l’identifiant `no8Sj8Eflgka2LFdrYFG_Q` (Beyond Bread). Le script compte les avis puis affiche une page de cinq avis récents. Tape `q` pour quitter. Q1 requiert l’index géographique créé par `create_indexes.py`.

### Les 12 requêtes

| Requête | Fichier | Fonction |
| --- | --- | --- |
| Q1 | [`q1_nearby_open_businesses.py`](src/queries/q1_nearby_open_businesses.py) | Recherche à moins de 2 km avec `$near`. Python vérifie ensuite les horaires enregistrés à la date demandée. |
| Q2 | [`q2_filter_businesses.py`](src/queries/q2_filter_businesses.py) | Filtre par catégorie et note minimale, puis trie et pagine. |
| Q3 | [`q3_business_page.py`](src/queries/q3_business_page.py) | Consulte la fiche d’un commerce à partir de son identifiant. |
| Q4 | [`q4_recent_reviews.py`](src/queries/q4_recent_reviews.py) | Compte les avis et affiche les pages triées par date décroissante, puis par identifiant. |
| Q5 | [`q5_add_review.py`](src/queries/q5_add_review.py) | Ajoute un avis de test et recalcule le nombre d’avis et la moyenne du commerce. |
| Q6 | [`q6_recompute_rating.py`](src/queries/q6_recompute_rating.py) | Regroupe les avis par note et vérifie la moyenne stockée. |
| Q7 | [`q7_tips.py`](src/queries/q7_tips.py) | Consulte ou ajoute un conseil pour un commerce. |
| Q8 | [`q8_checkin.py`](src/queries/q8_checkin.py) | Ajoute une date de visite et incrémente le compteur dans la même mise à jour. |
| Q9 | [`q9_top_categories.py`](src/queries/q9_top_categories.py) | Classe les catégories selon la note moyenne de leurs commerces. |
| Q10 | [`q10_review_volume.py`](src/queries/q10_review_volume.py) | Agrège le volume d’avis par mois ou par année. |
| Q11 | [`q11_top_reviewers.py`](src/queries/q11_top_reviewers.py) | Classe les auteurs selon la somme des votes utiles reçus. |
| Q12 | [`q12_most_active_businesses.py`](src/queries/q12_most_active_businesses.py) | Calcule un score à partir du compteur historique d’avis Yelp, des visites et des conseils. |

Pour essayer les écritures Q5 à Q8 sur des données jetables, le scénario [`test_coherence.py`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/scripts/week5/test_coherence.py) de la branche Week 5 crée et nettoie automatiquement une base temporaire. Ses commandes figurent dans le [guide Week 5](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/README_WEEK5.md).

## Mesurer les performances — Week 4

| Script | Ce qu’il mesure |
| --- | --- |
| [`benchmark_q1.py`](src/benchmarks/benchmark_q1.py) | Recherche des commerces proches avec l’index géographique `2dsphere`. |
| [`benchmark_q1_sans_index.py`](src/benchmarks/benchmark_q1_sans_index.py) | Parcours des commerces et calcul de distance en Python, sans index géographique. |
| [`benchmark_q4.py`](src/benchmarks/benchmark_q4.py) | Pagination des avis avec l’ancien et le nouvel index composé, sur plusieurs pages. |
| [`benchmark_q4_sans_index_compose.py`](src/benchmarks/benchmark_q4_sans_index_compose.py) | Essai pilote comparant l’index `_id_` et le nouvel index composé sur la première page. |
| [`benchmark_q4_comparaison_finale.py`](src/benchmarks/benchmark_q4_comparaison_finale.py) | Comparaison finale de la première page avec les deux stratégies du pilote. |
| [`benchmark_q5_q6.py`](src/benchmarks/benchmark_q5_q6.py) | Compare le recalcul complet et le calcul incrémental lors d’un ajout d’avis simulé. |

Les dossiers [`q1/`](results/week4/q1/), [`q4/`](results/week4/q4/) et [`q5_q6/`](results/week4/q5_q6/) contiennent les preuves des trois benchmarks. Les CSV `*_mesures.csv` donnent les temps relevés. Les fichiers `*_resume.csv` regroupent les statistiques calculées. Les fichiers `*_explain.txt` et les captures illustrent les plans d’exécution. Les fichiers `mongodb_configuration.txt` et `mongodb_hello.txt` décrivent l’environnement de mesure.

Pour reproduire les mesures, utilise les index et les commandes du [rapport Week 4](WEEK4_BENCHMARKS.md#93-conditions-nécessaires). Pour comparer les performances, vérifie aussi l’égalité du résultat et l’ordre des documents quand la requête est paginée.

## Tester l’architecture distribuée — Week 5

Sur la [branche Week 5](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/tree/week5-replication-sharding), la réplication utilise un replica set à trois membres. Le cluster partitionné répartit la collection `reviews` sur deux shards répliqués, à partir de la clé `business_id` hachée. Les deux topologies utilisent MongoDB **8.0.16** et sont lancées séparément.

| Fichier ou dossier | Rôle sur la branche Week 5 |
| --- | --- |
| [`compose.replication.yaml`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/compose.replication.yaml) | Décrit les trois membres du replica set et le pipeline de test. |
| [`compose.sharding.yaml`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/compose.sharding.yaml) | Décrit les deux shards répliqués, le serveur de configuration et le routeur `mongos`. |
| [`README_WEEK5.md`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/README_WEEK5.md) | Donne les commandes de sauvegarde, de restauration, de validation et de mesure. |
| [`WEEK5_DISTRIBUTED_ARCHITECTURE.md`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/WEEK5_DISTRIBUTED_ARCHITECTURE.md) | Explique la clé de partitionnement, la cohérence et les compromis CAP. |
| [`scripts/week5/`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/tree/week5-replication-sharding/scripts/week5) | Contient les scripts d’exploitation et de vérification décrits ci-dessous. |
| [`results/week5/reference/`](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/tree/week5-replication-sharding/results/week5/reference) | Contient le compte rendu de validation, les rapports JSON par topologie et les mesures CSV Q4/Q10 pour les trois configurations. |

Dans `scripts/week5/` :

| Fichier | Fonction |
| --- | --- |
| `docker_week5.py` | Centralise les appels Docker, les connexions et le contrôle des cibles. |
| `start_week5.py` | Démarre et initialise la topologie choisie. |
| `init_replica_set.js` | Initialise les membres d’un replica set. |
| `init_sharding.js` | Enregistre les shards et configure le partitionnement de `reviews`. |
| `backup_database.py` | Exporte la base standalone et crée un manifeste de sauvegarde. |
| `restore_database.py` | Vérifie la sauvegarde, la restaure dans une cible vide et contrôle les collections et index. |
| `run_query.py` | Lance une des 12 requêtes existantes avec la connexion adaptée. |
| `validate_snapshot.py` | Relance les contrôles d’import et écrit le rapport de la topologie. |
| `test_replication.py` | Vérifie qu’une écriture est répliquée sur les deux secondaires. |
| `test_failover.py` | Arrête le primaire, vérifie le relais et redémarre le membre arrêté. |
| `test_sharding.py` | Contrôle la répartition des avis et le routage d’une Q4 vers un seul shard. |
| `test_coherence.py` | Vérifie les requêtes Q5 à Q8 dans une base temporaire. |
| `benchmark_distributed.py` | Lance et compare les mesures Q4 et Q10 sur standalone, replica set et cluster shardé. |
| `measure.py` | Exécute les charges Q4 et Q10 et enregistre leurs temps et résultats. |

Les [résultats de validation Week 5](https://github.com/Hiba-Asmaa-ElAtifi/yelp-tucson-nosql/blob/week5-replication-sharding/results/week5/reference/VALIDATION.md) documentent la restauration des 559 457 documents, le basculement du primaire et la répartition des 375 076 avis sur les deux shards.

## Données, attribution et contribution

Le projet utilise le **Yelp Open Dataset**, soumis aux conditions de Yelp. Le dépôt contient le code, la documentation et des rapports de synthèse. Garde les données brutes et filtrées, les volumes et sauvegardes MongoDB, les secrets et le fichier `.env` en local. Le fonctionnement des branches et des revues est décrit dans [`CONTRIBUTING.md`](CONTRIBUTING.md).
