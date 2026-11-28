import {copyFile,mkdir,readdir,stat} from "node:fs/promises";
import {join} from "node:path";
const dist="node_modules/maplibre-gl/dist",target="public/maplibre";
await mkdir(target,{recursive:true});
const names=(await readdir(dist)).filter(n=>n.endsWith(".mjs")&&n!=="maplibre-gl.mjs");
if(!names.includes("maplibre-gl-worker.mjs"))throw Error("MapLibre worker missing");
for(const n of names){await copyFile(join(dist,n),join(target,n));}
console.log("MapLibre worker assets:",names.join(", "), (await stat(join(target,"maplibre-gl-worker.mjs"))).size);
