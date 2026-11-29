const check = require("node:assert/strict");
const admin = db.getSiblingDB("admin");
const config = db.getSiblingDB("config");
const database = db.getSiblingDB("yelp_tucson");
const namespace = database.getName() + ".reviews";
check.equal(admin.runCommand({hello: 1}).msg, "isdbgrid");
const shards = admin.runCommand({listShards: 1}).shards;
for (const name of ["shard1", "shard2"]) {
    if (!shards.some(shard => shard._id === name)) {
        const hosts = [1, 2, 3].map(n => name + "-node" + n + ":27017");
        admin.runCommand({addShard: name + "/" + hosts.join(","), name});
    }
}
const entry = config.collections.findOne({_id: namespace});
if (entry && !entry.unsplittable) {
    check.equal(JSON.stringify(entry.key), JSON.stringify({business_id: "hashed"}));
} else {
    check.equal(database.reviews.countDocuments({}), 0, "Utiliser une cible Week 5 vide");
    admin.runCommand({shardCollection: namespace, key: {business_id: "hashed"}});
}
print(namespace + " partitionnée sur business_id");
