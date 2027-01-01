import React, { Suspense } from 'react';
import { Loading, MovieDetails, ErrorBoundary, Layout, navigate } from './common';

// [book:page]
const TicketPurchase = React.lazy(() => import('checkout/TicketPurchase'));

export function ShowtimePage({ showtimeId }) {
  return (
    <Layout>
      <MovieDetails showtimeId={showtimeId} />
      <ErrorBoundary fallback={<p>Purchase unavailable at the moment.</p>}>
        <Suspense fallback={<Loading />}>
          <TicketPurchase showtimeId={showtimeId}
            onPurchaseCompleted={(purchase) => navigate(`/purchases/${purchase.id}`)} />
        </Suspense>
      </ErrorBoundary>
    </Layout>
  );
}
// [/book:page]
