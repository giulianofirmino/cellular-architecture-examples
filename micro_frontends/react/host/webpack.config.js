// Host do Nosso Cinema: carrega o micro frontend do Checkout de Ingressos durante a execução.
const { ModuleFederationPlugin } = require('webpack').container;

module.exports = {
  entry: './src/index',
  plugins: [
    // [livro:host]
    new ModuleFederationPlugin({
      name: 'host',
      remotes: { checkout: 'checkout@https://checkout.nossocinema.com.br/remoteEntry.js' },
      shared: { react: { singleton: true }, 'react-dom': { singleton: true } }
    })
    // [/livro:host]
  ]
};
