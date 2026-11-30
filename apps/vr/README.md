# VR application

This is the destination for the existing prototype once its source, permissions, engine, and version have been verified. No runnable VR project is included yet. Start with [baseline handover](../../docs/baseline-handover.md).

If the baseline uses Unity, put the project in `apps/vr/unity/`, track `Assets/` (including `.meta` files), `Packages/`, and `ProjectSettings/`, and set visible metadata/text serialization. The root ignore file excludes generated caches. Record editor/headset SDK versions and exact opening/build instructions here after import. Do not create a partial Unity project by hand.

Keep device capture and model inference behind the documented stream contract. VR owns task state, hand interaction, force feedback, trial events, and an explicit invalid/stale-data state. Include a simulated-input/replay mode when integrating so task design does not require hardware at every step.
