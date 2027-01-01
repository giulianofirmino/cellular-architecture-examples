import { hydrateRoot } from 'react-dom/client';
import { TicketPurchase } from './TicketPurchase';

// [book:hidratar]
const root = document.getElementById('purchase-mfe');
hydrateRoot(root, <TicketPurchase {...JSON.parse(root.dataset.props)} />);
// [/book:hidratar]
