const check = require("node:assert/strict");
const name = process.env.WEEK5_RS_NAME;
const hosts = process.env.WEEK5_RS_MEMBERS.split(",").map(host => host + ":27017");
const configServer = process.env.WEEK5_RS_CONFIG === "yes";
const admin = db.getSiblingDB("admin");
let current;
try {
    current = admin.runCommand({replSetGetConfig: 1});
} catch (error) {
    if (error.code !== 94) throw error;
}
if (!current) {
    const config = {_id: name, members: hosts.map((host, _id) => ({_id, host}))};
    if (configServer) config.configsvr = true;
    admin.runCommand({replSetInitiate: config});
} else {
    check.equal(current.config._id, name);
    check.equal(Boolean(current.config.configsvr), configServer);
    check.equal(current.config.members.map(member => member.host).join(","), hosts.join(","));
}
const deadline = Date.now() + 120000;
while (Date.now() < deadline) {
    const status = admin.runCommand({replSetGetStatus: 1});
    if (status.ok && status.members.filter(member =>
        member.health === 1 && ["PRIMARY", "SECONDARY"].includes(member.stateStr)
    ).length === hosts.length && status.members.some(member => member.stateStr === "PRIMARY")) {
        print(name + " prêt");
        quit(0);
    }
    sleep(1000);
}
throw new Error("Replica set indisponible : " + name);
