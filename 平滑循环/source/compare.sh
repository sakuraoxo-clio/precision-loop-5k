#!/bin/sh
# Run with FF set to an FFmpeg build with libfreetype.
set -eu
face='/System/Library/Fonts/STHeiti Medium.ttc'
out="$3"
"${FF:-ffmpeg}" -hide_banner -loglevel warning -nostdin -y -i "$1" -i "$2" -filter_complex "
[0:v]split=3[oa][ob][oc];[1:v]split=3[na][nb][nc];
[oa]crop=1278:448:0:0[a];[ob]crop=1278:448:1282:0[b];[oc]crop=1278:448:1282:992[c];
[na]crop=1278:448:0:0[d];[nb]crop=1278:448:1282:0[e];[nc]crop=1278:448:1282:992[f];
[a][b][c][d][e][f]xstack=inputs=6:layout=0_0|0_452|0_904|1282_0|1282_452|1282_904:fill=0x101114,
pad=2560:1440:0:88:0x101114,
drawbox=x=40:y=29:w=5:h=30:t=fill:color=0x9FA4AE,
drawbox=x=1322:y=29:w=5:h=30:t=fill:color=0xBFF584,
drawtext=fontfile='${face}':text='上版':fontsize=36:fontcolor=0xE2E5E9:x=65:y=(88-text_h)/2,
drawtext=fontfile='${face}':text='新版':fontsize=36:fontcolor=0xC2F496:x=1347:y=(88-text_h)/2,
drawtext=fontfile='${face}':text='60 fps':fontsize=28:fontcolor=0xADB1B9:x=1200-text_w:y=(88-text_h)/2,
drawtext=fontfile='${face}':text='60 fps':fontsize=28:fontcolor=0xADB1B9:x=2482-text_w:y=(88-text_h)/2[out]" -map '[out]' -an -c:v libx264 -pix_fmt yuv420p -threads 10 -crf 14 -preset fast -g 120 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$out"
