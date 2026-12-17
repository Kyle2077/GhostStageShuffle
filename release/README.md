# Ghost Stage Shuffle {{VERSION}}

A release candidate for local Super Ghost Battle in TEKKEN 8 on Windows x64, Steam build {{BUILD}}. Requires [UE4SS 4.0.0](https://github.com/UE4SS-RE/RE-UE4SS/releases/tag/v4.0.0).

Choose the first stage normally. Confirm a different opponent on the results screen to request a new stage from the game's own random picker. Rematches, canceling and exiting should keep the original behavior. No hotkeys, extra services or per-session quota. The mod rejects the previous stage ID, with at most 16 draws per change. If validation fails or no alternative is found, it leaves the stage unchanged.

## Install

Close the game. Copy the GhostStageShuffle folder inside the archive into `TEKKEN 8\Polaris\Binaries\Win64\ue4ss\Mods`. Keep main.lua and GhostStageShuffle.dll together inside its Scripts subfolder. The included enabled.txt enables the plugin. Check any existing mods.txt entry for conflicts. Start the game normally. To uninstall, close the game, remove the plugin folder and remove any entry you added for it in mods.txt.

## Logs

Each launch writes a new JSONL file in `%LOCALAPPDATA%\GhostStageShuffle\Logs`. The filename uses local time. Records use UTC. Look for ready, opponent_committed, stage_requested and configuration_applied. The final event verifies the configuration only. Confirm the arena visually. No account or ghost identifiers are logged. Nothing is uploaded. If the plugin log is missing, look for GhostStageShuffle in UE4SS.log.

## Compatibility

Only the pinned executable is supported. A different game build disables the plugin. UE4SS and the native plugin load on game startup, even if Steam is online. The mod is scoped to local Super Ghost Battle. Online compatibility and account safety have not been verified. Test offline and do not use it for online matches. Other plugins modifying the same functions may conflict.

Unofficial. Review the [game EULA](https://store.steampowered.com/eula/1778820_eula_0) regarding modification and reverse engineering. Includes the MinHook license. No game assets, save data or UE4SS binaries are bundled.
