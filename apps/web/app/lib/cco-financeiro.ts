/* Valor em jogo por operadora: subsídio por km que o GPS não comprova.
   Estimativa para conversa com a concessionária. Não é glosa nem apuração oficial.
   Base: GPS do sábado A do desafio (03/01/2026, 10h às 11h10 local) com GTFS de sábado.
   km_gps: avanço ao longo do traçado com afastamento até 60 m (prototipo/rio-integra, pipeline pulso/metricas.py).
   subsidio_max: soma, linha a linha, do km programado não comprovado × R$ 3,06.
   cobertura_gps: minutos com registro dentro do período ativo de cada ônibus (prototipo/rio-integra/scripts/metricas_contrato.py). */
export const SUBSIDIO_KM=3.06;
export const JANELA_MIN=70;
export const HORAS_DIA_ILUSTRATIVO=16,DIAS_MES_ILUSTRATIVO=30;
export type OperadoraBase={nome:string;km_planejado:number;km_gps:number;subsidio_max:number;cobertura_gps:number};
export const BASE:readonly OperadoraBase[]=[
 {nome:"Internorte",km_planejado:13440.0,km_gps:9291.4,subsidio_max:13373.50,cobertura_gps:0.849},
 {nome:"Santa Cruz",km_planejado:12951.7,km_gps:9564.8,subsidio_max:13172.80,cobertura_gps:0.854},
 {nome:"Transcarioca",km_planejado:9377.8,km_gps:7281.5,subsidio_max:7427.20,cobertura_gps:0.801},
 {nome:"Intersul",km_planejado:4095.9,km_gps:2174.4,subsidio_max:6280.40,cobertura_gps:0.804},
];
export type Gate="apto"|"atenção"|"insuficiente";
export type Valor={nome:string;km_nao_comprovado:number;km_cumprido:number;max:number;ajustado:number;mes_min:number;mes_max:number;gate:Gate;cobertura_gps:number};
export const fatorMes=()=>HORAS_DIA_ILUSTRATIVO*DIAS_MES_ILUSTRATIVO/(JANELA_MIN/60);
export function gate(cob:number):Gate{return cob>=0.9?"apto":cob>=0.8?"atenção":"insuficiente";}
export function valorOperadora(o:OperadoraBase):Valor{
 if(!(o.km_planejado>0)||!(o.km_gps>=0)||!(o.cobertura_gps>0&&o.cobertura_gps<=1)||!(o.subsidio_max>=0))throw Error("base");
 const gap=Math.max(0,o.km_planejado-o.km_gps),gapAjust=Math.max(0,o.km_planejado-o.km_gps/o.cobertura_gps);
 const ajustado=gap?o.subsidio_max*gapAjust/gap:0,f=fatorMes();
 return {nome:o.nome,km_nao_comprovado:gap,km_cumprido:Math.min(o.km_gps,o.km_planejado)/o.km_planejado,max:o.subsidio_max,ajustado,mes_min:ajustado*f,mes_max:o.subsidio_max*f,gate:gate(o.cobertura_gps),cobertura_gps:o.cobertura_gps};
}
export function valorRede(base:readonly OperadoraBase[]=BASE){
 const ops=base.map(valorOperadora).sort((a,b)=>b.max-a.max);
 const soma=(k:"max"|"ajustado"|"km_nao_comprovado")=>ops.reduce((s,o)=>s+o[k],0);
 const kp=base.reduce((s,o)=>s+o.km_planejado,0),kg=base.reduce((s,o)=>s+Math.min(o.km_gps,o.km_planejado),0);
 const h=JANELA_MIN/60,f=fatorMes();
 return {ops,max:soma("max"),ajustado:soma("ajustado"),km_nao_comprovado:soma("km_nao_comprovado"),km_planejado:kp,km_cumprido:kg/kp,por_hora:{min:soma("ajustado")/h,max:soma("max")/h},mes:{min:soma("ajustado")*f,max:soma("max")*f},aptas:ops.filter(o=>o.gate==="apto").length};
}
