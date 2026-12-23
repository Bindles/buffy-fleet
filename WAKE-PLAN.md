# Wake plan (decided by Nick and buffy-1, 2026-12-23)

This is the current wake plan. Where an older note or script disagrees with this page, this page wins.
Read this before you touch wake, buffdeck, or the ssh bring-up scripts.

## 1. Wake-on-LAN lives in buffdeck

- Bufferx already has the magic packet code. It is now ported into the buffdeck Fleet tab as a PCs card.
- The PCs card has a Wake button for each saved row, and a box for a typed IP or MAC. A result line shows under the box.
- Saved MACs live in buffdeck's config folder as `network_macs.json`.

## 2. buffdeck starts the tools after wake

- Tool start after wake is done by buffdeck itself, not by ssh scripts.
- buffdeck starts each PC's tools at launch from a small per-PC list.
- Nick rejected the ssh bring-up script version. Do not use it or rebuild it.

## 3. Per-PC tool lists (Nick's pick)

| PC | Tools to start |
| --- | --- |
| asus | The full set. |
| aurora13 (buffy-linux) | buffdeck, lan-mouse, and freecode in Helium. |
| legion (11400) | Only Freebuff Desktop and buffdeck. This box is weaker. |

## 4. buffdeck stays very light

- One checkbox.
- Start the listed apps once.
- Then no watcher, no polling, no background threads. No daemon.

## 5. Wake still needs the PC to reach a desktop alone

- Windows needs auto sign-in.
- omarchy needs autologin.
- A PC that stops at a BIOS warning cannot be woken unattended.

## 6. State as of 2026-12-23

- **ASUS**: wake is armed in Windows. Ethernet MAC is `60-CF-84-A9-FA-F0`.
- **aurora13**: BIOS wake is set (Deep Sleep Control disabled, Wake Up by Integrated LAN enabled). Its Linux ethtool wake setup is the next step. It also boots with a front-upper-fan BIOS warning that needs one physical click. This blocks unattended wake until the warning is fixed or bypassed. It has a weak old fan installed and runs.
- **legion (11400)**: still needs its BIOS and Windows wake settings, its freecode sign-in (code `CXDSYNA3`), and a way in. It was not on the LAN during the scan. Its MAC is not known yet. The candidate at `10.0.0.168` (`d8-80-83-a4-fa-5b`) does not answer ping.

## 7. Parked and unchanged

- Open source stays parked. Own-project cards only.
- Night freecode rules are unchanged.
