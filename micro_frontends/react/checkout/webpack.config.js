const { ModuleFederationPlugin } = require('webpack').container;

module.exports = {
  entry: './src/index',
  plugins: [
    // [book:remote]
    new ModuleFederationPlugin({
      name: 'checkout',
      filename: 'remoteEntry.js',
      exposes: { './TicketPurchase': './src/TicketPurchase' },
      shared: { react: { singleton: true }, 'react-dom': { singleton: true } }
    })
    // [/book:remote]
  ]
};
