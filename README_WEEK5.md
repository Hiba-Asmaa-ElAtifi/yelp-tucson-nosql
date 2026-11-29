# Semaine 5 · Réplication et sharding de Yelp Tucson

Ce guide part du MongoDB des semaines 1 à 4. Le ZIP du projet contient le code et les rapports, tandis que le dataset importé se trouve dans le volume Docker du projet d’origine. La base utilisée est `yelp_tucson`. Les deux topologies Week 5 utilisent MongoDB **8.0.16**, chacune avec son réseau Docker interne et ses volumes. Le pipeline PyMongo s’exécute dans le réseau de la topologie choisie.

## 1. Préparation et instantané

Utilise Docker Desktop avec les conteneurs Linux, Docker Compose v2 ou supérieur et Python 3.11+ sur Windows. Exécute les commandes dans PowerShell à la racine du projet extrait. Garde environ **8 Gio** pour Docker/WSL2 sur ton PC de 16 Go et lance **une seule topologie Week 5 à la fois**. Prévois environ 10 Gio libres côté Docker et Windows pour les images, volumes et sauvegardes. [Configuration Docker Desktop avec WSL 2](https://docs.docker.com/desktop/features/wsl/best-practices/)

Démarre le conteneur source déjà créé par le projet. Si ton conteneur porte un autre nom, passe ce nom à `--source` pour la sauvegarde et le benchmark de référence. Si le volume original est absent, reproduis l’import des semaines 1–4 avec le dataset Yelp local avant de reprendre ici.

```powershell
docker start yelp-tucson-mongodb
docker exec yelp-tucson-mongodb mongosh --quiet --eval 'db.adminCommand({ping:1})'
docker compose -f compose.replication.yaml build pipeline
py -3 scripts/week5/backup_database.py
py -3 scripts/week5/benchmark_distributed.py baseline
docker stop yelp-tucson-mongodb
```

Laisse les écritures, imports et créations d’index en pause du début de la sauvegarde à la fin du benchmark de référence. Le dump standalone en BSON conserve les dates, les documents et les métadonnées d’index. Le script produit une archive gzip et un manifeste JSON avec empreinte SHA-256, volumes par collection et clés d’index dans `results/week5`. Un dump standalone ne fournit pas d’instantané transactionnel pendant des écritures concurrentes. Les données Yelp et les dumps restent hors du ZIP de livraison.

Le rapport d’import antérieur indique 9 261 commerces, 375 076 avis, 49 876 tips, 7 747 check-ins et 117 497 utilisateurs, soit **559 457 documents**. La restauration compare la cible à l’inventaire réel de la sauvegarde. Le validateur historique compare la cible au dataset de référence et signale aussi d’éventuels anciens ajouts de test.

## 2. Réplication

```powershell
py -3 scripts/week5/start_week5.py replication
py -3 scripts/week5/restore_database.py replication
docker compose -f compose.replication.yaml run --rm -T pipeline python scripts/week5/test_replication.py
docker compose -f compose.replication.yaml run --rm -T pipeline python scripts/week5/validate_snapshot.py
docker compose -f compose.replication.yaml run --rm -T pipeline python scripts/week5/test_coherence.py
py -3 scripts/week5/test_failover.py
py -3 scripts/week5/benchmark_distributed.py replication
docker compose -f compose.replication.yaml down
```

Le script initialise `rs0` et attend un Primary et deux Secondary. Le test de réplication lit le même marqueur sur chacun des secondaires. Le test de basculement identifie et arrête le Primary en cours, puis contrôle l’élection, la persistance d’une écriture acquittée avant la panne et l’acceptation d’une écriture après l’élection. Il redémarre le membre arrêté et attend sa réintégration. Le test de cohérence exécute Q5 à Q8 dans une base temporaire dédiée.

## 3. Sharding

```powershell
py -3 scripts/week5/start_week5.py sharding
py -3 scripts/week5/restore_database.py sharding
docker compose -f compose.sharding.yaml run --rm -T pipeline python scripts/week5/test_sharding.py
docker compose -f compose.sharding.yaml run --rm -T pipeline python scripts/week5/validate_snapshot.py
docker compose -f compose.sharding.yaml run --rm -T pipeline python scripts/week5/test_coherence.py
py -3 scripts/week5/benchmark_distributed.py sharding
docker compose -f compose.sharding.yaml down
py -3 scripts/week5/benchmark_distributed.py compare
```

L’initialisation crée le config server, deux shards répliqués et le routeur. Elle partitionne `yelp_tucson.reviews` sur `{business_id: "hashed"}` avant le chargement. Le test contrôle le nombre de documents détenus par chaque shard et confirme que le plan d’une requête Q4 cible un seul shard. Si `mongos` signale une migration en cours, relance la vérification une fois la migration terminée.

## 4. Requêtes et résultats

Le lanceur Week 5 réutilise les 12 scripts d’origine. Il injecte la connexion aux scripts qui avaient un hôte codé en dur. Les deux exemples suivants se lancent quand la topologie correspondante est active. Remplace `4` par le numéro de requête souhaité. Pour un essai automatique des écritures Q5 à Q8, utilise `test_coherence.py`.

```powershell
docker compose -f compose.replication.yaml run --rm pipeline python scripts/week5/run_query.py 4
docker compose -f compose.sharding.yaml run --rm pipeline python scripts/week5/run_query.py 4
```

Q4 mesure le comptage des avis d’un commerce et la récupération de la première page. Q10 mesure le volume annuel d’avis sur toutes les années du projet. La référence choisit un commerce de façon déterministe, ou utilise celui passé via `--business-id`. Les deux autres essais reprennent ce commerce. Chaque charge utilise 3 itérations de préchauffage et 15 mesures par défaut. Pour modifier le protocole, passe les mêmes valeurs `--warmup` et `--repetitions` aux trois commandes. Les CSV contiennent chaque mesure. Les JSON contiennent médiane, p95, volumes, index, version et empreintes des réponses. La commande `compare` vérifie que les réponses et paramètres coïncident avant d’afficher les latences.

## 5. Reprise

`down` arrête l’environnement et conserve ses volumes. Après un arrêt, relance `start_week5.py` pour reprendre les tests. Chaque restauration exige une base cible vide. En cas d’interruption après le début du chargement, tu peux repartir de zéro avec `docker compose -f compose.replication.yaml down --volumes` ou `docker compose -f compose.sharding.yaml down --volumes`. Cette commande supprime les données de la topologie Week 5 indiquée. Garde l’archive et son manifeste pour pouvoir relancer la restauration. Utilise un autre fichier `--archive` pour refaire une sauvegarde sans écraser la précédente.

Voir [l’architecture distribuée et les compromis CAP](WEEK5_DISTRIBUTED_ARCHITECTURE.md) et [les résultats de validation du ZIP](results/week5/reference/VALIDATION.md).
