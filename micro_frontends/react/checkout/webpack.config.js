// Micro frontend do Checkout de Ingressos: publica a compra de ingressos como um remote do Module Federation.
const { ModuleFederationPlugin } = require('webpack').container;

module.exports = {
  entry: './src/index',
  plugins: [
    // [livro:remote]
    new ModuleFederationPlugin({
      name: 'checkout',
      filename: 'remoteEntry.js',
      exposes: { './CompraIngressos': './src/CompraIngressos' },
      shared: { react: { singleton: true }, 'react-dom': { singleton: true } }
    })
    // [/livro:remote]
  ]
};
