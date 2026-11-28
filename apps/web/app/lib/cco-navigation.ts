export const AREAS=[
 {label:"Operação",defaultTab:"Operação",tabs:["Operação","Visão geral","Rede","Replay","Rede em números"]},
 {label:"Investigações",defaultTab:"Episódios",tabs:["Episódios","Ranking","Indicadores","Avisos"]},
 {label:"Linhas",defaultTab:"Linhas",tabs:["Linhas","Planejamento","Histórico"]},
 {label:"Operadoras",defaultTab:"Operadoras",tabs:["Operadoras"]},
 {label:"Qualidade",defaultTab:"Qualidade",tabs:["Qualidade","Relatórios"]},
] as const;
export function areaFor(tab:string){return AREAS.find(a=>a.tabs.some(t=>t===tab))??AREAS[0];}
export function validTab(tab:string){return AREAS.some(a=>a.tabs.some(t=>t===tab));}
// Slug na URL (?tab=) ↔ nome da aba. Os slugs já publicados em links antigos devem continuar válidos.
export const TAB_SLUGS:Record<string,string>={operation:"Operação",overview:"Visão geral",network:"Rede",replay:"Replay",numbers:"Rede em números",episodes:"Episódios",ranking:"Ranking",indicators:"Indicadores",notices:"Avisos",lines:"Linhas",planning:"Planejamento",history:"Histórico",operators:"Operadoras",quality:"Qualidade",reports:"Relatórios"};
export function tabFromSlug(slug:string|null|undefined){return slug&&Object.hasOwn(TAB_SLUGS,slug)?TAB_SLUGS[slug]:"Operação";}
export function slugForTab(tab:string){return Object.keys(TAB_SLUGS).find(k=>TAB_SLUGS[k]===tab)??"operation";}
