export type RequestState<T>={key:string;data:T|null;error:boolean;message?:string};
export function currentRequest<T>(state:RequestState<T>,key:string):RequestState<T>{return state.key===key?state:{key,data:null,error:false};}
export function validRelatedSnapshot(value:unknown):value is string{return typeof value==="string"&&/^[a-f0-9]{64}$/.test(value);}
