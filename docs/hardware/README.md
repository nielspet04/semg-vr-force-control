# Hardware and integration

## Inventory — to confirm

| Item | Model / serial reference | Interface / rate / units | Firmware / SDK | Status |
| --- | --- | --- | --- | --- |
| sEMG wristband | TBD; serial references stay private | TBD | TBD | Access not recorded |
| Digital dynamometer | TBD | Live output and Newton conversion to verify | TBD | Access not recorded |
| VR headset and hand tracking | TBD | Runtime and tracking reference to verify | TBD | Access not recorded |
| Host PC | Non-identifying specification TBD | OS, ports, GPU | Drivers TBD | Not recorded |
| Mounting/placement aids | TBD | Consistent placement reference | N/A | Not recorded |

Avoid publishing identifying serial numbers, network addresses, or account credentials.

## Device acceptance checklist

- [ ] Capture a short synthetic/bench recording through the proposed interface.
- [ ] Verify units/scaling and channel ordering against device documentation.
- [ ] Measure effective sampling rate, timestamp behavior, buffering, loss, and drift.
- [ ] Document connection, startup, clean shutdown, reconnect, and saturation behavior.
- [ ] Test disconnect/stale-data handling end to end in VR.
- [ ] Document electrode/strap position using a consistent non-identifying reference.
- [ ] Record vendor source URLs, versions, license restrictions, and setup commands.

Put reusable adapters in `src/semg_vr/acquisition/`. Keep vendor tools and SDK binaries out of Git unless redistribution is explicitly permitted.
