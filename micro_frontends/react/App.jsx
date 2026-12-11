import { Route, Routes } from 'react-router-dom';
import { FilmesEmCartaz, DetalhesDoFilme } from '@nossocinema/programacao-ui';
import { CompraIngressos } from '@nossocinema/checkout-ui';

export function App() {
  return (
    <Routes>
      <Route path="/" element={<FilmesEmCartaz />} />
      <Route path="/sessoes/:id" element={<><DetalhesDoFilme /><CompraIngressos /></>} />
    </Routes>
  );
}
