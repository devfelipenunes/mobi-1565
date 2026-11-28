import {SnapshotDashboard} from "./components/snapshot-dashboard";
import {LiveSample} from "./components/live-sample";
export default function Home(){
 return <main>
 <header><p className="eyebrow">MOBI 1565 / RIO DE JANEIRO</p><h1>Mobilidade urbana em dados.</h1><p className="description">Explore uma amostra de registros públicos de transporte e estações. Laboratório de mobilidade, sem produto final definido.</p></header>
 <SnapshotDashboard/>
 <details className="live-panel"><summary>Amostra de mobilidade real (consulta à fonte)</summary><p>Consulta opcional. A amostra histórica acima não depende dela.</p><LiveSample/></details>
 <footer><a href="/api/health">Saúde do frontend</a> · <a href="/api/backend-health">Conexão com backend</a></footer>
 </main>;
}
