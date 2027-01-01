import { WebView } from 'react-native-webview';

export function PurchaseScreen({ route, navigation }) {
  return (
    <WebView
      source={{ uri: `https://checkout.ourcinema.com.br/app/purchase?showtimeId=${route.params.showtimeId}` }}
      injectedJavaScriptBeforeContentLoaded={`window.TOKEN = '${userShowtime.token}'; true;`}
      onMessage={(e) => {
        const message = JSON.parse(e.nativeEvent.data);
        if (message.type === 'PurchaseCompleted') navigation.replace('Tickets', { purchaseId: message.purchaseId });
      }}
    />
  );
}
