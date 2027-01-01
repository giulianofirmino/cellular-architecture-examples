app.get('/fragments/purchase', async (req, res) => {
  const showtime = await showtimes.fetch(req.query.showtimeId);
  const html = renderToString(<TicketPurchase showtime={showtime} />);
  res.send(`<div id="purchase-mfe" data-props='${JSON.stringify({ showtime })}'>${html}</div>
            <script src="https://checkout.ourcinema.com.br/purchase.client.js" defer></script>`);
});
