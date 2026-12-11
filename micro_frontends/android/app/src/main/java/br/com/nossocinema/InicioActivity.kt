class InicioActivity : AppCompatActivity() {
  private val instalador by lazy { SplitInstallManagerFactory.create(this) }

  fun abrirBomboniere() {
    if ("bomboniere" in instalador.installedModules) return abrir()
    val pedido = SplitInstallRequest.newBuilder().addModule("bomboniere").build()
    instalador.registerListener { estado ->
      when (estado.status()) {
        SplitInstallSessionStatus.DOWNLOADING -> mostrarProgresso(estado.bytesDownloaded(), estado.totalBytesToDownload())
        SplitInstallSessionStatus.INSTALLED   -> abrir()
        SplitInstallSessionStatus.FAILED      -> mostrarErro("Não foi possível carregar a bomboniere")
      }
    }
    instalador.startInstall(pedido)
  }

  private fun abrir() = startActivity(Intent().setClassName(packageName, "br.com.nossocinema.bomboniere.CardapioActivity"))
}
