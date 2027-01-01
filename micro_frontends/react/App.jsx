import { Route, Routes } from 'react-router-dom';
import { MoviesNowShowing, MovieDetails } from '@ourcinema/ui-schedule';
import { TicketPurchase } from '@ourcinema/ui-checkout';

export function App() {
  return (
    <Routes>
      <Route path="/" element={<MoviesNowShowing />} />
      <Route path="/showtimes/:id" element={<><MovieDetails /><TicketPurchase /></>} />
    </Routes>
  );
}
