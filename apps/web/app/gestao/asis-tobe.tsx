"use client";
import styles from "./workspace.module.css";

const f1=(n:number)=>n.toLocaleString("pt-BR",{maximumFractionDigits:1});
const WINDOW=120;

function Ruler({interval,tone,label}:{interval:number;tone:"asis"|"tobe";label:string}){
 const marks:number[]=[];for(let t=0;t<=WINDOW;t+=Math.max(interval,1))marks.push(t);
 return <div className={styles.ruler} data-tone={tone} aria-label={label}>
  <div className={styles.rulerTrack}>{marks.map((t,i)=><i key={i} style={{left:(100*t/WINDOW)+"%"}} title={"ônibus em "+f1(t)+" min"}/>)}</div>
  <div className={styles.rulerScale}><span>0</span><span>1 h</span><span>2 h</span></div>
 </div>;
}

/** Hoje × proposta a partir do intervalo observado contra o programado. Só premissas declaradas, sem demanda nem custo. */
export function AsIsToBe({observedS,nominalS,affected,eligible,recurrence,scenario,onScenario}:{observedS:number;nominalS:number;affected:number;eligible:number;recurrence:number;scenario:number;onScenario:(n:number)=>void}){
 if(!Number.isFinite(observedS)||!Number.isFinite(nominalS)||observedS<=0||nominalS<=0||observedS<nominalS||!Number.isFinite(scenario)||scenario<0||scenario>100||!Number.isFinite(affected)||!Number.isFinite(eligible)||affected<0||eligible<=0||affected>eligible)return <p role="status">Premissas insuficientes para estimar o cenário.</p>;
 const obs=observedS/60,nom=nominalS/60,target=obs-(obs-nom)*scenario/100;
 const waitNow=obs/2,waitNew=target/2,gain=waitNow-waitNew,share=eligible>0?affected/eligible:0,fleet=target>0?obs/target:1;
 return <section className={styles.asis} aria-label="Hoje e proposta">
  <div className={styles.asisHead}><h3>Hoje × proposta</h3><span className={styles.estimate}>Estimativa para estudo</span></div>
  <div className={styles.asisGrid}>
   <div className={styles.asisCol} data-tone="asis"><small>Hoje (AS IS)</small><b>{f1(obs)} min</b><span>entre ônibus nos períodos com problema</span><Ruler interval={obs} tone="asis" label={"Hoje: um ônibus a cada "+f1(obs)+" minutos em 2 horas"}/><p>Espera média estimada <strong>{f1(waitNow)} min</strong></p></div>
   <div className={styles.asisArrow} aria-hidden="true">→</div>
   <div className={styles.asisCol} data-tone="tobe"><small>Proposta (TO BE)</small><b>{f1(target)} min</b><span>{scenario===100?"voltar ao intervalo programado":"recuperar "+scenario+"% do atraso"}</span><Ruler interval={target} tone="tobe" label={"Proposta: um ônibus a cada "+f1(target)+" minutos em 2 horas"}/><p>Espera média estimada <strong>{f1(waitNew)} min</strong></p></div>
  </div>
  <label className={styles.asisSlider}>Quanto do atraso recuperar: <b>{scenario}%</b><input aria-label="Quanto do atraso recuperar" type="range" min={0} max={100} step={10} value={scenario} onChange={e=>onScenario(Number(e.target.value))}/></label>
  <div className={styles.asisRes}>
   <div className={styles.asisBig}><small>Ganho por passageiro, nos períodos afetados</small><b>−{f1(gain)} min de espera</b></div>
   <div><small>Períodos afetados</small><b>{Math.round(100*share)}% dos intervalos</b><span>{affected} de {eligible} medidos</span></div>
   <div><small>Ganho médio na janela</small><b>−{f1(gain*share)} min</b><span>ponderado pelos períodos afetados</span></div>
   <div><small>O que precisa acontecer</small><b>{fleet>1.05?f1(fleet)+"× as partidas":"manter o quadro"}</b><span>{fleet>1.05?"recuperar viagens perdidas ou reforçar a frota em rua":"programação atual já atende"}</span></div>
  </div>
  <details className={styles.premissas}><summary>Premissas e limites da conta</summary><ul>
   <li><b>Espera média = metade do intervalo.</b> Aproximação teórica com intervalos regulares e chegadas aleatórias; não mede espera real sob irregularidade.</li>
   <li><b>Intervalos:</b> mediana dos intervalos com problema e intervalo programado (GTFS) da mesma linha, sentido e dia, medidos no GPS.</li>
   <li><b>Partidas necessárias:</b> com o mesmo tempo de viagem, cortar o intervalo de {f1(obs)} para {f1(target)} min exige {f1(fleet)}× as partidas nesses períodos.</li>
   <li><b>Recorrência:</b> problema visto em {recurrence} de 3 sábados. {recurrence>=2?"Padrão recorrente, vale priorizar.":"Pode ser pontual; confirme em outros dias antes de mudar o quadro."}</li>
   <li><b>Fora da conta:</b> demanda (quantos passageiros), custo e frota disponível na operadora. Não é decisão; é ponto de partida para a equipe de planejamento.</li>
  </ul></details>
 </section>;
}
