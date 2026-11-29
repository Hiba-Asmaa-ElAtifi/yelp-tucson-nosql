# Architecture distribuée et théorème CAP

## Topologies sur un poste de 16 Go

| Mode | Composition | Plafond RAM des conteneurs MongoDB |
| --- | --- | --- |
| Réplication | `rs0`, trois membres votants qui stockent chacun une copie | 3 × 768 Mio = 2 304 Mio |
| Sharding | Deux shards répliqués à trois membres, un config server à un membre et un routeur `mongos` | 7 × 768 Mio + 384 Mio = 5 760 Mio |

Chaque `mongod` dispose d’un cache WiredTiger de 256 Mio et d’un oplog configuré à 256 Mio. Le plafond du conteneur inclut aussi le cache et les autres allocations du processus. Les chiffres excluent le pipeline lancé à la demande et le moteur Docker/WSL2. Chaque mode a son propre projet Compose et son propre réseau interne. Aucun port MongoDB Week 5 n’est publié. La découverte des nœuds se fait par les noms résolus dans le réseau Docker. La maquette locale utilise des connexions sans authentification à l’intérieur de ces réseaux.

## Distribution des données Yelp

`reviews` représente environ 67 % du nombre de documents. Son partitionnement par hachage de `business_id` distribue les commerces entre les shards. Tous les avis d’un commerce suivent la même valeur de clé. Les recherches Q4 et les agrégations Q6 par égalité sur `business_id` peuvent être routées vers un seul shard. Une forte concentration d’avis ou d’écritures sur un commerce peut donc créer un point chaud. La charge Q10, sans filtre sur la clé, mobilise les deux shards. Les autres collections restent non partitionnées.

Les index de la sauvegarde sont recréés par `mongorestore`, dont l’index composé Week 4 utilisé par Q4 s’il existe sur la source. L’index haché sert au partitionnement. L’index `_id` d’une collection partitionnée sur une autre clé impose son unicité à l’intérieur d’un shard. Le projet réutilise les identifiants de la source et des UUID pour les nouveaux avis Q5. Une exigence métier d’unicité globale doit être traitée explicitement. [Documentation MongoDB 8.0 sur la distribution par hachage](https://www.mongodb.com/docs/v8.0/core/hashed-sharding/) · [Index des collections partitionnées](https://www.mongodb.com/docs/v8.0/core/sharding-shard-key-indexes/)

## Cohérence, disponibilité et partitions

Dans le théorème CAP, la cohérence désigne la linéarisabilité, la disponibilité exige une réponse pour toute requête adressée à un nœud non défaillant, et une partition coupe les communications entre des groupes de nœuds. Pour un replica set de trois votants, deux votants sont nécessaires pour élire et conserver un Primary. Une panne simple laisse une majorité capable de reprendre les écritures, avec une interruption pendant l’élection. Lors d’une partition 2/1, le côté majoritaire peut faire élire un Primary. Le côté isolé perd la capacité d’acquitter les écritures demandant une majorité. Ce comportement privilégie la cohérence des opérations configurées pour la majorité au prix de leur disponibilité sur le côté minoritaire. Le test fourni simule l’arrêt d’un processus Primary. Le scénario de partition 2/1 reste une analyse. [Élections MongoDB 8.0](https://www.mongodb.com/docs/v8.0/core/replica-set-elections/)

Avec `w: "majority"`, MongoDB 8.0 attend l’écriture durable de l’entrée d’oplog par une majorité avant de confirmer l’opération. L’application des changements sur un secondaire peut suivre cet acquittement. `readConcern: "majority"` lit des données validées par une majorité avec un retard possible. Une session causalement cohérente avec des préoccupations de lecture et d’écriture majoritaires fournit des garanties telles que la lecture de ses propres écritures. Pour une lecture ciblant un document sur le Primary et nécessitant la visibilité de toute écriture majoritaire déjà acquittée avant son début, MongoDB fournit `readConcern: "linearizable"`, avec `maxTimeMS` pour borner l’attente. Les garanties dépendent donc du type de requête, du routage, de la session et des préoccupations choisies. [Write concern MongoDB 8.0](https://www.mongodb.com/docs/v8.0/reference/write-concern/) · [Read concern MongoDB 8.0](https://www.mongodb.com/docs/v8.0/reference/read-concern/)

Le config server à un membre assure le stockage des métadonnées dans cette maquette. Sa perte rend ces métadonnées et leurs mises à jour indisponibles, ce qui perturbe les opérations qui en dépendent. Le routeur unique et le poste physique unique constituent aussi des points de panne. Une architecture hautement disponible répartirait les membres sur des hôtes distincts, utiliserait un config server répliqué à trois membres et fournirait plusieurs routeurs. [Config servers MongoDB 8.0](https://www.mongodb.com/docs/v8.0/core/sharded-cluster-config-servers/)

## Cohérence métier et lecture des mesures

Q5 insère l’avis puis recalcule les statistiques du commerce dans une opération distincte. Une panne entre les deux étapes ou deux ajouts concurrents peuvent laisser les agrégats dérivés désynchronisés. Q6 recalcule la distribution des notes à la lecture et compare les valeurs stockées. Il sert au diagnostic. Q7 insère un tip associé au commerce et à l’utilisateur de test. Q8 met à jour le tableau de dates et son compteur dans la même opération atomique sur un document. Le test vérifie les valeurs historiques, les agrégats dérivés et les compteurs après des écritures séquentielles. Le validateur d’import contrôle les volumes et références du dataset restauré.

Le benchmark compare des lectures avec le même client PyMongo, le même dataset et les mêmes paramètres de requête pour les trois topologies. Les mesures comprennent le transfert des résultats et le coût de routage éventuel. Q4 est une charge ciblée, Q10 une agrégation globale. Les caches, le placement des données et le chemin réseau diffèrent. Le poste partagé limite les conclusions sur le débit et le passage à l’échelle multi-hôte. Une comparaison de latences sur ce poste documente le coût observé dans cette maquette.
