# Incident Replay

Incident Replay reconstructs the order of events across proxy and application logs when their clocks disagree. The browser report lets you switch between the recorded and adjusted timelines and inspect the original log line for each event.

## Demo result

The bundled synthetic logs make an account change appear to happen before a login. Three shared request IDs yield an estimated application clock offset of **−180 seconds** relative to the proxy.

| Event | Original (UTC) | Adjusted (UTC) |
| --- | --- | --- |
| Login request | 10:02 | 10:02 |
| Account settings changed | 10:01 | 10:04 |

Against the known order in the fixture, the number of incorrect or tied incident pairs drops from **1 to 0**. The source evidence for the account change still shows **10:01**.

## Timeline screenshots

### Original timestamps

![Original timeline showing the account change before the login](docs/original.webp)

### Adjusted timestamps

![Adjusted timeline showing the login at 10:02 UTC before the account change at 10:04 UTC](docs/adjusted.webp)


## Run locally

Requires Python 3.11 or later. Open this folder in PowerShell and run:

```powershell
python timeline.py
start .\timeline.html
```

Select **Adjusted** and expand **Account settings changed** to see its raw evidence. To run the command-line version and the missing-evidence demo:

```powershell
python replay.py --evidence
python replay.py --app demo/missing.jsonl
```

## How it works

1. Match request IDs that occur exactly once in each log.
2. Calculate the app timestamp minus the proxy timestamp for each match.
3. Use the median difference as the offset and subtract it from app timestamps.
4. Present both timelines with the original log entries and measure ordering errors against the fixture.

The sample differences are −179, −180, and −182 seconds. The median is −180 seconds, and the largest observed deviation is 2 seconds. With fewer than three unique matches, the tool reports uncertain alignment.

The proxy is the reference clock. The prototype assumes a stable offset, and differences in when services record a request can affect the estimate. The observed deviation describes those samples. Inputs are JSON Lines with timezone-aware timestamps. The evaluation uses the synthetic fixtures' known event order.

