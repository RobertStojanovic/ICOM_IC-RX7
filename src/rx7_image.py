"""
Decoder for IC-RX7 clone images (.rx7img from web/rx7-clone-tool.html, or CS-RX7 .icf).

.rx7img = 3650 blocks x 33 bytes; each block is [0x20 length byte] + 32 data bytes,
in address order (block i covers image address i*0x20). Stripping the length bytes
gives the 0x1C840-byte radio memory image. CS-RX7 .icf files hold the same image as hex text.

Layout (from an Australian-model radio, checked against CS-RX7 screens):
  0x00000  1600 memory records x 14 bytes (a pool; see the link table for which are used)
             +0  u32 BE  receive frequency, Hz
             +4  u32 BE  offset frequency, Hz
             +8  6 flag bytes (all confirmed by one-change-per-channel CS-RX7 edits)
                  flag[0] bits 7-6  mode 0=FM 1=WFM 2=AM
                          bits 5-4  duplex 0=off 1=-DUP 2=+DUP
                          bits 3-1  tone mode: 0=off, 2=TSQL, 5=DTCS (others not seen yet)
                          bit  0    VSC
                  flag[1]           CTCSS tone index (8 = 88.5, 12 = 100.0)
                  flag[2] bits 7-1  DTCS code index (0 = 023, 103 = 754)
                  flag[3] bit  2    ATT;  bit 1 PRIO;  bit 0 STOP BEEP;  bits 6,3 unknown
                  flag[4]           unknown (0x72 everywhere)
                  flag[5] bits 5-2  tuning step index into TUNING_STEPS (0=5k ... 14=200k)
                          bit  6    DTCS polarity Reverse
  0x0579A  category names, 16 chars each (HAM, Program Search, Air, ...)
  0x0593A  group names, 16 chars each, numbered across all categories
  0x0CFFA  channel name pool, 16 chars per slot
  0x198E0  link table, 4 bytes per record (FF FF FF FF = record unused):
             byte0                    category index
             (byte1<<8|byte2) >> 5    group index
             ((byte2&0x1F)<<8|byte3) >> 2   name slot
  0x1B1E0  display order: u16 BE record numbers, FFFF-terminated
  0x133FA  Auto Write CH: 200 x 14-byte records (same format as memories)
  0x13EEA  Program Search: 25 banks x 26 bytes: u32 BE upper Hz, u32 BE lower Hz,
             16-char name, u16 BE flags (bits 8-5 TS index, bits 3-2 mode, bit 0 ATT;
             bits 15,13,12,10 seen but unknown)
  0x1C336  group Link bitmap, 0x1C3FE group Skip bitmap (bit n = group n)
  0x1C5A0  group Direct Key table, 2 bytes per key, FF FF = none
  0x1C58E  Comment (16 chars)
  0x14174  Basic Search: 20 bands x 1119 bytes: 16-char name, kind byte,
             20 search ranges x 10 bytes (u32 hi, u32 lo, u16 flags: bits 9-6 TS, 5-4 mode),
             100 channels x 9 bytes (u32 freq, 4-char name, flag: bits 4-3 mode, bit 5 unknown),
             then range count and channel count (both 0 = band unused)
  0x1BE60  free-record bitmap (bit set = record slot unused)
  0x1C266  free name-slot bitmap (bit set = name slot unused; unused slots also have NSKIP set)
           Radio and CS-RX7 keep channels compact: record i = i-th channel in display order
           (order table is the identity), sorted by category then group, with category and
           group numbers contiguous from 0. Name slots are sparse and never renumbered.
  0x1C666  Program Search Link masks: 10 x u32 LE, bit n = Program Search bank n
  0x1C68E  Program Search Link names: 10 x 16 chars
  0x1C730  band VFOs: 12 x 16 bytes (14-byte record + FF FF); the last is the current VFO
  0x1C7F0  common settings, 64 bytes (see COMMON_SETTINGS); 0x1C830 "IcomCloneFormat3"
  0x1BF28  SCAN "Skip" bitmap, indexed by record: bit (rec % 8) of byte rec // 8
  0x1BFF0  SCAN "PSkip" bitmap, same indexing (exactly the PSKIP group channels)
  0x0BD3A  "Number" column, 3 ASCII chars per NAME SLOT (space = blank)
  0x1C4C6  "Skip" column (next to Number) bitmap, indexed by NAME SLOT

Usage:
  python -m src.rx7_image <image.rx7img|image.icf> [--csv out.csv] [--icf out.icf]
"""

