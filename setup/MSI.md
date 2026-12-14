# Ghost Stage Shuffle Windows Installer

Use Python 3.12 on Windows x64. Follow the [build instructions](../README.md) first to create the virtual environment, build the add-on ZIP and provide the UE4SS archive. Run these commands from the repository root.

```powershell
.\.venv\Scripts\python.exe -X utf8 setup\package_msi.py
.\.venv\Scripts\python.exe -X utf8 setup\test_msi.py
.\.venv\Scripts\python.exe -X utf8 setup\test_msi_ui.py
```

The build uses the verified UE4SS archive and the add-on release ZIP. The nine files go into a single cabinet embedded in the MSI. Only the MSI is required for installation. Its companion checksum is in dist. The local build has no publisher signature.

Windows Installer handles file installation, rollback, repair and per-user registration. Steam's uninstall registry entry provides the default directory. The selected game directory must be writable by the installing account. The MSI stores its installation path and component ownership under HKCU\Software\GhostStageShuffle\Installer. Reopen the MSI for maintenance or use Windows Settings to uninstall it. Retain the MSI in case Windows needs source media for repair.

The full MSI UI calls `ChooseGame` in `msi_guard.c` after Steam discovery. The native dialog in `folder.rc` displays the initial path, updates the edit control on selection and enables Install only for nonblank text. Clicking Install submits the displayed path. The execute sequence still validates the folder, game build and loader, including for silent installs. Existing non-MSI copies remain under their current management.

The `-msi.2` suffix identifies an installer-only revision. It retains the plug-in version and ProductCode so the two installers cannot register separate owners for the same files. Existing users can keep their original MSI for repair and removal.

Tests require a closed game and no registered copy of this MSI. They run a real per-user installation against a temporary copy of the game executable, then uninstall it. The UI test also opens and cancels the default auto-detected dialog. Logs, screenshots and intermediate files under setup/build/msi are local test artifacts and can contain local paths.
