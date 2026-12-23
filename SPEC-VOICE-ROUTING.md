# SPEC IDEA: route other PCs' speech to one PC (not started)

Status: idea only. Do NOT build until the current work (buffdeck agentview, rules/ rollout, queue, night mode) is polished. Nick, 2026-12-22 22:42 ET.

## Goal
A reply spoken by Buffy on any box (legion, 11400, linux, aurora13) can play out of the ASUS speakers, the same way the ASUS voice does now, with the quick project and chat label first.

## Sketch
- Each box writes its speak lines to one shared place, a small file or folder per box in the fleet repo (or a LAN socket to the ASUS voice service), each line: time, box, project, chat, text.
- One speaker process on the ASUS tails that place and speaks new lines, with a small prefix naming the box, project and chat. Lines already spoken on their own box are marked so they do not repeat.
- Target PC and on/off are a setting. A line that fails to play is dropped with a log line, never retried in a loop.
- Keep it plain: no new service if a shared file works.

## Open questions
- Route all boxes to the ASUS, or pick any box as the speaker?
- Should a box's own speaker stay on as well, or go quiet when routed?