import argparse
import csv
import sys
from dataclasses import dataclass
from typing import List

BLOCKS = 3650
BLOCK_RAW = 33
IMAGE_SIZE = 0x1C840
MEM_COUNT = 1600
MEM_SIZE = 14
CATEGORY_NAMES = 0x0579A
GROUP_NAMES = 0x0593A
CHANNEL_NAMES = 0x0CFFA
LINK_TABLE = 0x198E0
ORDER_TABLE = 0x1B1E0
SCAN_SKIP_BITMAP = 0x1BF28
PSKIP_BITMAP = 0x1BFF0
NUMBERS = 0x0BD3A
SKIP_BITMAP = 0x1C4C6
MODES = {0: "FM", 1: "WFM", 2: "AM"}
DUPLEX = {0: "", 1: "-DUP", 2: "+DUP"}
TONE_MODES = {0: "", 2: "TSQL", 5: "DTCS"}
# CS-RX7's list, in order (8.33k and 9k are region-restricted, shown with a red cross there)
TUNING_STEPS = {0: "5k", 1: "6.25k", 2: "7.5k", 3: "8.33k", 4: "9k", 5: "10k", 6: "12.5k", 7: "15k",
                8: "20k", 9: "25k", 10: "30k", 11: "50k", 12: "100k", 13: "125k", 14: "200k"}
CTCSS = [67.0, 69.3, 71.9, 74.4, 77.0, 79.7, 82.5, 85.4, 88.5, 91.5, 94.8, 97.4, 100.0, 103.5,
         107.2, 110.9, 114.8, 118.8, 123.0, 127.3, 131.8, 136.5, 141.3, 146.2, 151.4, 156.7,
         159.8, 162.2, 165.5, 167.9, 171.3, 173.8, 177.3, 179.9, 183.5, 186.2, 189.9, 192.8,
         196.6, 199.5, 203.5, 206.5, 210.7, 218.1, 225.7, 229.1, 233.6, 241.8, 250.3, 254.1]
DTCS_CODES = [23, 25, 26, 31, 32, 36, 43, 47, 51, 53, 54, 65, 71, 72, 73, 74, 114, 115, 116, 122,
              125, 131, 132, 134, 143, 145, 152, 155, 156, 162, 165, 172, 174, 205, 212, 223, 225,
              226, 243, 244, 245, 246, 251, 252, 255, 261, 263, 265, 266, 271, 274, 306, 311, 315,
              325, 331, 332, 343, 346, 351, 356, 364, 365, 371, 411, 412, 413, 423, 431, 432, 445,
              446, 452, 454, 455, 462, 464, 465, 466, 503, 506, 516, 523, 526, 532, 546, 565, 606,
              612, 624, 627, 631, 632, 654, 662, 664, 703, 712, 723, 731, 732, 734, 743, 754]

ICF_MODEL = "30760001"
ICF_COMMENT = "#ICOM AUSTRALIA"


@dataclass
class Channel:
    record: int
    category: str
    group: str
    number: int          # position within its group, as CS-RX7 shows it ("N-0")
    name: str
    freq_hz: int
    offset_hz: int
    flags: bytes
    scan_skip: bool
    pskip: bool
    skip: bool
    numbers: str

    @property
    def mode(self) -> str:
        return MODES.get(self.flags[0] >> 6, f"?{self.flags[0] >> 6}")

    @property
    def duplex(self) -> str:
        v = (self.flags[0] >> 4) & 3
        return DUPLEX.get(v, f"?{v}")

    @property
    def tone_mode(self) -> str:
        v = (self.flags[0] >> 1) & 7
        return TONE_MODES.get(v, f"?{v}")

    @property
    def vsc(self) -> bool:
        return bool(self.flags[0] & 1)

    @property
    def ctcss(self) -> str:
        i = self.flags[1]
        return f"{CTCSS[i]:.1f}" if i < len(CTCSS) else f"?{i}"

    @property
    def dtcs_code(self) -> str:
        i = self.flags[2] >> 1
        return f"{DTCS_CODES[i]:03d}" if i < len(DTCS_CODES) else f"?{i}"

    @property
    def dtcs_polarity(self) -> str:
        return "Reverse" if self.flags[5] & 0x40 else "Normal"

    @property
    def att(self) -> bool:
        return bool(self.flags[3] & 0x04)

    @property
    def prio(self) -> bool:
        return bool(self.flags[3] & 0x02)

    @property
    def stop_beep(self) -> bool:
        return bool(self.flags[3] & 0x01)

    @property
    def tuning_step(self) -> str:
        v = (self.flags[5] >> 2) & 0x0F
        return TUNING_STEPS.get(v, f"?{v}")


