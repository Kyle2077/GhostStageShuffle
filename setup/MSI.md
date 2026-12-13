# Ghost Stage Shuffle Windows Installer

Use Python 3.12 on Windows x64. Follow the [build instructions](../README.md) first to create the virtual environment, build the add-on ZIP and provide the UE4SS archive. Run these commands from the repository root.

```powershell
.\.venv\Scripts\python.exe -X utf8 setup\package_msi.py
.\.venv\Scripts\python.exe -X utf8 setup\test_msi.py
.\.venv\Scripts\python.exe -X utf8 setup\test_msi_ui.py
```

The build uses the verified UE4SS archive and the add-on release ZIP. The nine files go into a single cabinet embedded in the MSI. Only the MSI is required for installation. Its companion checksum is in dist. The local build has no publisher signature.

Windows Installer handles file installation, rollback, repair and per-user registration. Steam's uninstall registry entry provides the default directory. The selected game directory must be writable by the installing account. The MSI stores its installation path and component ownership under HKCU\Software\GhostStageShuffle\Installer. Reopen the MSI for maintenance or use Windows Settings to uninstall it. Retain the MSI in case Windows needs source media for repair.

The native helper in msi_guard.c checks the game build and loader, handles folder selection and excludes modified or shared files from removal in the current transaction. Existing non-MSI copies are left under their current management. The product code is based on the release identifier. Test upgrades separately before shipping a new version.

Tests require a closed game and no registered copy of this MSI. They run a real per-user installation against a temporary copy of the game executable, then uninstall it. The UI test also opens and cancels the default auto-detected dialog. Logs, screenshots and intermediate files under setup/build/msi are local test artifacts and can contain local paths.
