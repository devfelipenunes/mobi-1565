export const AREAS=[
 {label:"Operação",defaultTab:"Operação",tabs:["Operação","Visão geral","Rede","Replay","Rede em números"]},
 {label:"Investigações",defaultTab:"Episódios",tabs:["Episódios","Ranking","Indicadores","Avisos"]},
 {label:"Linhas",defaultTab:"Linhas",tabs:["Linhas","Planejamento","Histórico"]},
 {label:"Operadoras",defaultTab:"Operadoras",tabs:["Operadoras"]},
 {label:"Qualidade",defaultTab:"Qualidade",tabs:["Qualidade","Relatórios"]},
] as const;
export function areaFor(tab:string){return AREAS.find(a=>a.tabs.some(t=>t===tab))??AREAS[0];}
export function validTab(tab:string){return AREAS.some(a=>a.tabs.some(t=>t===tab));}