def _text(img: bytes, base: int, index: int) -> str:
    return img[base + 16 * index:base + 16 * index + 16].decode("latin-1").rstrip()


def load_icf(path: str) -> bytes:
    """CS-RX7 .icf: model line, '#comment' line, then AAAAAAAA LL DATA hex lines (CRLF)."""
    img = bytearray(IMAGE_SIZE)
    seen = 0
    with open(path, "r", encoding="latin-1") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or len(line) == 8:
                continue
            addr, n = int(line[:8], 16), int(line[8:10], 16)
            img[addr:addr + n] = bytes.fromhex(line[10:10 + 2 * n])
            seen += n
    if seen != IMAGE_SIZE:
        raise ValueError(f"{path}: {seen} data bytes, expected {IMAGE_SIZE}")
    return bytes(img)


def save_icf(img: bytes, path: str, model: str = ICF_MODEL, comment: str = ICF_COMMENT) -> None:
    lines = [model, comment]
    for a in range(0, len(img), 16):
        lines.append(f"{a:08X}10{img[a:a + 16].hex().upper()}")
    with open(path, "w", encoding="latin-1", newline="\r\n") as fh:
        fh.write("\n".join(lines) + "\n")


def load_image(path: str) -> bytes:
    if path.lower().endswith(".icf"):
        return load_icf(path)
    raw = open(path, "rb").read()
    if len(raw) == IMAGE_SIZE:
        return raw  # already stripped
    if len(raw) != BLOCKS * BLOCK_RAW:
        raise ValueError(f"unexpected file size {len(raw)}")
    out = bytearray()
    for i in range(BLOCKS):
        blk = raw[i * BLOCK_RAW:(i + 1) * BLOCK_RAW]
        if blk[0] != 0x20:
            raise ValueError(f"block {i}: length byte {blk[0]:#x}, expected 0x20")
        out += blk[1:]
    return bytes(out)


def display_order(img: bytes) -> List[int]:
    order = []
    for i in range(MEM_COUNT):
        v = int.from_bytes(img[ORDER_TABLE + 2 * i:ORDER_TABLE + 2 * i + 2], "big")
        if v == 0xFFFF:
            break
        order.append(v)
    return order


