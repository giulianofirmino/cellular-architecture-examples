// dentro do micro frontend web, ao concluir a compra
window.ReactNativeWebView?.postMessage(JSON.stringify({ tipo: 'CompraConcluida', compraId }));
