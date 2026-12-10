# lid-aux (shelved)

Superseded on 2026-12-09. The dongle, ThinkLight driver and OLED drive moved to the base board
(`../base-board/`), which shares the fingerprint reader's USB through a hub on the input cover connector.
The touch pins on the eDP connector turned out to be I2C-only on Framework's touch panel, so they can't feed
a USB dongle in the lid.

Kept for reference: the nRF52833-QDAA schematic (pin map, DC/DC, antenna match placeholders), the
74AHCT1G125 ThinkLight driver, and the bay measurements in `x61-screen-driver/docs/system-split.md` (Lid section).
