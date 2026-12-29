legacy_sources() {
    local variant=$1 out=$2 name file path local_dir
    if [[ ! -r $board/rtl.f ]]; then
        echo "Missing $board/rtl.f. This historical benchmark requires LM=e6b08e2 checkout path." >&2
        return 1
    fi
    mkdir -p "$out"
    declare -A override=()
    case "$variant" in
        zmmul|wb|fetch|minimalcsr|small|small4|fetch4|dual4|small4e)
            if [[ $variant == small4e ]]; then flags+=" -DRV32E"; fi
            if [[ $variant == small4 && -f $lm/target/local_zmmul/direct.sv ]]; then
                local_dir=$lm/target/local_zmmul
                top=$local_dir/direct.sv
                flags+=" -DLM_LOCAL_ZMMUL"
                override[dvu.sv]=$local_dir/no_div.sv
                override[rf_2r2w_multiport.sv]=$local_dir/rf_2r1w.sv
            else
                python3 bench/legacy/zmmul.py "$lm/src" "$out" > "$out/replacements.txt"
                while read -r name file; do
                    override[$name]=$file
                done < "$out/replacements.txt"
            fi
            ;;
    esac
    files=()
    while read -r path; do
        name=${path##*/}
        files+=("${override[$name]:-$board/$path}")
        [[ $path != ../../src/obi_xbar.sv ]] || break
    done < <(grep -E '^[^/ ].*\.sv$' "$board/rtl.f")
    for path in "${files[@]}" "$top"; do
        if [[ ! -r $path ]]; then
            echo "Missing RTL source: $path. Check the LM revision." >&2
            return 1
        fi
    done
}
