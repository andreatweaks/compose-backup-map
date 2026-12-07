const isObj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const database=/^(postgres(?:ql)?|mysql|mariadb|mongo|redis|valkey|mssql-server|couchdb)$/i;
export const sample={
  services:{
    photos:{volumes:[{type:"bind",source:"/srv/photos",target:"/photos"}]},
    database:{image:"postgres:16",volumes:[{type:"volume",source:"dbdata",target:"/var/lib/postgresql/data"}]},
    worker:{volumes:[{type:"tmpfs",target:"/scratch"}]}
  },
  volumes:{dbdata:{external:true,name:"photos_database"}}
};
export function map(doc){
  if(!isObj(doc)||!isObj(doc.services)||Object.keys(doc.services).length===0)
    throw Error("Expected resolved Compose JSON with at least one service.");
  if(doc.volumes!=null&&!isObj(doc.volumes))throw Error("The top-level volumes field must be a mapping.");
  const items=new Map(), reminders=[], paths=new Map();
  let skipped=0;
  for(const [service,svc] of Object.entries(doc.services)){
    if(!isObj(svc))throw Error("A service entry is not a mapping.");
    if(svc.volumes!=null&&!Array.isArray(svc.volumes))throw Error("A service volume list is malformed.");
    for(const [i,m] of (svc.volumes||[]).entries()){
      if(!isObj(m)||typeof m.target!=="string"){skipped++;continue;}
      if(m.type==="tmpfs")continue;
      let key,label,note;
      if(m.type==="bind"&&typeof m.source==="string"&&m.source){
        key="bind:"+m.source;
        if(!paths.has(key))paths.set(key,"Host path "+(paths.size+1));
        label=paths.get(key);
        note="Bind mount: account for this host path if it holds data or configuration.";
      }else if(m.type==="volume"&&typeof m.source==="string"&&m.source){
        const def=doc.volumes&&Object.hasOwn(doc.volumes,m.source)?doc.volumes[m.source]:null;
        const name=typeof def?.name==="string"&&def.name?def.name:m.source;
        key="volume:"+name;label=name;
        note=def?.external?"External volume: confirm its independent backup and restore procedure.":"Named volume: back up its data separately from the Compose file.";
        if(def?.driver_opts)note+=" Check any custom storage driver settings locally.";
      }else if(m.type==="volume"){
        key="anonymous:"+service+":"+i;label="Anonymous volume";
        note="Find the actual volume name on the source machine before planning a restore.";
      }else{
        skipped++;continue;
      }
      if(!items.has(key))items.set(key,{key,label,note,mounts:[]});
      items.get(key).mounts.push({service,target:m.target,readOnly:m.read_only===true});
    }
    const image=typeof svc.image==="string"?svc.image.split("@")[0].split("/").at(-1).split(":")[0]:"";
    if(database.test(image))reminders.push(service+": recognized database image. Use its documented consistent backup procedure.");
    if(svc.volumes_from)reminders.push(service+": inherited volumes need separate review.");
    if(svc.secrets||svc.configs||svc.env_file)reminders.push(service+": check referenced configuration, secrets and environment files separately.");
    if(!svc.volumes?.length)reminders.push(service+": no declared mounts. Check image-defined volumes and the container layer.");
  }
  if(skipped)reminders.push(skipped+" unsupported or unnormalized mount entries were skipped. Use resolved Compose JSON.");
  return {items:[...items.values()],reminders};
}
