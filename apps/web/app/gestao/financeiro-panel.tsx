import {valorRede,SUBSIDIO_KM} from "../lib/cco-financeiro";
import styles from "./financeiro.module.css";
const brl=(v:number)=>"R$ "+Math.round(v).toLocaleString("pt-BR");
const mil=(v:number)=>v>=1e6?"R$ "+(v/1e6).toLocaleString("pt-BR",{maximumFractionDigits:1})+" mi":"R$ "+(v/1e3).toLocaleString("pt-BR",{maximumFractionDigits:1})+" mil";
const pc=(v:number)=>Math.round(v*100)+"%";
const km=(v:number)=>Math.round(v).toLocaleString("pt-BR")+" km";
export function FinanceiroPanel(){
 const r=valorRede(),s=SUBSIDIO_KM.toLocaleString("pt-BR");
 return <section className={styles.panel} aria-labelledby="fin-h">
  <div className={styles.head}><div><span className={styles.eyebrow}>Valor em jogo · estimativa</span><h2 id="fin-h">Subsídio por km que o GPS não comprova</h2><p>R$ {s} por km. Faixa entre o valor ajustado pela falha de GPS e o máximo. Base: sábado A do desafio, 10h às 11h10.</p></div><span className={styles.badge}>Estimativa para conversa · não é glosa</span></div>
  <div className={styles.kpis}>
   <div><small>Em jogo na janela de 1h10</small><b>{mil(r.ajustado)} a {mil(r.max)}</b></div>
   <div><small>Por hora de operação</small><b>{mil(r.por_hora.min)} a {mil(r.por_hora.max)}</b></div>
   <div><small>Mês, se o ritmo se repetisse</small><b>{mil(r.mes.min)} a {mil(r.mes.max)}</b></div>
   <div className={r.aptas?"":styles.warn}><small>Dado bom para cobrar</small><b>{r.aptas} de {r.ops.length}</b></div>
  </div>
  <div className={styles.tbl}><table><thead><tr><th>Operadora</th><th>Km cumprido</th><th>Km não comprovado</th><th>Na janela, máximo</th><th>Ajustado pela cobertura</th><th>Mês, ilustrativo</th><th>Cobertura do GPS</th></tr></thead>
   <tbody>{r.ops.map(o=><tr key={o.nome}><td><b>{o.nome}</b></td><td>{pc(o.km_cumprido)}</td><td>{km(o.km_nao_comprovado)}</td><td><b>{brl(o.max)}</b></td><td>{brl(o.ajustado)}</td><td>{mil(o.mes_min)} a {mil(o.mes_max)}</td><td><span className={o.gate==="apto"?styles.ok:styles.att}>{pc(o.cobertura_gps)} · {o.gate}</span></td></tr>)}
   <tr className={styles.tot}><td><b>Quatro consórcios</b></td><td>{pc(r.km_cumprido)}</td><td>{km(r.km_nao_comprovado)}</td><td><b>{brl(r.max)}</b></td><td>{brl(r.ajustado)}</td><td>{mil(r.mes.min)} a {mil(r.mes.max)}</td><td></td></tr></tbody></table></div>
  <p className={styles.note}><b>Máximo:</b> km programado que o GPS não mostra no traçado, linha a linha, × R$ {s}. <b>Ajustado:</b> desconta o km que pode ser só GPS que não transmitiu (km medido ÷ cobertura de minutos). <b>Mês:</b> ritmo da janela repetido 16 h por dia, 30 dias; só ordem de grandeza. Para virar desconto, exige cobertura acima de 90% e a apuração oficial da SMTR.</p>
 </section>;
}