def decode_channels(img: bytes) -> List[Channel]:
    """Used channels in the radio's display order."""
    channels = []
    per_group = {}
    for rec in display_order(img):
        link = img[LINK_TABLE + 4 * rec:LINK_TABLE + 4 * rec + 4]
        if link == b"\xff\xff\xff\xff":
            continue
        cat = link[0]
        group = ((link[1] << 8) | link[2]) >> 5
        name_slot = (((link[2] & 0x1F) << 8) | link[3]) >> 2
        r = img[rec * MEM_SIZE:(rec + 1) * MEM_SIZE]
        number = per_group.get(group, 0)
        per_group[group] = number + 1
        channels.append(Channel(
            record=rec,
            category=_text(img, CATEGORY_NAMES, cat),
            group=_text(img, GROUP_NAMES, group),
            number=number,
            name=_text(img, CHANNEL_NAMES, name_slot),
            freq_hz=int.from_bytes(r[0:4], "big"),
            offset_hz=int.from_bytes(r[4:8], "big"),
            flags=r[8:14],
            scan_skip=bool((img[SCAN_SKIP_BITMAP + rec // 8] >> (rec % 8)) & 1),
            pskip=bool((img[PSKIP_BITMAP + rec // 8] >> (rec % 8)) & 1),
            skip=bool((img[SKIP_BITMAP + name_slot // 8] >> (name_slot % 8)) & 1),
            numbers=img[NUMBERS + 3 * name_slot:NUMBERS + 3 * name_slot + 3].decode("latin-1").strip(),
        ))
    return channels


COMMON = 0x1C7F0
COMMENT = 0x1C58E
GROUP_LINK_BITMAP = 0x1C336   # bit n = group n has Link on (from one edit: PSKIP10)
GROUP_SKIP_BITMAP = 0x1C3FE   # bit n = group n has Skip on (PSKIP10/PSKIP1 = bits 9,10)
DIRECT_KEYS = 0x1C5A0         # 2 bytes per key (slot 0 = key "1"), FF FF = unassigned; 0x80, group

ONOFF = {0: "OFF", 1: "ON"}
# (offset from COMMON, name, value names or None for raw number, confirmed by a CS-RX7 edit?)
PAUSE_TIMER = {i: f"{2 * (i + 1)}sec" for i in range(10)} | {10: "Hold"}
RESUME_TIMER = {i: f"{i}sec" for i in range(6)} | {6: "Hold"}
COMMON_SETTINGS = [
    (0x0D, "RF Gain", {10: "Max", 0: "Min"}, True),
    (0x0E, "Auto Power OFF", {0: "OFF", 3: "90min"}, True),
    (0x0F, "Auto Power ON (x30 min)", None, True),   # 24 = 12:00, 0 = OFF
    (0x10, "Power Save", {1: "Auto", 0: "OFF"}, True),
    (0x0C, "Dial Func", {0: "Audio Volume", 1: "Tuning Dial"}, True),
    (0x11, "Dial Speed-Up", ONOFF, True),
    (0x12, "Key Lock", {0: "Normal", 1: "no SQL"}, True),
    (0x0B, "AM Antenna", {1: "External-LOCAL", 0: "External-DX"}, True),
    (0x13, "CI-V Address", "hex", True),   # CS-RX7 caps it at 7F
    (0x14, "CI-V Baud Rate", {3: "9600", 5: "Auto"}, True),
    (0x15, "CI-V Transceive", ONOFF, True),
    (0x1B, "Backlight", ONOFF, True),
    (0x1C, "LCD Contrast", None, True),
    (0x1D, "Opening Logo", ONOFF, True),
    (0x1F, "Font Size", {0: "Small", 1: "Large"}, True),
    (0x16, "Key-Touch Beep", ONOFF, True),
    (0x17, "Beep Level", None, True),
    (0x35, "FM Tone Control (Bass)", {1: "Normal", 2: "Boost"}, True),
    (0x36, "FM Tone Control (Treble)", {1: "Normal", 2: "Boost"}, False),
    (0x37, "WFM Tone Control (Bass)", {1: "Normal", 2: "Boost"}, False),
    (0x38, "WFM Tone Control (Treble)", {1: "Normal", 2: "Boost"}, False),
    (0x39, "AM Tone Control (Bass)", {1: "Normal", 2: "Boost"}, False),
    (0x3A, "AM Tone Control (Treble)", {1: "Normal", 2: "Boost"}, False),
    (0x3B, "WFM AF Filter", ONOFF, True),
    (0x3C, "AM AF Filter", ONOFF, True),
    (0x02, "Scan Priority", ONOFF, True),
    (0x03, "Scan Stop Beep", ONOFF, False),
    (0x04, "Scan Pause Timer", PAUSE_TIMER, True),
    (0x05, "Scan Resume Timer", RESUME_TIMER, True),
    (0x06, "Search Program Skip", ONOFF, True),
    (0x08, "Search Stop Beep", ONOFF, False),
    (0x09, "Search Pause Timer", PAUSE_TIMER, True),
    (0x0A, "Search Resume Timer", RESUME_TIMER, True),
]


def fm_antenna(img: bytes) -> str:
    # +0x23 bit 7 went 1 -> 0 when FM Antenna changed External -> Earphone (by elimination:
    # Key-Touch Beep sits next to Beep Level at +0x16)
    return "External" if img[COMMON + 0x23] & 0x80 else "Earphone"

PROGRAM_SEARCH = 0x13EEA
PSL_MASKS = 0x1C666
PSL_NAMES = 0x1C68E
BASIC_SEARCH = 0x14174
BASIC_SEARCH_SIZE = 1119
BAND_VFOS = 0x1C730


@dataclass
class ProgramSearch:
    bank: int
    name: str
    lower_hz: int
    upper_hz: int
    flags: int

    @property
    def mode(self) -> str:
        return MODES.get((self.flags >> 2) & 3, "?")

    @property
    def tuning_step(self) -> str:
        v = (self.flags >> 5) & 0x0F
        return TUNING_STEPS.get(v, f"?{v}")

    @property
    def att(self) -> bool:
        return bool(self.flags & 1)


def decode_program_search(img: bytes) -> List[ProgramSearch]:
    out = []
    for i in range(25):
        e = img[PROGRAM_SEARCH + 26 * i:PROGRAM_SEARCH + 26 * i + 26]
        out.append(ProgramSearch(i, e[8:24].decode("latin-1").rstrip(), int.from_bytes(e[4:8], "big"),
                                 int.from_bytes(e[0:4], "big"), int.from_bytes(e[24:26], "big")))
    return out


def decode_search_links(img: bytes) -> List[tuple]:
    """[(name, [bank numbers])] for the 10 Program Search Links."""
    out = []
    for i in range(10):
        mask = int.from_bytes(img[PSL_MASKS + 4 * i:PSL_MASKS + 4 * i + 4], "little")
        out.append((_text(img, PSL_NAMES, i), [b for b in range(25) if mask >> b & 1]))
    return out


@dataclass
class BasicBand:
    index: int
    name: str
    kind: int                    # byte 16, meaning unknown (09 air, 08 marine, 0d broadcast, ...)
    program_search: List[tuple]  # (lower_hz, upper_hz, ts, mode)
    channels: List[tuple]        # (freq_hz, name, flag byte)


def decode_basic_search(img: bytes) -> List[BasicBand]:
    """Block: name(16) kind(1) 20 x [u32 hi, u32 lo, u16 flags] 100 x [u32 freq, 4-char name,
    flag] then PS count, CH count. PS flags: bits 9-6 TS, bits 5-4 mode."""
    bands = []
    for i in range(20):
        b = img[BASIC_SEARCH + BASIC_SEARCH_SIZE * i:BASIC_SEARCH + BASIC_SEARCH_SIZE * (i + 1)]
        n_ps, n_ch = b[1117], b[1118]
        ps = []
        for k in range(min(n_ps, 20)):
            e = b[17 + 10 * k:27 + 10 * k]
            fl = int.from_bytes(e[8:10], "big")
            ps.append((int.from_bytes(e[4:8], "big"), int.from_bytes(e[0:4], "big"),
                       TUNING_STEPS.get((fl >> 6) & 15, "?"), MODES.get((fl >> 4) & 3, "?")))
        ch = []
        for k in range(min(n_ch, 100)):
            e = b[217 + 9 * k:226 + 9 * k]
            ch.append((int.from_bytes(e[0:4], "big"), e[4:8].decode("latin-1").rstrip(), e[8]))
        bands.append(BasicBand(i, b[:16].decode("latin-1").rstrip(), b[16], ps, ch))
    return bands


def print_sections(img: bytes) -> None:
    banks = decode_program_search(img)
    print("Program Search")
    for b in banks:
        print(f"  {b.bank:2}  {b.name:<16} {b.lower_hz / 1e6:11.4f} - {b.upper_hz / 1e6:11.4f} MHz"
              f"  {b.mode:<3} {b.tuning_step:<6} ATT {'ON ' if b.att else 'OFF'}  flags {b.flags:04x}")
    print("Program Search Link")
    for i, (name, members) in enumerate(decode_search_links(img)):
        print(f"  {i}  {name:<16} " + ", ".join(banks[m].name for m in members))
    print("Basic Search")
    for band in decode_basic_search(img):
        if not band.program_search and not band.channels:
            continue
        print(f"  {band.index:2}  {band.name:<16} ({len(band.program_search)} search ranges, "
              f"{len(band.channels)} channels)")
        for lo, hi, ts, mode in band.program_search:
            print(f"        search {lo / 1e6:11.6f} - {hi / 1e6:11.6f}  {ts:<5} {mode}")
        for f, name, flag in band.channels:
            # mode = flag bits 4-3 (confirmed: TV-AUDIO 0x08 = WFM in CS-RX7); bit 5 unknown
            print(f"        ch     {f / 1e6:11.6f}  {name:<4}  {MODES.get((flag >> 3) & 3, '?'):<3} [{flag:02x}]")
    print("Groups with Link / Skip set")
    for g in range(64):
        name = _text(img, GROUP_NAMES, g)
        if not name or name == "Group":
            continue
        link = (img[GROUP_LINK_BITMAP + g // 8] >> (g % 8)) & 1
        skip = (img[GROUP_SKIP_BITMAP + g // 8] >> (g % 8)) & 1
        if link or skip:
            print(f"  {g:2}  {name:<16} {'Link ' if link else ''}{'Skip' if skip else ''}")
    keys = [(k, img[DIRECT_KEYS + 2 * k:DIRECT_KEYS + 2 * k + 2]) for k in range(10)]
    keys = [(k, v) for k, v in keys if v != b"\xff\xff"]
    if keys:
        # Key "1" landed in slot 0 with bytes 80 09 (group 9); other keys assumed to follow in order.
        print("Direct keys")
        for k, v in keys:
            print(f"  key {k + 1}: {_text(img, GROUP_NAMES, v[1])}  [{v.hex(' ')}]")
    print("Common Setting  (* = confirmed by an edit, others inferred from current values)")
    for off, name, names, ok in COMMON_SETTINGS:
        v = img[COMMON + off]
        shown = f"{v:02X}" if names == "hex" else (names.get(v, f"?{v}") if names else str(v))
        print(f"  {'*' if ok else ' '} {name:<26} {shown}")
    print(f"    {'FM Antenna (probable)':<26} {fm_antenna(img)}")
    print(f"    {'Comment':<26} {_text(img, COMMENT, 0)}")
    print("Band VFOs")
    for i in range(12):
        r = img[BAND_VFOS + 16 * i:BAND_VFOS + 16 * i + 14]
        print(f"  {i:2}  {int.from_bytes(r[0:4], 'big') / 1e6:11.4f} MHz  {MODES.get(r[8] >> 6, '?')}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Decode an IC-RX7 clone image")
    ap.add_argument("image")
    ap.add_argument("--csv", help="write decoded channels to this CSV file")
    ap.add_argument("--icf", help="also save the image as a CS-RX7 .icf file")
    ap.add_argument("--sections", action="store_true", help="print search/link/VFO sections instead")
    args = ap.parse_args()

    img = load_image(args.image)
    if args.sections:
        print_sections(img)
        return 0
    if args.icf:
        save_icf(img, args.icf)
        print(f"wrote {args.icf}")
    chans = decode_channels(img)
    print(f"{len(chans)} channels in use")

    on = lambda b, word="ON": word if b else ""
    # Columns in CS-RX7's order
    header = ["Category", "Group", "CH", "Name", "Number", "Skip", "Frequency", "DUP", "Offset Freq",
              "TS", "Mode", "ATT", "Scan Skip", "PRIO", "STOP BEEP", "TONE", "TSQL Freq",
              "DTCS Code", "DTCS Polarity", "VSC", "Record", "RawFlags"]
    rows = [[c.category, c.group, f"{c.number}-0", c.name, c.numbers, on(c.skip, "Skip"),
             f"{c.freq_hz / 1e6:.6f}", c.duplex, f"{c.offset_hz / 1e6:.6f}", c.tuning_step, c.mode,
             on(c.att), "PSkip" if c.pskip else on(c.scan_skip, "Skip"), on(c.prio), on(c.stop_beep), c.tone_mode, c.ctcss,
             c.dtcs_code, c.dtcs_polarity, on(c.vsc), c.record, c.flags.hex(" ")]
            for c in chans]
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)
        print(f"wrote {len(rows)} rows to {args.csv}")
    else:
        for r in rows:
            extras = " ".join(x for x in (r[5], r[7], r[11], r[12] and "Scan" + r[12], r[13] and "PRIO",
                                          r[14] and "BEEP", r[15], r[19] and "VSC") if x)
            print(f"{r[1]:<16} {r[2]:>5}  {r[3]:<16} {r[4]:<3} {r[6]:>12} {r[10]:<3} {r[9]:<5} {extras}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
