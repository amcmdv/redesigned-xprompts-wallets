> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# APDU protocol (0.1.0)

The wire format the demonstrator implements. It is **not** ISO/IEC 7816-4 command framing: there is no
P1, P2, Lc or Le (L-06, decision OD-3). Status words follow ISO/IEC 7816-4 meanings.

## Transport (illustrative NFC peripheral)

| Direction | Bytes |
|---|---|
| Reader → device | `LEN` (1 byte, 1..240) then `LEN` bytes of command |
| Device → reader | `LEN` (1 byte) then `LEN` bytes of response |

The device reads one frame per RX interrupt. While a frame is being handled, further frames are drained
and dropped (`_rx_dropped`); the reader retries.

## Commands

| Name | Bytes | Length |
|---|---|---|
| DONATE | `80 30` · amount (u32, little-endian, non-zero) · signature (64 bytes) | 70 |
| GET_RECOG | `80 40` | 2 |

## Responses

| Case | Response |
|---|---|
| DONATE accepted | `90 00` |
| GET_RECOG with a token ready | NDEF record (below) · `90 00` |
| Frame shorter than 2 bytes, DONATE not 70 bytes, GET_RECOG not 2 bytes | `67 00` wrong length |
| Signature refused | `69 82` security status not satisfied |
| GET_RECOG with no token ready | `69 85` conditions of use not satisfied |
| DONATE with amount 0 | `6A 80` incorrect data |
| Log slot not erased, read-back mismatch, log full, counter exhausted | `6A 84` not enough memory |
| CLA 0x80 with an unknown INS | `6D 00` instruction not supported |
| CLA other than 0x80 | `6E 00` class not supported |

## Recognition record

One NDEF short record, well-known type `T` (NFC Forum Text RTD):

| Offset | Value | Meaning |
|---|---|---|
| 0 | `D1` | MB, ME, SR set; TNF = 1 (well-known) |
| 1 | `01` | type length |
| 2 | 12 + digits | payload length |
| 3 | `54` | type `T` |
| 4 | `02` | status: UTF-8, language code length 2 |
| 5-6 | `65 6E` | `en` |
| 7.. | `Thanks: #` then the id in decimal, most significant digit first | text |

## Signature (demonstrator)

The stub accepts exactly 64 zero bytes and ignores the amount. **Do not treat any accepted DONATE as
authentic** (L-01). The intended scheme is ECDSA P-256 over amount and an anti-replay counter (REQ-S05,
REQ-S06, ADR-0003); its encoding (raw r‖s, 64 bytes) is already what the frame reserves.
