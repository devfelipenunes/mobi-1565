/** Never forward raw upstream bodies, tokens, paths or arbitrary headers. */
const states: Record<number,string> = {400:"invalid_filter",404:"not_found",409:"snapshot_mismatch",422:"invalid_parameter",429:"busy",500:"internal_error",503:"unavailable"};
export function requestId(headers:Headers):string|null {
 const id=headers.get("x-request-id");return id&&/^[a-f0-9]{32}$/.test(id)?id:null;
}
export function upstreamFailure(response:Response):Response {
 const code=response.status,status=[400,404,409,422,429,503].includes(code)?code:502;
 const headers=new Headers({"Cache-Control":"no-store"});
 const id=requestId(response.headers);if(id)headers.set("X-Request-ID",id);
 const retry=response.headers.get("retry-after");if(code===429&&retry&&/^\d{1,3}$/.test(retry))headers.set("Retry-After",retry);
 return Response.json({state:states[code]??"unavailable",upstream_status:code},{status,headers});
}
export async function failureMessage(response:Response):Promise<string> {
 const messages:Record<number,string>={400:"Filtro inválido.",404:"Registro não encontrado.",409:"Versão dos dados incompatível. Atualize o recorte.",422:"Parâmetro inválido.",429:"Limite de consultas atingido. Tente novamente.",500:"Falha interna.",502:"Dados indisponíveis.",503:"Capacidade indisponível ou não configurada."};
 let message=messages[response.status]??"Dados indisponíveis.";
 if(response.status===502){try{const body=await response.json();if(body?.state==="internal_error")message="Falha interna no backend.";}catch{}}
 const id=requestId(response.headers);
 return message+" Nenhum resultado presumido."+(id?" Referência: "+id:"");
}
