class StartActivity : AppCompatActivity() {
  private val installer by lazy { SplitInstallManagerFactory.create(this) }

  fun openConcessionStand() {
    if ("concession_stand" in installer.installedModules) return open()
    val request = SplitInstallRequest.newBuilder().addModule("concession_stand").build()
    installer.registerListener { state ->
      when (state.status()) {
        SplitInstallSessionStatus.DOWNLOADING -> showProgress(state.bytesDownloaded(), state.totalBytesToDownload())
        SplitInstallSessionStatus.INSTALLED   -> open()
        SplitInstallSessionStatus.FAILED      -> showError("Could not load the concession stand")
      }
    }
    installer.startInstall(request)
  }

  private fun open() = startActivity(Intent().setClassName(packageName, "br.com.ourcinema.concession_stand.MenuActivity"))
}
