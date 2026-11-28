import { MobilityMap } from "./components/mobility-map";
import {LiveSample} from "./components/live-sample";
export default function Home() {
  return <main>
    <p className="eyebrow">MOBI 1565 / AMBIENTE TÉCNICO</p>
    <h1>Mobilidade urbana.<br />Fundação de desenvolvimento.</h1>
    <p className="description">Laboratório de software para investigar problemas de mobilidade no Rio de Janeiro. Nenhum produto ou trilha foi escolhido.</p>
    <section aria-label="Estado do ambiente">
      <article><h2>Interface</h2><p>Base Next.js</p></article>
      <article><h2>Dados externos</h2><p>Não consultados nesta página</p></article>
      <article><h2>Produto</h2><p>Em avaliação</p></article>
    </section>
    <h2>Componente geográfico</h2>
    <MobilityMap points={[{id:"fixture-a",longitude:-43.2,latitude:-22.91},{id:"fixture-b",longitude:-43.28,latitude:-22.94}]} />
    <h2>Amostra de mobilidade real (opt-in)</h2>
    <LiveSample />
    <p><a href="/api/health">Verificar saúde da aplicação →</a></p>
    <p><a href="/api/backend-health">Verificar conexão com backend →</a></p>
  </main>;
}
