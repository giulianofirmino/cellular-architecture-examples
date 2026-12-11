import { WebView } from 'react-native-webview';

export function TelaDeCompra({ route, navigation }) {
  return (
    <WebView
      source={{ uri: `https://checkout.nossocinema.com.br/app/compra?sessaoId=${route.params.sessaoId}` }}
      injectedJavaScriptBeforeContentLoaded={`window.TOKEN = '${sessaoDoUsuario.token}'; true;`}
      onMessage={(e) => {
        const mensagem = JSON.parse(e.nativeEvent.data);
        if (mensagem.tipo === 'CompraConcluida') navigation.replace('Ingressos', { compraId: mensagem.compraId });
      }}
    />
  );
}
