# cmux settings (cmux 0.65.1)

## The config file

- `~/.config/cmux/cmux.json` is JSONC (comments allowed). cmux hot-reloads it; `cmux reload-config` forces a reload.
- Back it up before every edit: `cp ~/.config/cmux/cmux.json ~/.config/cmux/cmux.json.$(date +%Y%m%d-%H%M%S).bak`. cmux's own help asks for this.
- `cmux docs settings` lists every key with its range. Some keys in the cmux source on GitHub (for example `interfaceDensity`) are newer than 0.65.1 and do nothing here; check `cmux docs settings` before using one.
- Per-panel terminal font sizes live in `~/Library/Application Support/cmux/session-com.cmuxterm.app.json`, not in cmux.json.

## Keys in use (19 Oct 2026)

```jsonc
"automation": { "socketControlMode": "cmuxOnly" },
"computerUse": { "enabled": false },
"app": { "globalFontMagnification": 120 },
"shortcuts": { "bindings": { "splitRight": "cmd+t", "newSurface": "cmd+d" } },
```

- `automation.socketControlMode: "cmuxOnly"`: only processes started inside cmux can use the socket (`~/.local/state/cmux/cmux.sock`). Outside callers need socket password auth (`--password` or `CMUX_SOCKET_PASSWORD`).
- `app.globalFontMagnification` (50–200, step 10) scales the sidebar, icons, chrome and terminal text together. 0.65.1 has no icon-only size key. The owner set 120 for bigger icons; 110 if terminal text gets too big.
- Shortcut IDs: `newTab` is New Workspace (default Cmd+N), `newSurface` is a new tab inside the pane (default Cmd+T), `splitRight` is a vertical split (default Cmd+D). A binding is a string, or an array for a chord. The owner's: Cmd+T splits right, Cmd+D opens a tab in the pane. The "+" button in the tab bar still opens a tab.

## The cmux-cua injection (focus risk)

cmux's claude wrapper adds a `cmux-cua` MCP server (bring_to_front, launch_app, clicks, typing) to every claude it starts. It ignores `computerUse.enabled: false`; only `CMUX_COMPUTER_USE_MCP_DISABLED=1` or `--strict-mcp-config` stop the injection. The fix used: `~/.claude/settings.json` → `"permissions": {"deny": ["mcp__cmux-cua"]}`. Claude Code hot-reloads that file, so the tools left running sessions too.

On 21 Oct 2026 01:57 the owner had it enabled again: the deny was removed (backup `settings.json.bak-20261021-015724`) and the tools came back to a running session at once, through the same hot reload. The daemon still answered "not listening on ...cmux-cua.sock" until `~/.config/cmux/cmux.json` got `"computerUse": { "enabled": true }` (backup `cmux.json.bak-20261021-015802`); with that hot-reloaded, `cmux Computer Use.app` (pid 27122) started and the front app did not change. Its first `check_permissions` (`prompt: false`) read `accessibility: false`, `screen_recording: false`: a person grants both in System Settings > Privacy & Security. `bob doctor` now reports denied or allowed and no longer fails on it. Rules while it is allowed: never `bring_to_front`; `drag` needs `delivery_mode: foreground`, so it is a focus step (SKILL.md rule 1).

Two more facts from 21 Oct 2026. Turning Computer Use on drops the cmux-cua MCP of a session that is already running (its next call says "Connection closed"): restart that session with `bob restart`; after the restart both permissions read true. And Bob.app's graph canvas has no AX elements for its nodes (`get_window_state` lists only menu items), so a drag there takes screenshot pixels, divided by the screenshot's scale (1568x1061 for a 1200x812 window). `get_window_state` itself reads a window behind others and takes no focus.

## Group icons and colours

Every group has an SF Symbol icon. Give a new group one too (`bob spawn ... --icon`, or `cmux workspace-group set-icon <ref> --symbol ...`).

| Group | Icon | Colour |
|---|---|---|
| Associates | `person.2.fill` | #4A90E2 |
| Delta App | `tshirt.fill` | #E5C07B |
| Alpha | `graduationcap.fill` | #E06C75 |
| Zeta | `book.fill` | #C678DD |
| Eta | `cpu.fill` | #56B6C2 |
| Beta | `wind` | #4A90E2 |
| Iota | `house.fill` | #E5C07B |

The colours copy the old Warp tab-group colours. All groups are pinned.
