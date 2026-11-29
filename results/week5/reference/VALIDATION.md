# Validation Week 5 sur Windows

Essais du 28 novembre 2026 avec Docker Desktop, MongoDB 8.0.16 et environ 7,6 Gio visibles par le moteur Linux. Le conteneur et le volume d’origine sont restés intacts. La source du test était une copie du volume Docker, exécutée en standalone avec un cache WiredTiger de 256 Mio.

- La sauvegarde a été restaurée dans chaque topologie. Les cinq collections totalisent **559 457 documents**. Les clés et noms des index de la source ont été vérifiés après chaque restauration.
- Le validateur des semaines précédentes a renvoyé **PASS** dans les deux topologies, avec 695 828 dates de check-in.
- Le marqueur de réplication a été lu sur les deux secondaires. Après l’arrêt de `mongo2`, `mongo1` a accepté une nouvelle écriture majoritaire et l’écriture acquittée précédemment était encore présente. L’arrêt, l’élection et les vérifications ont pris **7,73 s**. Le membre arrêté a rejoint le replica set.
- Les scénarios Q5 à Q8 ont réussi dans les deux topologies.
- Les huit requêtes de lecture Q1 à Q4 et Q9 à Q12 ont aussi été exécutées avec succès via le lanceur Week 5 sur le cluster partitionné.
- Une nouvelle initialisation du cluster a conservé sa configuration. La restauration a refusé une cible déjà peuplée.
- Le routeur a compté **183 592** avis sur `shard1` et **191 484** sur `shard2`. Le plan Q4 vérifié a ciblé un seul shard.

Les réponses de Q4 et Q10 ont les mêmes empreintes sur les trois topologies. Les mesures locales utilisent 3 itérations de préchauffage et 15 mesures par charge. Le p95 correspond au rang supérieur de 95 % des mesures.

| Topologie | Charge | Médiane (ms) | p95 (ms) |
| --- | --- | ---: | ---: |
| Standalone | Q4, première page | 2,64 | 3,61 |
| Standalone | Q10, volume annuel | 449,90 | 493,24 |
| Replica set | Q4, première page | 3,15 | 5,47 |
| Replica set | Q10, volume annuel | 491,51 | 630,49 |
| Sharding | Q4, première page | 4,09 | 4,94 |
| Sharding | Q10, volume annuel | 295,44 | 573,45 |
