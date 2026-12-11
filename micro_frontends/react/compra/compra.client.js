import { hydrateRoot } from 'react-dom/client';
import { CompraIngressos } from './CompraIngressos';

// [livro:hidratar]
const raiz = document.getElementById('compra-mfe');
hydrateRoot(raiz, <CompraIngressos {...JSON.parse(raiz.dataset.props)} />);
// [/livro:hidratar]
