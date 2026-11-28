import {test} from "node:test";
import assert from "node:assert/strict";
import {valorOperadora,valorRede,gate,BASE,fatorMes} from "../app/lib/cco-financeiro.ts";
test("faixa por operadora: ajustado nunca passa do máximo",()=>{for(const o of BASE){const v=valorOperadora(o);assert.ok(v.ajustado>=0&&v.ajustado<=v.max);assert.ok(v.mes_min<=v.mes_max);}});
test("rede bate com o protótipo (sábado A)",()=>{const r=valorRede();assert.equal(Math.round(r.max),40254);assert.equal(Math.round(r.km_planejado),39865);assert.equal(r.aptas,0);assert.equal(r.ops[0].nome,"Internorte");assert.ok(r.ajustado>20000&&r.ajustado<21000);});
test("gate de qualidade do dado",()=>{assert.equal(gate(0.95),"apto");assert.equal(gate(0.85),"atenção");assert.equal(gate(0.5),"insuficiente");});
test("entrada inválida é recusada",()=>{assert.throws(()=>valorOperadora({...BASE[0],cobertura_gps:0}));assert.throws(()=>valorOperadora({...BASE[0],km_planejado:0}));});
test("projeção mensal ilustrativa usa 16 h × 30 dias",()=>{assert.ok(Math.abs(fatorMes()-411.43)<0.01);});
