import {CcoWorkspace} from "./gestao/workspace";
const tabs:Record<string,string>={overview:"Visão geral",notices:"Avisos",history:"Histórico",network:"Rede",replay:"Replay",reports:"Relatórios",lines:"Linhas",quality:"Qualidade",operators:"Operadoras",ranking:"Ranking",episodes:"Episódios"};
export default async function Home({searchParams}:{searchParams:Promise<{tab?:string|string[];preview?:string|string[]}>}){const p=await searchParams;return <CcoWorkspace initialTab={typeof p.tab==="string"?tabs[p.tab]??"Operação":"Operação"} initialPreview={typeof p.preview==="string"?p.preview:""}/>;}
