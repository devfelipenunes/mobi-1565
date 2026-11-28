export const modes = ["bus","brt","tram","bicycle"] as const;
export type VehicleMode = typeof modes[number];
export type MapPoint = {id:string;longitude:number;latitude:number;mode?:VehicleMode;observed_at?:string|null;received_at?:string|null};
export type Sample = {state:"data"|"empty";points:MapPoint[];received_at:string|null};
export function isMode(value:unknown):value is VehicleMode {
  return typeof value==="string" && (modes as readonly string[]).includes(value);
}
function object(value:unknown):Record<string,unknown>{
  if(!value||typeof value!=="object"||Array.isArray(value))throw new Error("expected object");
  return value as Record<string,unknown>;
}
function coordinate(value:unknown,max:number):number{
  if(typeof value!=="number"||!Number.isFinite(value)||Math.abs(value)>max)throw new Error("invalid coordinate");
  return value;
}
function timestamp(value:unknown):string|null{
  if(value===null||value===undefined)return null;
  if(typeof value!=="string"||!Number.isFinite(Date.parse(value)))throw new Error("invalid timestamp");
  return value;
}
function validateState(state:unknown,count:number):"data"|"empty" {
  if(state!=="data"&&state!=="empty"||(state==="data")!==Boolean(count))throw new Error("invalid sample state");
  return state;
}
export function fromVehicleGeoJSON(value:unknown,mode:VehicleMode):Sample{
  const body=object(value);
  if(body.type!=="FeatureCollection"||!Array.isArray(body.features)||body.features.length>5)throw new Error("invalid collection");
  let received_at:string|null=null;
  const points=body.features.map((raw,index)=>{
    const f=object(raw), g=object(f.geometry), p=object(f.properties), c=g.coordinates;
    if(f.type!=="Feature"||g.type!=="Point"||!Array.isArray(c)||c.length!==2||p.mode!==mode)throw new Error("invalid feature");
    const stamp=timestamp(p.received_at);
    if(stamp&&(!received_at||Date.parse(stamp)>Date.parse(received_at)))received_at=stamp;
    return {id:"sample-"+index,longitude:coordinate(c[0],180),latitude:coordinate(c[1],90),mode,observed_at:timestamp(p.observed_at),received_at:stamp};
  });
  return {state:validateState(body.state,points.length),points,received_at};
}
export function parseSample(value:unknown):Sample{
  const body=object(value);
  if(!Array.isArray(body.points)||body.points.length>5)throw new Error("invalid points");
  const points=body.points.map(raw=>{
    const p=object(raw);
    if(typeof p.id!=="string"||!p.id)throw new Error("invalid id");
    if(p.mode!==undefined&&!isMode(p.mode))throw new Error("invalid mode");
    return {id:p.id,longitude:coordinate(p.longitude,180),latitude:coordinate(p.latitude,90),...(isMode(p.mode)?{mode:p.mode}:{}),...(p.observed_at!==undefined?{observed_at:timestamp(p.observed_at)}:{}),...(p.received_at!==undefined?{received_at:timestamp(p.received_at)}:{})};
  });
  return {state:validateState(body.state,points.length),points,received_at:timestamp(body.received_at)};
}
