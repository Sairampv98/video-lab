#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and the tool's real output. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; T=catalogue/kokoro-voice; C=$T/guide; mkdir -p $C/img
FONT=fonts/Inter-SemiBold.otf
$PY -I tools/guide/term.py $C/raw/voice.txt $C/img/term_voice.png "Kokoro on the CPU" --mark "^RESULT 25.1s=>3x faster than real time" --mark "^MEASURE=>0.6 GB peak RAM"
ffmpeg -v error -y -i $T/hook_af_heart.wav -i $T/principle_am_michael.wav -filter_complex "[0]aformat=channel_layouts=mono,showwavespic=s=1800x380:colors=0x3B82F6:scale=sqrt[s0];color=c=0xFFFBF2:s=1800x380[b0];[b0][s0]overlay=shortest=1,pad=1920:420:60:30:color=0xF7F3EA,drawtext=fontfile=$FONT:text='af_heart - Episode 1 hook (25.1 s)':x=70:y=8:fontsize=30:fontcolor=0x1B1F2A[w0];[1]aformat=channel_layouts=mono,showwavespic=s=1800x380:colors=0x8B5CF6:scale=sqrt[s1];color=c=0xFFFBF2:s=1800x380[b1];[b1][s1]overlay=shortest=1,pad=1920:420:60:30:color=0xF7F3EA,drawtext=fontfile=$FONT:text='am_michael - principle line (8.2 s)':x=70:y=8:fontsize=30:fontcolor=0x1B1F2A[w1];[w0][w1]vstack=inputs=2,pad=1920:1080:0:120:color=0xF7F3EA,drawtext=fontfile=fonts/Inter-Bold.otf:text='Two voices - pauses between sentences are fixed and timed':x=60:y=40:fontsize=52:fontcolor=0x1B1F2A" -frames:v 1 $C/img/waves.png
$PY -I tools/guide/build_guide.py catalogue/kokoro-voice
