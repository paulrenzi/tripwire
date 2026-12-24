"""Days on battery for each board and each way of listening. Datasheet typicals; whole-board draw is unmeasured.

nRF52840: 3.3 mA with the processor running (Nordic PS 1.5), awake 36% of the time: the trained net in whole numbers, scored once a
second, plus its FFTs. Cycles counted in an emulator (tools/detector/cycles.py), not on the chip.
Its mic input is taken as 1.4 mA (Nordic's figure for the smaller nRF52832; the nRF52840 sheet gives none). On-board mic 0.77 mA."""
USABLE=.80                          # cold and cut-off
CPU,PDM,MIC=3.3*.36,1.4,.77
RX_ON=7.6                           # Wio-SX1262 module sheet, receiving
RX_NAP=RX_ON*.04+.1                 # awake 8 ms in every 200: neighbours send a 200 ms wake-up tone first
listen=CPU+PDM+MIC
rows=[("ESP32-S3 at 80 MHz, radio always receiving (today's board and firmware, slowed from 240)",22.0+4+2.2+RX_ON),
      ("ESP32-S3 at 40 MHz, radio napping",18.8+2.2+RX_NAP),
      ("nRF52840, radio always receiving",listen+RX_ON),
      ("nRF52840, always listening, radio napping",listen+RX_NAP),
      ("  same, if the board draws half as much again",1.5*(listen+RX_NAP)),
      ("nRF52840, 3 s on and 3 s off, radio napping",listen/2+RX_NAP),
      ("  same, if the board draws half as much again",1.5*(listen/2+RX_NAP))]
if __name__=='__main__':
    print("      mA | days on one 2,500 mAh cell | one 3,500 mAh cell | two 3,500 mAh cells")
    for n,ma in rows: print(f"{ma:8.1f} | {2500*USABLE/ma/24:26.0f} | {3500*USABLE/ma/24:18.0f} | {7000*USABLE/ma/24:19.0f}   {n}")
