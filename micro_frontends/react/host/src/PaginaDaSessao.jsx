import React, { Suspense } from 'react';
import { Carregando, DetalhesDoFilme, ErrorBoundary, Layout, navegar } from './comum';

// [livro:pagina]
const CompraIngressos = React.lazy(() => import('checkout/CompraIngressos'));

export function PaginaDaSessao({ sessaoId }) {
  return (
    <Layout>
      <DetalhesDoFilme sessaoId={sessaoId} />
      <ErrorBoundary fallback={<p>Compra indisponível no momento.</p>}>
        <Suspense fallback={<Carregando />}>
          <CompraIngressos sessaoId={sessaoId}
            onCompraConcluida={(compra) => navegar(`/compras/${compra.id}`)} />
        </Suspense>
      </ErrorBoundary>
    </Layout>
  );
}
// [/livro:pagina]
