const { ModuleFederationPlugin } = require('webpack').container;

module.exports = {
  entry: './src/index',
  plugins: [
    // [book:host]
    new ModuleFederationPlugin({
      name: 'host',
      remotes: { checkout: 'checkout@https://checkout.ourcinema.com.br/remoteEntry.js' },
      shared: { react: { singleton: true }, 'react-dom': { singleton: true } }
    })
    // [/book:host]
  ]
};
