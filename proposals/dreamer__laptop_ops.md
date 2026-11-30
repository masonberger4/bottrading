<!-- proposal by dreamer at 2026-11-23 06:07:02Z; target: laptop_ops.md; reason: L1 LAPTOP SESSION DROPS line names the deleted schedule and closed thread (11-23); link: cmsg_01FAHERC1Lsrg2bYtrKuRHmP6Di4q8jRmLoNTesYPP2rGt; status: merged -->
[L1 MED, factual] laptop_ops.md, the line starting "- LAPTOP SESSION DROPS (Mase 2026-11-09)": replace the sentence
Routine "Hourly laptop session check" (trig_01B2WgPisUYEgUdPvpfAio5s, hourly ~:05-:11 UTC) runs in thread "Add hourly laptop session check" (cmsg_01FAHERC1Lsrg2bYtrKuRHmPDBXsN7nFpUcusSMHygT1Df; keep it open).
with the EXACT TEXT:
Routine "Hourly laptop session check" (trig_01TGHNiPw4Uf1JT6BCfoGoE4, hourly at :12 UTC) runs in thread "Hourly laptop session check" (cmsg_01FAHERC1Lsrg2bYtrKuRHmP6X6oRawibwQPLb2eJy7Uaz; keep it open; it replaced "Add hourly laptop session check" and trig_01B2WgPisUYEgUdPvpfAio5s on 2026-11-16).
Evidence: list_triggers 2026-11-23 06:06 UTC; the new thread's reply of 2026-11-16 19:13 UTC says the old schedule was deleted.
