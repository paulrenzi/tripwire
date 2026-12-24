"""Days on one cell for each board while it listens ALL the time. Datasheet typicals; whole-board draw is unmeasured."""
MAH=2500*.80                       # Samsung 25R, 20% off for cold and cut-off
MIC=1.4                            # INMP441, 1.8 V figure from TDK sheet (2.2 at 3.3 V)
RX_ON=7.6                          # Wio-SX1262 module sheet, receiving
RX_NAP=RX_ON*.04+.1                # awake 8 ms in every 200: neighbours send a 200 ms wake-up tone first
def d(ma): return MAH/ma/24
rows=[("ESP32-S3 at 80 MHz, radio always receiving (as built, but slowed from 240)",22.0+4+2.2+RX_ON),
      ("ESP32-S3 at 40 MHz, idling between sound blocks, radio napping",18.8+2.2+RX_NAP),
      ("ESP32-S3 awake 1 s in 5, light sleep between, radio napping (deaf 80% of the time)",(33+2.2)*.2+.5+RX_NAP),
      ("nRF52840 always listening, radio always receiving",3.3*.3+1.0+2.2+RX_ON),
      ("nRF52840 always listening, radio napping",3.3*.3+1.0+2.2+RX_NAP),
      ("  same, if the board draws half as much again",1.5*(3.3*.3+1.0+2.2+RX_NAP))]
for n,ma in rows: print(f"{ma:5.1f} mA  {d(ma):5.1f} days on 1 cell  {3*d(ma):5.0f} days on 3   {n}")
