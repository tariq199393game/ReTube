# ReTube — build kit

Everything needed to rebuild `ReTube.apk` (app `app.qanawat.tv`) without the original Android project: the app is built
by **patching the original 10.6 APK** — its page, its compiled code and its manifest — then signing it with the ReTube key.

> The signing key is **not** here (and must never be uploaded). Put the folder `keys/` from `ReTube-signing-key.zip`
> (`retube-release.jks` + `password.txt`) in `build/keys/` before building. An APK signed with another key cannot
> update the installed app.

## What is in here

| Path | What it is |
| --- | --- |
| `base-10.6.apk` | The original ReTube 10.6 APK everything starts from. |
| `assets/index.html` | The current app page (all patches below already applied). |
| `assets/subs.json` | Empty on purpose: accounts are off, no password hashes are published. |
| `index-10.6-original.html` | The page as it was in 10.6, the start of the patch chain. |
| `native/classes.dex` | The app's code with the native patches (splash version, in-app update, download folders, VLC speed, audio language, Grabit player hooks). |
| `native/classes2.dex` | Grabit's player (ExoPlayer in a Netflix-style frame), built by `player/build.sh`. |
| `native/AndroidManifest.xml` | The binary manifest (install permission, the player screen, version). `AndroidManifest.text.xml` is its text form (apktool). |
| `tools/` | The patch scripts and helpers (each one says what it does at the top). |
| `player/` | The player's source (Kotlin), R8 rules and the script that builds `native/classes2.dex`. |
| `tests/` | Playwright tests of the page (`NODE_PATH=$(npm root -g) node tests/<name>_test.js`; the IPTV ones need `node tests/iptv/server.js`). Paths inside assume `/home/user/retube-src`. |

## Build the APK

Tools: Python 3, Java 17+, Android build-tools (zipalign, apksigner, aapt — e.g. build-tools 34 from dl.google.com).

```bash
cp ../seed.js assets/seed.js                       # the current catalog goes inside the APK too
python3 tools/set_version.py native/AndroidManifest.xml <code> <name>   # e.g. 111 12.3 (name: same length as the current one)
python3 tools/web_version.py assets/index.html <name>                   # the version on the splash screen
BUILD_TOOLS=/path/to/build-tools python3 tools/repack.py base-10.6.apk ReTube.apk
```

`repack.py` keeps every part of the base APK byte for byte, replaces the files found in `assets/` and `native/`, drops
the old signature, then runs zipalign and apksigner with `keys/`. Publish: `ReTube.apk` and `latest.json`
(`app` = version code, `appName`, `notes`) at the repository root; the app offers the update by itself.

## Change the page

Edit `assets/index.html` directly, or write a patch script like those in `tools/` (exact text replacements that refuse
to run twice). The chain that made the current page from `index-10.6-original.html`, in order:

`no_accounts` → `iptv` → `web_version` → `iptv2` → `iptv3` → `appupdate` → `iptv_dl` → `iptv_speed` → `iptv_fav` →
`fav_filter` → `fav_more` → `alang` → `fav_hold` → `fav_hold2` → `iptv_lists` → `backup2` → `iptv_cache` → `chgrid` →
`bgrid` → `mine_mode` → `title_words` → `gplayer` → `mode_colors` → `speed` → `sec_fix` → `iptv_check` → `speed2` → `tv_update`

After any change, check the script still parses (a syntax error blanks the app):

```bash
python3 -c "import re;s=open('assets/index.html',encoding='utf-8').read();open('/tmp/main.js','w').write(max(re.findall(r'<script>(.*?)</script>',s,re.S),key=len))" && node --check /tmp/main.js
```

## Change the native code

```bash
java -jar baksmali.jar d classes.dex -o out         # classes.dex from base-10.6.apk (smali / baksmali 2.5.2)
for s in splash_version install_dl dl_folders vlc_speed vlc_alang gplayer_native sec_native; do python3 tools/$s.py out; done
java -jar smali.jar a out -o native/classes.dex     # gives the same code as the one here
```

The manifest: `apktool d -s base-10.6.apk`, edit `AndroidManifest.xml` (see `native/AndroidManifest.text.xml`),
`apktool b`, take only `AndroidManifest.xml` from the result (the resource ids stay those of the base APK), then
`tools/set_version.py`.

## The player (Grabit)

`player/src/app/retube/gp/` — `GPlayerActivity.kt` (ExoPlayer, Netflix-style controls, episodes, next episode, audio &
subtitles, speed, lock, picture-in-picture, remote control) and `VideoGestures.kt` (Grabit's gestures, in Arabic). The
controls are drawn in code (no app resources), so only `classes2.dex` and the manifest entry are added to the APK.
The page opens it through the same bridge call as VLC (`QtvNative.setPlayer('grabit')`, the season in
`setQueue(json)`, the outcome from `gpResult()`); a file ExoPlayer cannot play comes back as `fallback` and opens in VLC.

```bash
cd player && ./build.sh                              # → ../native/classes2.dex
```

## Measuring speed

`tests/bench/bench.mjs` runs the app's start-up under Node (happy-dom) on the real catalog: put it in a folder with
`app.js` (the page's main script), `pre.js` (its small script), `shell.html` (the page without scripts), `seed.js`, and
`npm i happy-dom @happy-dom/global-registrator`. Profile it with Fast Anything (`npm i -g @el4cteo/fast-anything`,
Node 24.14+): `fast scan -- node bench.mjs`, then `fast prepare --focus app.js::<function>`, edit the copy, and
`fast verify` (identical output + timing proof). `tests/visible.js` measures, in Chromium at CPU ×1 / ×6, when the
content is really on screen (first tiles drawn and splash gone).

## Catalog tools

`yt.py` (YouTube's web API: search, playlists), `discover.py` / `shortlist.py` / `round2.py` / `inspect_all.py` /
`finalize.py` / `review_data.py` (finding and reviewing new playlists), `build_new.py` / `merge_new.py` (adding them to
`seed.js`), `films_plays.py` / `add_singles.py` (single films and plays). Only official rights-holder channels go into
the shared catalog.
