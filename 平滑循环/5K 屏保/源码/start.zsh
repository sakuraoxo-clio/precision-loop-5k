set -e
typeset -a ids
for n in 1 2 3 4 5; do
 device=METAL; threads=5; if [[ "$n" == 5 ]];then device=CPU; threads=11;fi
 nice -n 4 "$BL" -t $threads -b "$BASE" --python-exit-code 1 -P "$CODE/render5k.py" -- "$WK/gpu" --device "$device" --threads "$threads" --share > "$WK/worker$n.log" 2>&1 &
 ids+=($!)
done
for pid in $ids; do wait $pid || echo "error $pid"; done
ls gpu/*.png |wc -l
