import { MovieScreenNowShowing } from '@ourcinema/schedule-mobile';
import { PurchaseScreen } from '@ourcinema/checkout-mobile';

export function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator>
        <Stack.Screen name="NowShowing" component={MovieScreenNowShowing} />
        <Stack.Screen name="Purchase" component={PurchaseScreen} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
