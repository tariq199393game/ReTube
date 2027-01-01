#!/bin/sh
# Builds native/classes2.dex: Grabit's player (ExoPlayer, Netflix-style frame) for ReTube.
# Needs: java 17+, gradle, curl, unzip; Android build-tools (d8.jar) in $BT.  Run from build/player/.
set -e
BT=${BT:-/home/user/android-sdk/android-14}
[ -d kotlinc ] || { curl -sSL -o kotlinc.zip https://github.com/JetBrains/kotlin/releases/download/v2.0.21/kotlin-compiler-2.0.21.zip && unzip -q kotlinc.zip; }
[ -f sdk/android-34/android.jar ] || { curl -sSL -o platform34.zip https://dl.google.com/android/repository/platform-34-ext7_r03.zip && unzip -q platform34.zip -d sdk; }
( cd deps && gradle -q grab --no-daemon )                    # media3-exoplayer / -hls + their dependencies into deps/libs
mkdir -p jars
for a in deps/libs/*.aar; do unzip -p "$a" classes.jar > "jars/$(basename "$a" .aar).jar"; done
cp deps/libs/*.jar jars/ && cp kotlinc/lib/kotlin-stdlib.jar jars/
{ for a in deps/libs/*.aar; do unzip -p "$a" proguard.txt 2>/dev/null; echo; done; cat rules.pro; } > all-rules.pro
CP=$(ls jars/*.jar | tr '\n' ':')sdk/android-34/android.jar
rm -rf out r8out && mkdir r8out
./kotlinc/bin/kotlinc src -cp "$CP" -d out -jvm-target 1.8 -nowarn
java -cp "$BT/lib/d8.jar" com.android.tools.r8.R8 --release --min-api 24 --lib sdk/android-34/android.jar \
  --pg-conf all-rules.pro --output r8out $(find out -name '*.class') $(ls jars/*.jar)
cp r8out/classes.dex ../native/classes2.dex && echo "built ../native/classes2.dex"
