import { TelaFilmesEmCartaz } from '@nossocinema/programacao-mobile';
import { TelaDeCompra } from '@nossocinema/checkout-mobile';

export function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator>
        <Stack.Screen name="EmCartaz" component={TelaFilmesEmCartaz} />
        <Stack.Screen name="Compra" component={TelaDeCompra} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
