import {CcoWorkspace} from "./gestao/workspace";
import {tabFromSlug} from "./lib/cco-navigation";
export default async function Home({searchParams}:{searchParams:Promise<{tab?:string|string[];preview?:string|string[]}>}){const p=await searchParams;return <CcoWorkspace initialTab={tabFromSlug(typeof p.tab==="string"?p.tab:null)} initialPreview={typeof p.preview==="string"?p.preview:""}/>;}
