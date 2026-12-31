# First load: what the waiting screen says and when it reconnects (M288, M290)

Code: `src/lib/data.ts` (all logic, thresholds in `LOAD`), `src/components/Loader.tsx` (words, bar), `src/lib/i18n.ts`.
The sentences shown while waiting are in `world/quotes.json` (data; the build checks each id and name against its card); `data/sizes.json` is written by `vite.config.ts`.

## What the screen says

Line 1 is the figure as before. Line 2 is two lines high always (nothing moves when it changes or wraps).
`loadAtlas` reports one `state`; the Loader only turns it into words. First match wins:

| state | when | line 2 | bar |
|---|---|---|---|
| offline | `navigator.onLine` false and no data for 2 s | 网络已断开，恢复后自动继续 | amber |
| renewing | a file is waiting to be asked for again and nothing else has come for 2 s; or it has just been asked for again (5 s) | 正在重新连接（第 n 次）[· 中断的文件从头下载] | amber |
| stalled | no data for 5 s | 已 n 秒没有收到数据，正在等待网络 (n = true silence, counts on through reconnections) | amber |
| renewed | 4 s after data came back and bytes had been lost | 连接中断过，中断的文件从头下载 | accent |
| slow | last measured speed < 200 KB/s (leaves at 300) | 网络较慢，仍在下载 · 86 KB/s · 约剩 6 分钟 | accent |
| ok | otherwise | 1.8 MB/s · 约剩 9 秒 (empty until 2 s of bytes are measured) | accent |

- Speed: wire bytes over the last 5 s **in which bytes came**, updated once a second. A tick without bytes leaves the
  speed, the words and "slow" as they were, so a 2.5 s hiccup blanks nothing; if the silence lasts, "stalled" says so
  at 5 s. After a stall the speed is measured afresh (2 s without a figure; "slow" stays slow meanwhile).
- "Data" for the silence clock is body bytes (or a whole small file); the headers of a good answer only restart the
  watchdog. A server that answers and then sends nothing is "stalled", not "downloading".
- Time left = remaining / speed, also on slow links; seconds, minutes, hours. Under 1 KB/s the speed reads "<1 KB/s".
- A cached visit ends before 2 s of measurement and before any threshold: line 2 stays empty.
- Screen readers: a hidden `role=status` carries the state without seconds or speed. "数据又在下载了" is said only
  after stalled, offline or renewing.
- Amber: amber-700 on #c4dceb 3.6:1, amber-400 on #05080f 11.7:1; the words always say the same.

## Reconnection

A file whose request fails is asked for again from byte 0 (no resume for gzip bodies); finished files stay.
Each file counts its own failures in a row (`tries`); there are no rounds any more, and one way to give up.

- **Fails outright** (network error, 5xx, 408, 429): that file waits 1, 3, then 8 s each time and is asked again;
  files still flowing are left alone.
- **Silence** of all files together: every open request is cut and each takes the same path, without the pause.
  The threshold is clamp(wire bytes a cut would throw away ÷ mean speed so far, 20 s, 90 s), seen on two ticks.
  A slow line with a lot in hand is waited for (TCP resumes after most outages); with nothing to lose, 20 s.
- **Ends cleanly but short, or does not parse**: the same path. (Chrome reports an HTTP/2 stream closed before
  Content-Length as a clean end.) A file short of its expected size is not called "in" before it has parsed.
- **Refused** (other 4xx): final at once.
- **Giving up**: a file has failed more than 3 times in a row AND nothing new has arrived of any file for 60 s
  (new = 256 KB decompressed beyond the furthest that file ever broke off; replayed bytes are not new). An
  unreadable file needs only the tries (about 12 s). A file's tries start afresh when it gets 1 MB further than ever.
- **Offline**: nothing is cut, nothing given up, the 60 s do not run; a failed file waits for the network, or for
  any data to arrive (the flag can be wrong). Back online the open requests get 5 s before the silence rule applies.
- manifest.json is treated like any file. sizes.json is asked once, once more after the manifest if the manifest
  had to be asked again, and waited for 3 s at most after it; its numbers are not trusted to be numbers.
- The figure drops when a file restarts; the speed does not (it counts every byte that crossed).
- Leaving (StrictMode, failure, success): one `stop` abort clears the ticker, every wait and every request; a signal
  already aborted is honoured. Dropped chunks are released in the catch, not at the next response.

## Times to the failure screen (measured)

| case | first version | now |
|---|---|---|
| every request refused at once | 12 s | 60–70 s |
| line dead, little in hand | 85–92 s | 84–94 s |
| every file cut after 2 MB, every time | 20–25 s | 67 s |
| one file 503 for ever, others fine | 17–24 s | 60 s after the others finish (69 s) |
| one file is an HTML page | at once | 12 s (three more tries) |
| dead line on a slow link with much in hand | 85 s | up to 90 + 3 × 21 ≈ 155 s |

## Known limits

- A file answering 429/503 while a slow download flows is asked every 8 s until the rest is in: 66 requests at
  86 KB/s. That is "go on at the last back-off"; a longer last step would cut it.
- Without sizes.json the figure and the speed are in decompressed bytes (about 4× the wire), as the figure already was.
- The speed shown during a silence of up to 5 s is the last one measured, not the present one.
- After a stall there are 2 s without a speed.
- Not testable here: real sleep, a real radio outage, Safari, a phone, a screen reader.
