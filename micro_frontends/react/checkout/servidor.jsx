app.get('/fragmentos/compra', async (req, res) => {
  const sessao = await sessoes.buscar(req.query.sessaoId);
  const html = renderToString(<CompraIngressos sessao={sessao} />);
  res.send(`<div id="compra-mfe" data-props='${JSON.stringify({ sessao })}'>${html}</div>
            <script src="https://checkout.nossocinema.com.br/compra.client.js" defer></script>`);
});
