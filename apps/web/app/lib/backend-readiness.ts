export const CAPABILITIES=["investigation","geometry","replay","network_display","positions","operational_detail","drilldown"] as const;
export type Capability=typeof CAPABILITIES[number];
export type BackendReadiness={status:"ready"|"degraded";scope:"historical_demo";checks:Record<Capability,"ready"|"unavailable">&{minute_positions?:"ready"|"unavailable"};upstream_checked:false;live_sample_enabled:boolean;pilot_configured:boolean;pilot_verified:false};
function obj(v:unknown):v is Record<string,unknown>{return !!v&&typeof v==="object"&&!Array.isArray(v);}
export function parseReadiness(value:unknown,httpStatus:number):BackendReadiness{
 if(!obj(value)||value.scope!=="historical_demo"||value.upstream_checked!==false||value.pilot_verified!==false||typeof value.live_sample_enabled!=="boolean"||typeof value.pilot_configured!=="boolean"||!obj(value.checks))throw Error("readiness envelope");
 const checks=value.checks;
 const allowed=new Set<string>([...CAPABILITIES,"minute_positions"]);
 if(Object.keys(checks).some(k=>!allowed.has(k))||CAPABILITIES.some(k=>checks[k]!=="ready"&&checks[k]!=="unavailable")||("minute_positions" in checks&&checks.minute_positions!=="ready"&&checks.minute_positions!=="unavailable"))throw Error("readiness checks");
 const status=CAPABILITIES.every(k=>checks[k]==="ready")&&checks.minute_positions!=="unavailable"?"ready":"degraded";
 if(value.status!==status||httpStatus!==(status==="ready"?200:503))throw Error("readiness status");
 return {status,scope:"historical_demo",checks:checks as BackendReadiness["checks"],upstream_checked:false,live_sample_enabled:value.live_sample_enabled,pilot_configured:value.pilot_configured,pilot_verified:false};
}
